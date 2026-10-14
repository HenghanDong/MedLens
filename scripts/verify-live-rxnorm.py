"""Network smoke check, separate from offline benchmark."""
import asyncio,json
from pathlib import Path
from backend.models import MedicationObservation
from backend.normalization import TerminologyService
async def main():
    results=[]
    for name in ['metformin','Glucophage','atorvastatin','Metfornin']:
        n=await TerminologyService('live').normalize(MedicationObservation(source_id='smoke',drug_name_raw=name))
        results.append(dict(query=name,**n.model_dump()))
    output=dict(kind='live network smoke check, not a normalization accuracy benchmark',results=results)
    Path('evaluation/results/rxnorm-live.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output,indent=2))
asyncio.run(main())
