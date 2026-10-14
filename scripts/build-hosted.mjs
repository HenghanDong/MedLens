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
    body=body.replace('<label class="dropzone"', '<p class="gentle-note" role="note" id="hosted-capabilities">Hosted demo: text comparisons. Photo/PDF reading requires local setup. Transcribe the visible source text below.</p><label class="dropzone"');
    body=body.replace('Photos and text are sent to the server for extraction.', 'Text is sent to the server for extraction. Hosted photos and PDFs require manual transcription.');
  }
  assets[file==='index.html'?'/':'/'+file]={body,type};
}
assets['/index.html']=assets['/'];
await writeFile(path.join(target,'assets.mjs'),'export const assets='+JSON.stringify(assets)+';\n');
await import('../sites/medlens/scripts/bundle.mjs');
console.log('Synced current frontend into hosted assets');
