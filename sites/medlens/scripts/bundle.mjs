import {readFile,writeFile} from 'node:fs/promises';
const worker=new URL('../worker/',import.meta.url);
const core=await readFile(new URL('core.mjs',worker),'utf8');
const assets=await readFile(new URL('assets.mjs',worker),'utf8');
const fixtures=await readFile(new URL('fixtures.mjs',worker),'utf8');
const fixtureRuntime=(await readFile(new URL('fixture-runtime.mjs',worker),'utf8')).replace("import {fixtureData} from './fixtures.mjs';",'');
const entry=(await readFile(new URL('index.js',worker),'utf8')).replace("import {source,textObservations,reconcile} from './core.mjs';",'').replace("import {assets} from './assets.mjs';",'').replace("import {fixtureListing,fixtureImage,fixtureReplay} from './fixture-runtime.mjs';",'');
await writeFile(new URL('bundle.js',worker),core+'\n'+assets+'\n'+fixtures+'\n'+fixtureRuntime+'\n'+entry);
console.log('Bundled self-contained MedLens hosted worker');
