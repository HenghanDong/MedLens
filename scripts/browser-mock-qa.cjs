/* Offline fixture UI integration. Uses real fixture bytes and real extraction APIs. */
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dhh/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('node:fs'); const path=require('node:path'); const assert=require('node:assert/strict');
const base=process.env.MEDLENS_URL || 'http://127.0.0.1:8000';
const out=path.resolve(__dirname,'../docs/screenshots'); fs.mkdirSync(out,{recursive:true});
const runtime=process.env.QA_RUNTIME || 'python'; const shot=name=>path.join(out,(runtime==='hosted'?'hosted-':'')+name);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const checks=[],errors=[];
 try {
  const page=await browser.newPage({viewport:{width:1440,height:1100}}); page.on('pageerror',e=>errors.push(e.message));
  const health=await (await page.request.get(base+'/api/health')).json();
  assert.equal(health.extractor_provider,'mock'); assert.equal(health.paid_inference_enabled,false); assert.equal(health.arbitrary_image_reading,false);
  const {fixtures}=await (await page.request.get(base+'/api/fixtures')).json(); assert.ok(fixtures.length>=3);
  await page.goto(base,{waitUntil:'domcontentloaded'});
  await page.locator('#status').filter({hasText:'Synthetic demo loaded'}).waitFor();
  await page.locator('.fixture-card').first().waitFor();
  assert.match(await page.locator('#provider-name').innerText(),/Offline mock/);
  assert.equal(await page.locator('#extraction-provider').inputValue(),'mock');
  await page.locator('#start-new').click();
  await page.screenshot({path:shot('07-offline-fixture-gallery.png'),fullPage:true});
  checks.push('Health and UI disclose default mock, no paid inference, no arbitrary image reading.');
  for(const fixture of fixtures){
   const response=await page.request.get(base+fixture.file_url); assert.equal(response.status(),200); assert.ok((await response.body()).length>100);
  }
  checks.push('Every listed synthetic fixture has a downloadable image.');
  const readable=fixtures.filter(f=>f.mock_readable!==false);
  const discharge=readable.find(f=>f.source_type==='discharge');
  const bottle=readable.find(f=>f.source_type==='bottle');
  assert.ok(discharge && bottle,'Readable discharge and bottle fixtures exist');
  for(const fixture of [discharge,bottle]){
   const pending=page.waitForResponse(r=>r.url().endsWith('/api/extract') && r.request().method()==='POST');
   await page.locator(`[data-fixture="${fixture.fixture_id}"]`).click();
   const response=await pending; assert.equal(response.status(),200); const data=await response.json();
   assert.equal(data.source.metadata.extraction_kind,'fixture_replay');
   assert.equal(data.source.metadata.fixture_id,fixture.fixture_id);
   assert.ok(data.observations.length>0);
   await page.locator('#screen-review').waitFor({state:'visible'});
   assert.ok(await page.locator('#review-list .mock-badge').filter({hasText:'MOCK FIXTURE REPLAY'}).count()>0);
   await page.locator('.step[data-screen=sources]').click();
  }
  checks.push('Gallery uploads actual discharge and bottle files; APIs identify their fixture replay provenance.');
  await page.locator('#to-review').click(); await page.locator('.review-card summary').first().click();
  const first=page.locator('.review-card').first(); assert.ok(await first.locator('.evidence-source img').count());
  const original=await first.locator('blockquote').innerText(); const field=first.locator('[data-field=strength_raw]'); const value=await field.inputValue();
  await first.locator('[data-confirm]').check(); await field.fill('999 mg'); assert.equal(await first.locator('[data-confirm]').isChecked(),false);
  assert.equal(await first.locator('blockquote').innerText(),original); await field.fill(value);
  await page.screenshot({path:shot('08-offline-fixture-review.png'),fullPage:true});
  for(const c of await page.locator('[data-confirm]').all()) await c.check();
  await page.locator('#run-comparison').click(); await page.locator('#screen-results').waitFor({state:'visible'});
  assert.equal(await page.locator('#report-provenance').isVisible(),true); assert.ok(await page.locator('.finding').count());
  await page.locator('.finding summary').first().click(); assert.ok(await page.locator('.finding details[open] img').count());
  await page.screenshot({path:shot('09-offline-fixture-results.png'),fullPage:true});
  checks.push('Review preserves source image/text through edits and requires reconfirmation; report keeps mock replay provenance and evidence images.');
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.screenshot({path:shot('10-offline-mobile-results.png'),fullPage:true});
  await page.locator('#start-new').click();
  const generator=await browser.newPage({viewport:{width:640,height:480}});
  await generator.setContent('<div style="position:fixed;inset:0;background:linear-gradient(135deg,#284b48,#bc893e,#34436c);display:grid;place-items:center;color:white;font:32px Arial">UNREGISTERED SYNTHETIC IMAGE</div>');
  const unknown=await generator.screenshot(); await generator.close();
  await page.locator('#source-file').setInputFiles({name:'unknown-image.png',mimeType:'image/png',buffer:unknown});
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/extract')&&r.request().method()==='POST');
  await page.locator('#source-form button[type=submit]').click(); const unknownResponse=await pending; const unknownData=await unknownResponse.json();
  assert.equal(unknownData.observations.length,0); assert.equal(unknownData.source.metadata.extraction_kind,'fixture_lookup');
  await page.locator('#status').filter({hasText:'0 medication observations'}).waitFor();
  assert.match(await page.locator('#source-list').innerText(),/Unknown image · no extraction/);
  assert.equal(await page.locator('.review-card').count(),0);
  await page.screenshot({path:shot('11-offline-unknown-image.png'),fullPage:true});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  checks.push('Unknown uploaded image abstains with zero observations and an explicit no-extraction message.');
  await page.route('**/api/health',route=>route.fulfill({json:{...health,extractor_provider:'openai',paid_inference_enabled:true}}));
  await page.reload({waitUntil:'domcontentloaded'}); await page.locator('#status').filter({hasText:'Synthetic demo loaded'}).waitFor();
  await page.locator('#provider-name').filter({hasText:'Server extraction capabilities'}).waitFor();
  let extractions=0; page.on('request',request=>{if(request.url().endsWith('/api/extract')) extractions++;});
  await page.locator('#source-file').setInputFiles({name:'unknown-image.png',mimeType:'image/png',buffer:unknown});
  await page.locator('#source-form button[type=submit]').click();
  await page.locator('#status').filter({hasText:'File uploads are paused'}).waitFor(); assert.equal(extractions,0);
  checks.push('A simulated nonmock capability report blocks file submission before any extraction request.');
  assert.deepEqual(errors,[]); checks.push('Mobile has no page overflow; no uncaught browser errors.');
  fs.writeFileSync(path.join(out,(runtime==='hosted'?'hosted-':'')+'mock-qa-results.json'),JSON.stringify({base,runtime,provider:health.extractor_provider,checks,errors},null,2));
  console.log(checks.join('\n'));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
