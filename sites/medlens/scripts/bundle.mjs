import {readFile,writeFile} from 'node:fs/promises';
const worker=new URL('../worker/',import.meta.url);
const core=await readFile(new URL('core.mjs',worker),'utf8');
const assets=await readFile(new URL('assets.mjs',worker),'utf8');
const entry=(await readFile(new URL('index.js',worker),'utf8')).replace("import {source,textObservations,reconcile} from './core.mjs';",'').replace("import {assets} from './assets.mjs';",'');
await writeFile(new URL('bundle.js',worker),core+'\n'+assets+'\n'+entry);
console.log('Bundled self-contained MedLens hosted worker');
