/* Uses installed official Chrome's native H.264 recorder; no extra codec install. */
const fs=require('node:fs');const path=require('node:path');const crypto=require('node:crypto');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dhh/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..');const input=fs.existsSync(path.join(root,'artifacts/demo/medlens-offline-demo.webm'))?path.join(root,'artifacts/demo/medlens-offline-demo.webm'):path.join(root,'submission/demo/original-recording.webm');const out=path.join(root,'submission/MedLens-Demo.mp4');const demo=path.join(root,'submission/demo');fs.mkdirSync(demo,{recursive:true});
const evidence=JSON.parse(fs.readFileSync(path.join(root,'submission/demo/recording-evidence.json')));fs.writeFileSync(out,Buffer.alloc(0));
(async()=>{
 const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']});
 const page=await browser.newPage({viewport:{width:1920,height:1080}});
 await page.route('http://medlens-recording.local/**',route=>route.request().url().endsWith('recording.webm')?route.fulfill({path:input,contentType:'video/webm'}):route.fulfill({contentType:'text/html',body:'<!doctype html><style>body{margin:0;background:#eee}video{position:absolute;left:0;top:0;width:320px;height:210px}canvas{position:absolute;left:0;top:0;width:1920px;height:1080px}</style><title>Captioning the recorded demo</title><video id="source" muted playsinline></video><canvas id="output" width="1920" height="1080"></canvas>'}));
 const orderedChunks=new Map();let nextChunk=0;
 await page.exposeFunction('writeMp4Chunk',(index,base64)=>{orderedChunks.set(index,Buffer.from(base64,'base64'));while(orderedChunks.has(nextChunk)){fs.appendFileSync(out,orderedChunks.get(nextChunk));orderedChunks.delete(nextChunk++);}});
 try {
  await page.goto('http://medlens-recording.local/',{waitUntil:'domcontentloaded'});
  console.log('Encoding actual footage to H.264 MP4 with visible captions…');
  const result=await page.evaluate(async timeline=>{
   const video=document.getElementById('source');video.src='/recording.webm';await new Promise((resolve,reject)=>{video.onloadedmetadata=resolve;video.onerror=()=>reject(new Error('Source video could not be decoded.'));});
   const canvas=document.getElementById('output'),ctx=canvas.getContext('2d');const mimeType='video/mp4;codecs=avc1.42001E';if(!MediaRecorder.isTypeSupported(mimeType))throw new Error('Native MP4 recorder unavailable.');
   const stream=canvas.captureStream(0),track=stream.getVideoTracks()[0];
   const recorder=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:4500000});const pending=[];let chunkIndex=0,drawCalls=0;
   recorder.ondataavailable=event=>{const index=chunkIndex++;if(event.data.size)pending.push(new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=async()=>{try{await window.writeMp4Chunk(index,reader.result.split(',')[1]);resolve();}catch(e){reject(e);}};reader.onerror=reject;reader.readAsDataURL(event.data);}));};
   const stopped=new Promise(resolve=>recorder.onstop=resolve);let active=true;
   const draw=()=>{
    ctx.fillStyle='#f7f6f0';ctx.fillRect(0,0,1920,1080);
    const scale=Math.min(1920/video.videoWidth,950/video.videoHeight);const width=video.videoWidth*scale,height=video.videoHeight*scale;ctx.drawImage(video,(1920-width)/2,0,width,height);
    ctx.fillStyle='#183f36';ctx.fillRect(0,950,1920,130);ctx.textAlign='center';ctx.fillStyle='#b5d8c8';ctx.font='600 17px Arial';ctx.fillText('ACTUAL APP RECORDING  •  OFFLINE MOCK FIXTURE REPLAY  •  NO OCR OR PAID INFERENCE',960,978);
    const item=[...timeline].reverse().find(entry=>video.currentTime>=entry.seconds)||timeline[0];
    ctx.fillStyle='#ffffff';ctx.font='500 30px Arial';const words=item.text.split(' '),lines=[];let line='';for(const word of words){const next=line?line+' '+word:word;if(ctx.measureText(next).width>1740&&line){lines.push(line);line=word;}else line=next;}if(line)lines.push(line);
    lines.slice(0,2).forEach((text,index)=>ctx.fillText(text,960,1018+index*37));
    drawCalls++;track.requestFrame();
   };
   await video.play();await new Promise(resolve=>video.requestVideoFrameCallback(resolve));draw();recorder.start(1000);const timer=setInterval(draw,40);await new Promise((resolve,reject)=>{video.onended=resolve;video.onerror=reject;});clearInterval(timer);active=false;draw();recorder.stop();await stopped;await Promise.all(pending);
   return {source_duration_seconds:video.duration,draw_calls:drawCalls,source_ended_at:video.currentTime,source_width:video.videoWidth,source_height:video.videoHeight,output_width:1920,output_height:1080,mime_type:recorder.mimeType,caption_style:'Visible caption band below uncropped actual footage; no audio.'};
  },evidence.timeline);
  const finalized=path.join(demo,'finalized-demo.mp4');const conversion=require('node:child_process').spawnSync('/usr/bin/avconvert',['--source',out,'--preset','PresetPassthrough','--output',finalized,'--replace'],{encoding:'utf8'});if(conversion.status!==0)throw new Error('MP4 container finalization failed: '+conversion.stderr);fs.renameSync(finalized,out);
  const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  fs.writeFileSync(path.join(demo,'mp4-encoding-evidence.json'),JSON.stringify({...result,encoder:'Installed official Google Chrome native MediaRecorder H.264',container_finalizer:'macOS built-in avconvert PresetPassthrough (no reencoding)',input_file:path.relative(root,input),input_sha256:sha(input),output_file:'submission/MedLens-Demo.mp4',output_sha256:sha(out),output_bytes:fs.statSync(out).size},null,2));
  console.log('Saved '+out+' ('+fs.statSync(out).size+' bytes).');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
