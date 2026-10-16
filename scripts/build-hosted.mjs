import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const target=path.join(root,'sites/medlens/worker');
await mkdir(target,{recursive:true});
const assets={};
for(const [file,type]of [['index.html','text/html; charset=utf-8'],['styles.css','text/css; charset=utf-8'],['app.js','text/javascript; charset=utf-8']]){
  let body=await readFile(path.join(root,'frontend',file),'utf8');
  if(file==='index.html'){
    body=body.replace('<label class="dropzone"', '<p class="gentle-note" role="note" id="hosted-capabilities">Offline mock demo: known synthetic image fixtures replay annotations. Unknown photos and PDFs require manual transcription.</p><label class="dropzone"');
    body=body.replace('Photos and text are sent to the server for extraction.', 'Text is sent to the server for extraction. Known synthetic images use labeled mock replay; unknown photos and PDFs require manual transcription.');
  }
  assets[file==='index.html'?'/':'/'+file]={body,type};
}
assets['/index.html']=assets['/'];
await writeFile(path.join(target,'assets.mjs'),'export const assets='+JSON.stringify(assets)+';\n');
const manifestPath=path.join(root,'datasets/vision/manifest.json');
const manifest=JSON.parse(await readFile(manifestPath,'utf8'));
const fixtureData=[];
for(const fixture of manifest.fixtures){
  const fixturePath=path.resolve(path.dirname(manifestPath),fixture.image_path);
  if(!fixturePath.startsWith(path.dirname(manifestPath)+path.sep))throw Error('Unsafe fixture path');
  const bytes=await readFile(fixturePath);
  const {createHash}=await import('node:crypto');
  if(createHash('sha256').update(bytes).digest('hex')!==fixture.sha256)throw Error('Fixture hash mismatch: '+fixture.fixture_id);
  fixtureData.push({...fixture,base64:bytes.toString('base64')});
}
await writeFile(path.join(target,'fixtures.mjs'),'export const fixtureData='+JSON.stringify(fixtureData)+';\n');
await import('../sites/medlens/scripts/bundle.mjs');
console.log('Synced current frontend into hosted assets');
