/* Records genuine browser interactions against the running offline mock app. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dhh/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs');const path=require('node:path');const assert=require('node:assert/strict');
const base=process.env.MEDLENS_URL || 'http://127.0.0.1:8000';const out=path.resolve(__dirname,'../artifacts/demo');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const context=await browser.newContext({viewport:{width:1366,height:900},recordVideo:{dir:out,size:{width:1366,height:900}}});
 const page=await context.newPage();const video=page.video();const timeline=[];const extractionEvidence=[];const started=Date.now();
 const mark=text=>timeline.push({seconds:Math.round((Date.now()-started)/1000),text});const hold=seconds=>page.waitForTimeout(seconds*1000);
 page.on('response',async response=>{if(response.url().endsWith('/api/extract')&&response.status()===200){const data=await response.json();extractionEvidence.push({metadata:data.source?.metadata,observations:data.observations?.length});}});
 try{
  const health=await(await page.request.get(base+'/api/health')).json();assert.equal(health.extractor_provider,'mock');assert.equal(health.paid_inference_enabled,false);
  await page.goto(base,{waitUntil:'domcontentloaded'});await page.locator('.fixture-card').first().waitFor();await page.locator('#status').filter({hasText:'Synthetic demo loaded'}).waitFor();
  mark('MedLens: evidence for a safer medication conversation.');await hold(3);
  await page.locator('#start-new').click();await hold(1);mark('Offline mock provider: no API key, no image-reading model. Synthetic fixtures are downloadable.');await hold(7);
  await page.locator('[data-fixture="discharge-list"]').click();await page.locator('#screen-review').waitFor({state:'visible'});await hold(1);
  await page.locator('.review-card summary').first().click();await page.locator('.review-card').first().scrollIntoViewIfNeeded();mark('The real fixture file is uploaded. Bundled annotations return with MOCK FIXTURE REPLAY provenance.');await hold(8);
  await page.locator('.step[data-screen=sources]').click();await page.locator('[data-fixture="bottle-metformin-daily"]').click();await page.locator('#screen-review').waitFor({state:'visible'});await hold(1);
  const bottle=page.locator('.review-card').last();await bottle.locator('summary').click();await bottle.scrollIntoViewIfNeeded();mark('Add the separate bottle source: its label says once daily. The source image stays available for inspection.');await hold(8);
  const strength=bottle.locator('[data-field=strength_raw]');await bottle.locator('[data-confirm]').check();await strength.fill('0.5 g');assert.equal(await bottle.locator('[data-confirm]').isChecked(),false);
  mark('A manual correction clears confirmation. The original image and quoted evidence stay unchanged.');await hold(6);await strength.fill('500 mg');
  for(const checkbox of await page.locator('[data-confirm]').all())await checkbox.check();mark('Confirm every observation against the source before comparison.');await hold(4);
  await page.locator('#run-comparison').click();await page.locator('#screen-results').waitFor({state:'visible'});await hold(1);mark('Deterministic comparison shows the frequency difference without choosing which instruction is current.');await hold(8);
  await page.locator('.finding summary').first().click();await page.locator('.finding').first().scrollIntoViewIfNeeded();mark('Open the evidence: both sources remain traceable, and the report visibly identifies mock fixture replay.');await hold(8);
  await page.locator('#start-new').click();
  const generator=await browser.newPage({viewport:{width:640,height:480}});await generator.setContent('<div style="position:fixed;inset:0;background:linear-gradient(135deg,#284b48,#bc893e,#34436c);display:grid;place-items:center;color:white;font:32px Arial">UNREGISTERED SYNTHETIC IMAGE</div>');const unknown=await generator.screenshot();await generator.close();
  await page.locator('#source-file').setInputFiles({name:'unknown-synthetic-image.png',mimeType:'image/png',buffer:unknown});
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/extract')&&r.request().method()==='POST');await page.locator('#source-form button[type=submit]').click();const data=await(await pending).json();assert.equal(data.observations.length,0);
  await page.locator('#source-list').scrollIntoViewIfNeeded();mark('An unregistered image produces zero observations. The offline provider abstains; no OCR or model success is claimed.');await hold(9);
  await page.locator('#workspace').scrollIntoViewIfNeeded();mark('Research prototype. Review unresolved medication differences with a pharmacist or clinician.');await hold(5);
  fs.writeFileSync(path.join(out,'recording-evidence.json'),JSON.stringify({base,health,elapsed_seconds:Math.round((Date.now()-started)/1000),timeline,extractionEvidence},null,2));
 }finally{await context.close();await video.saveAs(path.join(out,'medlens-offline-demo.webm'));await video.delete();await browser.close();}
 const evidence=JSON.parse(fs.readFileSync(path.join(out,'recording-evidence.json')));
 const ffmpeg=process.env.FFMPEG_PATH || path.join(require('node:os').homedir(),'Library/Caches/ms-playwright/ffmpeg-1011/ffmpeg-mac');
 const inspected=require('node:child_process').spawnSync(ffmpeg,['-hide_banner','-i',path.join(out,'medlens-offline-demo.webm')],{encoding:'utf8'});
 const duration=inspected.stderr?.match(/Duration: (\d+):(\d+):([\d.]+)/);
 evidence.video_duration_seconds=duration ? Number(duration[1])*3600+Number(duration[2])*60+Number(duration[3]) : evidence.elapsed_seconds;
 evidence.caption_offset_seconds=0;
 fs.writeFileSync(path.join(out,'recording-evidence.json'),JSON.stringify(evidence,null,2));
 const stamp=seconds=>new Date(seconds*1000).toISOString().slice(11,23);
 const captions='WEBVTT\n\n'+evidence.timeline.map((entry,index)=>`${stamp(entry.seconds+evidence.caption_offset_seconds)} --> ${stamp(evidence.timeline[index+1] ? evidence.timeline[index+1].seconds+evidence.caption_offset_seconds : evidence.video_duration_seconds)}\n${entry.text}\n`).join('\n');
 fs.writeFileSync(path.join(out,'medlens-offline-demo.vtt'),captions);
 console.log(`Recorded ${evidence.elapsed_seconds}s to ${path.join(out,'medlens-offline-demo.webm')}`);
})().catch(e=>{console.error(e);process.exit(1)});
