import re
from collections import Counter, defaultdict
from itertools import combinations
from uuid import uuid4
from .models import ReconcileRequest
from .normalization import TerminologyService, clean
from .provenance import valid_receipt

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
            return any(e.field == field and e.confidence >= .8 and re.search(pattern, e.original_text) and anchored(o,e) for e in o.evidence)
        def anchored(o,e):
            source=sources[o.source_id]
            if o.review_status=='human_transcribed':
                reviewed=next((row for row in source.metadata.get('reviewed_observations',[]) if isinstance(row,dict) and row.get('observation_id')==o.observation_id),None)
                fields=('drug_name_raw','strength_raw','frequency_raw','route_raw','dose_form_raw','instruction_raw','dose_raw','duration_raw','regimen_raw')
                return valid_receipt(source) and bool(reviewed) and e.kind=='manual' and e.model_dump() in reviewed.get('evidence',[]) and all(reviewed.get(field)==getattr(o,field) for field in fields)
            if e.kind=='manual':return False
            if e.kind=='model':return False
            # OCR occurrence alone cannot validate a model's association of a
            # strength/instruction to a particular medicine in a multi-row image.
            # Keep this unbenchmarked optional adapter review-only.
            if source.metadata.get('extraction_kind')=='model_inference':return False
            image_origin=source.metadata.get('extraction_kind') in {'fixture_replay','local_ocr','ocr','model_inference'} or source.metadata.get('provider')=='local_ocr'
            if image_origin:
                original=next((row for row in source.metadata.get('extraction_observations',[]) if isinstance(row,dict) and row.get('observation_id')==o.observation_id),None)
                if not original or original.get(e.field)!=getattr(o,e.field,None) or e.model_dump() not in original.get('evidence',[]):return False
            if source.metadata.get('extraction_kind')=='fixture_replay':
                return valid_receipt(source) and bool(e.image_reference)
            if e.kind=='ocr' or source.metadata.get('extraction_kind')=='model_inference' or source.metadata.get('provider')=='local_ocr':
                return valid_receipt(source) and e.kind=='ocr' and bool(e.image_reference) and any(
                    line.get('text')==e.original_text and line.get('bounding_box')==e.bounding_box
                    for line in source.metadata.get('ocr_lines',[]) if isinstance(line,dict))
            # A field cannot borrow another medication row's quote in the same source.
            name_pattern=r'(?<![\w.])'+re.escape(o.drug_name_raw)+r'(?![\w.])'
            return bool(source.text) and e.original_text in source.text and e.kind in {'source_text','manual'} and bool(re.search(name_pattern,e.original_text))
        supported=all(
            o.evidence and o.confidence >= .8
            and all(e.original_text and anchored(o,e) for e in o.evidence)
            and all(field_supported(o, field, value) for field, value in [
                ('drug_name_raw',o.drug_name_raw), ('strength_raw',o.strength_raw),
                ('frequency_raw',o.frequency_raw), ('route_raw',o.route_raw),
                ('dose_form_raw',o.dose_form_raw), ('instruction_raw',o.instruction_raw),
                ('dose_raw',o.dose_raw),('duration_raw',o.duration_raw),('regimen_raw',o.regimen_raw)
            ] if value)
            for o in observations
        )
        values=[{'source_id':o.source_id,'observation_id':o.observation_id,'drug_name':o.drug_name_raw,'strength':o.strength_raw,'frequency':o.frequency_raw,'route':o.route_raw,'dose_form':o.dose_form_raw,'dose':o.dose_raw,'duration':o.duration_raw,'regimen':o.regimen_raw} for o in observations]
        if missing_source: values.append({'source_id':missing_source,'observation_id':None,'drug_name':None,'strength':None,'frequency':None,'route':None,'dose_form':None})
        if not supported:
            kind='UNCERTAIN'
            explanation='The available evidence does not verify the proposed comparison. Confirm each field against the original source.'
        human=any(o.review_status=='human_transcribed' for o in observations)
        findings.append({'discrepancy_id':str(uuid4()),'type':kind,'medication':medication,'source_values':values,'evidence':evidence,'verification':('human_reviewed' if human else 'supported') if supported and kind!='UNCERTAIN' else 'uncertain','evidence_basis':'self_reported_human_transcription' if human else 'machine_or_supplied_text','confidence':None if human else min([o.confidence for o in observations] or [0]) if supported else 0,'requires_review':kind!='MATCH' or not supported,'explanation':explanation if supported else explanation+' Evidence could not fully verify this comparison; confirm against the original source.'})
    groups=defaultdict(list)
    for o in request.observations:
        n=lookup[o.observation_id]
        if n.ambiguity_status!='resolved':
            add('UNCERTAIN',o.drug_name_raw,[o],'Medication identity is unresolved. Candidate names are suggestions for review, not confirmed identities.')
        else: groups[n.ingredient].append(o)
    unresolved_sources={o.source_id for o in request.observations if lookup[o.observation_id].ambiguity_status!='resolved'}
    unresolved_sources.update(s.source_id for s in request.sources if s.metadata.get('source_coverage')=='incomplete')
    if not request.observations:
        for source_id in sources:
            add('UNCERTAIN','Unparsed source',[],'No medication observations were available from this source. This cannot establish agreement or absence. Review the original evidence or enter its visible text.',source_id)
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
            if a.dose_raw or b.dose_raw:
                if not na.dose_quantity or not nb.dose_quantity:
                    uncertain.append('dose is missing or not safely normalized')
                elif na.dose_unit!=nb.dose_unit:
                    uncertain.append('dose units cannot be assumed equivalent')
                elif na.dose_quantity!=nb.dose_quantity:
                    add('DOSE_MISMATCH',ingredient,[a,b],'These sources state different amounts per administration. Product strength is shown separately. MedLens cannot determine which instruction is currently intended.');mismatch=True
            if a.duration_raw or b.duration_raw:
                if not na.duration or not nb.duration:uncertain.append('duration is missing or not safely normalized')
                elif na.duration!=nb.duration:
                    add('DURATION_MISMATCH',ingredient,[a,b],'These sources state different treatment durations. MedLens cannot determine which instruction is currently intended.');mismatch=True
            if na.complex_regimen or nb.complex_regimen or a.regimen_raw or b.regimen_raw:
                uncertain.append('conditional, as-needed or complex instructions require human review even when their text agrees')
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
