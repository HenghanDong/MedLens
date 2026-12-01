import re
from decimal import Decimal, InvalidOperation
import httpx
from .models import MedicationObservation, NormalizedMedication
from .regimen import normalized_dose, normalized_duration, normalized_concentration, COMPLEX

# Small explicit synthetic-demo vocabulary. Not a complete clinical terminology.
DEMO_TERMS = {
 'metformin': ('metformin','6809'), 'glucophage': ('metformin','6809'),
 'atorvastatin': ('atorvastatin','83367'), 'lipitor': ('atorvastatin','83367'),
 'lisinopril': ('lisinopril','29046'), 'prinivil': ('lisinopril','29046'),
 'amlodipine': ('amlodipine','17767'), 'norvasc': ('amlodipine','17767'),
 'omeprazole': ('omeprazole','7646'), 'prilosec': ('omeprazole','7646'),
 'acetaminophen': ('acetaminophen','161'), 'tylenol': ('acetaminophen','161'),
 'aspirin': ('aspirin','1191'), 'levothyroxine': ('levothyroxine','10582'),
}

def clean(value: str | None) -> str:
    return re.sub(r'\s+', ' ', (value or '').strip().lower())

def frequency(value: str | None) -> str | None:
    v = clean(value).replace('.', '')
    groups = {
      'daily': ['daily','once daily','once a day','qd','qday','every day'],
      'twice_daily': ['bid','twice daily','twice a day','two times daily'],
      'three_times_daily': ['tid','three times daily','three times a day'],
      'four_times_daily': ['qid','four times daily','four times a day'],
      'every_12_hours': ['q12h','every 12 hours','every twelve hours'],
      'every_8_hours': ['q8h','every 8 hours','every eight hours'],
      'every_6_hours': ['q6h','every 6 hours'],
      'as_needed': ['prn','as needed'],
      'nightly': ['nightly','at bedtime','qhs'],
      'weekly': ['weekly','once weekly','once a week'],
    }
    for normalized, aliases in groups.items():
        if v in aliases: return normalized
    return None

def strength(value: str | None) -> tuple[str | None,str | None]:
    m = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(mcg|µg|ug|mg|g)\s*',value or '',re.I)
    if not m: return None,None
    unit=m[2].lower()
    number=Decimal(m[1])*{'g':Decimal(1000),'mg':Decimal(1),'mcg':Decimal('.001'),'µg':Decimal('.001'),'ug':Decimal('.001')}[unit]
    if number <= 0: return None,None
    return format(number.normalize(),'f'),'mg'

def normalized_base(o):
    amount,unit=strength(o.strength_raw)
    route=clean(o.route_raw)
    route={'po':'oral','by mouth':'oral','orally':'oral'}.get(route,route)
    form=clean(o.dose_form_raw)
    form={'tablets':'tablet','capsules':'capsule'}.get(form,form)
    quantity,dose_unit=normalized_dose(o.dose_raw)
    instruction=' '.join(v for v in [o.instruction_raw,o.regimen_raw,o.frequency_raw] if v)
    return NormalizedMedication(observation_id=o.observation_id,strength=amount,unit=unit,route=route or None,dose_form=form or None,normalized_frequency=frequency(o.frequency_raw),dose_quantity=quantity,dose_unit=dose_unit,duration=normalized_duration(o.duration_raw),complex_regimen=bool(COMPLEX.search(instruction)),concentration=normalized_concentration(o.strength_raw))

class TerminologyService:
    def __init__(self, mode='demo', transport=None):
        self.mode=mode
        self.transport=transport
    async def normalize(self,o: MedicationObservation):
        n=normalized_base(o)
        name=clean(o.drug_name_raw)
        if self.mode=='demo':
            if name in DEMO_TERMS:
                ingredient,rxcui=DEMO_TERMS[name]
                n.canonical_name=n.ingredient=ingredient
                n.rxcui=rxcui
                n.normalization_method='curated_demo_exact'
                n.normalization_confidence=1
                n.ambiguity_status='resolved'
            return n
        try:
            async with httpx.AsyncClient(base_url='https://rxnav.nlm.nih.gov/REST/',timeout=8,transport=self.transport) as client:
                for search,method in [(0,'rxnorm_exact'),(1,'rxnorm_normalized')]:
                    r=await client.get('rxcui.json',params={'name':name,'search':search,'allsrc':0}); r.raise_for_status()
                    ids=r.json().get('idGroup',{}).get('rxnormId',[])
                    if len(ids)>1:
                        n.candidates=[{'rxcui':i} for i in ids]; n.ambiguity_status='ambiguous'; return n
                    if len(ids)==1:
                        r=await client.get(f'rxcui/{ids[0]}/related.json',params={'tty':'IN'});r.raise_for_status()
                        ingredients=[p for g in r.json().get('relatedGroup',{}).get('conceptGroup',[]) for p in g.get('conceptProperties',[])]
                        if not ingredients: n.ambiguity_status='unresolved_ingredient';return n
                        ingredients=sorted(ingredients,key=lambda p:p['rxcui'])
                        n.ingredient=n.canonical_name=' / '.join(p['name'].lower() for p in ingredients)
                        n.rxcui='+'.join(p['rxcui'] for p in ingredients)
                        n.normalization_method=method;n.normalization_confidence=1 if search==0 else .95;n.ambiguity_status='resolved';return n
                r=await client.get('approximateTerm.json',params={'term':name,'maxEntries':5});r.raise_for_status()
                n.candidates=r.json().get('approximateGroup',{}).get('candidate',[])
                n.ambiguity_status='needs_confirmation' if n.candidates else 'unresolved'
                n.normalization_method='rxnorm_approximate_candidates'
        except (httpx.HTTPError,ValueError,KeyError,TypeError):
            n.normalization_method='rxnorm_unavailable';n.ambiguity_status='unresolved'
        return n
