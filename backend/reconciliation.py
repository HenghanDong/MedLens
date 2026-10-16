import re
from collections import Counter, defaultdict
from itertools import combinations
from uuid import uuid4
from .models import ReconcileRequest
from .normalization import TerminologyService, clean

SAFETY_NOTE = 'MedLens compares what sources say. It cannot determine which instruction is currently intended. Review unresolved differences with a pharmacist or clinician before making medication changes.'

async def reconcile(request: ReconcileRequest, service=None):
    service=service or TerminologyService(request.terminology_mode)
    normalized=[await service.normalize(o) for o in request.observations]
    lookup={n.observation_id:n for n in normalized}
    sources={s.source_id:s for s in request.sources}
    findings=[]
    def add(kind, medication, observations, explanation, missing_source=None):
        evidence=[e.model_dump() for o in observations for e in o.evidence]
        # Every asserted raw field needs an exact evidence quote; text sources also require quote containment.
        def field_supported(o, field, value):
            # Match complete tokens: 50 mg must never borrow evidence from 150 mg.
            pattern = r'(?<![\w.])' + re.escape(value) + r'(?![\w.])'
            return any(e.field == field and e.confidence >= .8 and re.search(pattern, e.original_text) for e in o.evidence)
        supported=all(
            o.evidence and o.confidence >= .8
            and all(e.original_text and (not sources[o.source_id].text or e.original_text in sources[o.source_id].text) for e in o.evidence)
            and all(field_supported(o, field, value) for field, value in [
                ('drug_name_raw',o.drug_name_raw), ('strength_raw',o.strength_raw),
                ('frequency_raw',o.frequency_raw), ('route_raw',o.route_raw),
                ('dose_form_raw',o.dose_form_raw), ('instruction_raw',o.instruction_raw)
            ] if value)
            for o in observations
        )
        values=[{'source_id':o.source_id,'observation_id':o.observation_id,'drug_name':o.drug_name_raw,'strength':o.strength_raw,'frequency':o.frequency_raw,'route':o.route_raw,'dose_form':o.dose_form_raw} for o in observations]
        if missing_source: values.append({'source_id':missing_source,'observation_id':None,'drug_name':None,'strength':None,'frequency':None,'route':None,'dose_form':None})
        if not supported:
            kind='UNCERTAIN'
            explanation='The available evidence does not verify the proposed comparison. Confirm each field against the original source.'
        findings.append({'discrepancy_id':str(uuid4()),'type':kind,'medication':medication,'source_values':values,'evidence':evidence,'verification':'supported' if supported and kind!='UNCERTAIN' else 'uncertain','confidence':min([o.confidence for o in observations] or [0]) if supported else 0,'requires_review':kind!='MATCH' or not supported,'explanation':explanation if supported else explanation+' Evidence could not fully verify this comparison; confirm against the original source.'})
    groups=defaultdict(list)
    for o in request.observations:
        n=lookup[o.observation_id]
        if n.ambiguity_status!='resolved':
            add('UNCERTAIN',o.drug_name_raw,[o],'Medication identity is unresolved. Candidate names are suggestions for review, not confirmed identities.')
        else: groups[n.ingredient].append(o)
    unresolved_sources={o.source_id for o in request.observations if lookup[o.observation_id].ambiguity_status!='resolved'}
    unresolved_sources.update(s.source_id for s in request.sources if s.metadata.get('source_coverage')=='incomplete')
    for ingredient,observations in groups.items():
        by_source=defaultdict(list)
        for o in observations: by_source[o.source_id].append(o)
        for source_id,items in by_source.items():
            if len(items)>1: add('POSSIBLE_DUPLICATE',ingredient,items,'Multiple entries in this source share an ingredient. This may represent separate instructions or duplicate records; review is needed.')
        absent=set(sources)-set(by_source)
        for source_id in sorted(absent):
            if source_id in unresolved_sources:
                add('UNCERTAIN',ingredient,observations,'Unresolved identity or incomplete source coverage prevents confirming whether this medication is absent.',source_id)
            else:
                add('MEDICATION_ONLY_IN_SOURCE',ingredient,observations,'This ingredient is recorded in the displayed source(s) but has no identified record in the other source. Absence does not establish discontinuation.',source_id)
                add('MISSING_FROM_SOURCE',ingredient,observations,'No identified entry for this ingredient was found in the other supplied source. Source completeness and current intent need confirmation.',source_id)
        for left,right in combinations(by_source,2):
            # Never arbitrarily pair several records with the same ingredient.
            if len(by_source[left])>1 or len(by_source[right])>1:
                add('UNCERTAIN',ingredient,by_source[left]+by_source[right],'Multiple entries prevent an unambiguous record-to-record comparison.');continue
            a,b=by_source[left][0],by_source[right][0];na,nb=lookup[a.observation_id],lookup[b.observation_id]
            mismatch=False;uncertain=[]
            if na.strength is None or nb.strength is None: uncertain.append('strength is missing or not safely normalized')
            elif (na.strength,na.unit)!=(nb.strength,nb.unit):
                add('STRENGTH_MISMATCH',ingredient,[a,b],'These sources state different strengths. MedLens cannot determine which is currently intended.');mismatch=True
            if na.normalized_frequency is None or nb.normalized_frequency is None: uncertain.append('frequency is missing or not safely normalized')
            elif na.normalized_frequency!=nb.normalized_frequency:
                # Interval schedules and daily-count schedules cannot be presumed equivalent.
                if (na.normalized_frequency.startswith('every_') != nb.normalized_frequency.startswith('every_')):
                    uncertain.append('an interval schedule and a daily-count schedule cannot be assumed equivalent')
                else:
                    add('FREQUENCY_MISMATCH',ingredient,[a,b],'These sources state different frequencies. MedLens cannot determine which instruction is currently intended.');mismatch=True
            for field,label in [('route','route'),('dose_form','dose form')]:
                x,y=getattr(na,field),getattr(nb,field)
                if not x or not y: uncertain.append(label+' is missing')
                elif x!=y: uncertain.append(label+' differs')
            # Unit dose, PRN indications, duration and extra instruction clauses remain visible.
            if clean(a.instruction_raw)!=clean(b.instruction_raw):
                uncertain.append('instruction text differs and may include dose, duration or timing details')
            if a.confidence<.8 or b.confidence<.8: uncertain.append('extraction confidence is low')
            if uncertain: add('UNCERTAIN',ingredient,[a,b],'Comparison needs confirmation: '+ '; '.join(uncertain)+'.')
            elif not mismatch: add('MATCH',ingredient,[a,b],'The recorded identity, strength, frequency, route and form agree. This does not establish that either instruction is currently intended.')
    return {'discrepancies':findings,'normalized':[n.model_dump() for n in normalized],'summary':dict(Counter(f['type'] for f in findings)),'safety_note':SAFETY_NOTE,'terminology_mode':request.terminology_mode}
