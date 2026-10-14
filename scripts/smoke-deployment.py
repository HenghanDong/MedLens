import asyncio,json,os
from pathlib import Path
import httpx
URL=os.environ.get('MEDLENS_URL','https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site')
async def main():
    async with httpx.AsyncClient(base_url=URL,timeout=30,follow_redirects=True) as client:
        health=await client.get('/api/health');health.raise_for_status()
        demo=await client.get('/api/demo');demo.raise_for_status();d=demo.json()
        for o in d['observations']:o['confirmed']=True
        payload={k:d[k] for k in ['sources','observations','terminology_mode']}
        report=await client.post('/api/reconcile',json=payload);report.raise_for_status()
        assert {'MATCH','FREQUENCY_MISMATCH','UNCERTAIN'}<={x['type'] for x in report.json()['discrepancies']}
        extraction=await client.post('/api/extract',data={'source_id':'smoke','text':'Metformin | 500 mg | BID | tablet | oral'})
        extraction.raise_for_status();assert extraction.json()['observations'][0]['drug_name_raw']=='Metformin'
        bad=await client.post('/api/reconcile',json={'sources':[],'observations':[]});assert bad.status_code==422
        output=dict(url=URL,health=health.json(),demo_comparison_status=report.status_code,summary=report.json()['summary'],text_extraction_status=extraction.status_code,invalid_input_status=bad.status_code,passed=True)
        Path(os.environ.get('MEDLENS_SMOKE_OUTPUT','evaluation/results/deployment-smoke.json')).write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output,indent=2))
asyncio.run(main())
