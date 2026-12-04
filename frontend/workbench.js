'use strict';
const workbench = {source:null,file:null,mode:'read',index:null,field:null,region:[0,0,1,1],url:null,drag:null};
function regionInputs() {
  return ['x','y','w','h'].map(axis=>Number($(`region-${axis}`).value)/100);
}
function validRegion(region) {
  const [x,y,w,h]=region;
  return region.every(Number.isFinite) && x>=0 && y>=0 && w>0 && h>0 && x+w<=1.000001 && y+h<=1.000001;
}
function setWorkbenchRegion(region) {
  workbench.region=region;
  ['x','y','w','h'].forEach((axis,i)=>$(`region-${axis}`).value=String(Math.round(region[i]*1000)/10));
  const [x,y,w,h]=region;
  Object.assign($('region-overlay').style,{left:`${x*100}%`,top:`${y*100}%`,width:`${w*100}%`,height:`${h*100}%`,right:'auto',bottom:'auto'});
}
function openWorkbench(sourceId=null,mode='read',index=null,field=null) {
  const source=sourceId ? sourceById(sourceId) : null;
  const file=source?._originalFile || $('source-file').files[0] || $('camera-file').files[0];
  if(!file || (!file.type.startsWith('image/') && !source?.metadata?.image_width)){status('Choose an image first. PDF text documents do not use the image workbench.',true);return;}
  if(file.size>8*1024*1024){status('Choose an image smaller than 8 MB.',true);return;}
  workbench.source=source;workbench.file=file;workbench.mode=mode;workbench.index=index;workbench.field=field;
  if(workbench.url)URL.revokeObjectURL(workbench.url);
  workbench.url=mode==='locate' ? null : URL.createObjectURL(file);
  $('region-image').src=mode==='locate' ? source._preview : workbench.url;
  $('workbench-title').textContent=mode==='locate' ? `Locate ${field.replace(/_raw$/,'').replace(/_/g,' ')}` : 'Read a label region';
  $('workbench-help').textContent=mode==='locate' ? 'Select the visible text that supports this field. A selected region is your assertion, not an OCR accuracy guarantee.' : 'Drag a rectangle or enter percentages, then choose orientation and layout. The original upload is preserved; a reread replaces the active source and keeps its previous version in exported history.';
  $('reading-controls').hidden=mode==='locate';
  $('apply-region').textContent=mode==='locate' ? 'Use this evidence region' : 'Read selected region';
  $('workbench-error').textContent='';$('image-rotation').value='0';$('image-segmentation').value='6';
  const existing=mode==='locate' ? state.reviewRegions[state.observations[index].observation_id]?.[field] : null;
  setWorkbenchRegion(existing || [0,0,1,1]);
  $('image-workbench').showModal();
}
function closeWorkbench(){ $('image-workbench').close();if(workbench.url){URL.revokeObjectURL(workbench.url);workbench.url=null;} Object.assign(workbench,{source:null,file:null,index:null,field:null,drag:null}); }
$('prepare-image').addEventListener('click',()=>openWorkbench());
$('close-workbench').addEventListener('click',closeWorkbench);
$('image-workbench').addEventListener('cancel',closeWorkbench);
for(const axis of ['x','y','w','h']) $(`region-${axis}`).addEventListener('input',()=>{
  const region=regionInputs();$('workbench-error').textContent=validRegion(region) ? '' : 'The rectangle must stay inside the image.';
  if(validRegion(region))setWorkbenchRegion(region);
});
function pointerPosition(event) {
  const rect=$('region-stage').getBoundingClientRect();
  return [Math.max(0,Math.min(1,(event.clientX-rect.left)/rect.width)),Math.max(0,Math.min(1,(event.clientY-rect.top)/rect.height))];
}
$('region-stage').addEventListener('pointerdown',event=>{workbench.drag=pointerPosition(event);$('region-stage').setPointerCapture(event.pointerId);});
$('region-stage').addEventListener('pointermove',event=>{
  if(!workbench.drag)return;
  const [x,y]=pointerPosition(event),[sx,sy]=workbench.drag;
  setWorkbenchRegion([Math.min(x,sx),Math.min(y,sy),Math.max(Math.abs(x-sx),.001),Math.max(Math.abs(y-sy),.001)]);
});
$('region-stage').addEventListener('pointerup',()=>{workbench.drag=null;});
$('region-stage').addEventListener('pointercancel',()=>{workbench.drag=null;});
async function transformedPreview(file,options) {
  const image=new Image(),url=URL.createObjectURL(file);image.src=url;
  try {
    await image.decode();
    const [x,y,w,h]=options.region;
    const left=Math.floor(x*image.naturalWidth),top=Math.floor(y*image.naturalHeight);
    const width=Math.floor((x+w)*image.naturalWidth)-left,height=Math.floor((y+h)*image.naturalHeight)-top;
    if(width<20 || height<20 || image.naturalWidth*image.naturalHeight>20000000)throw new Error('Choose a region at least 20 pixels wide and tall within a 20-megapixel image.');
    const canvas=document.createElement('canvas'),swapped=options.rotation===90 || options.rotation===270;
    canvas.width=swapped ? height : width;canvas.height=swapped ? width : height;
    const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.translate(canvas.width/2,canvas.height/2);ctx.rotate(options.rotation*Math.PI/180);
    ctx.drawImage(image,left,top,width,height,-width/2,-height/2,width,height);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));if(!blob)throw new Error('The preview could not be generated.');
    return URL.createObjectURL(blob);
  } finally{URL.revokeObjectURL(url);}
}
$('apply-region').addEventListener('click',async()=>{
  const region=regionInputs();if(!validRegion(region)){$('workbench-error').textContent='Choose a region inside the image.';return;}
  if(workbench.mode==='locate') {
    const row=state.observations[workbench.index];state.reviewRegions[row.observation_id] ||= {};state.reviewRegions[row.observation_id][workbench.field]=region;
    state.selectedEvidence={id:row.observation_id,field:workbench.field};row.confirmed=false;invalidateReport();closeWorkbench();renderReview();status('Evidence region selected. Save the human transcription to record this assertion.');return;
  }
  if(!state.health?.available_providers?.includes('local_ocr')){$('workbench-error').textContent='Install local Tesseract OCR before reading a new image region.';return;}
  if(workbench.source && state.archivedSources.length>=20){$('workbench-error').textContent='Export this comparison and clear the workspace before creating more source versions.';return;}
  const options={region,rotation:Number($('image-rotation').value),segmentation:Number($('image-segmentation').value)};
  if(workbench.source)options.parent_source_id=workbench.source.source_id;
  const old=workbench.source,file=workbench.file;
  startSessionMetrics();busy(true);$('apply-region').disabled=true;$('workbench-error').textContent='Reading the selected pixels locally…';
  let preview=null;
  try {
    preview=await transformedPreview(file,options);
    const form=new FormData();form.append('source_id',`source-${crypto.randomUUID()}`);form.append('source_type',old?.source_type || $('source-type').value);
    form.append('label',`${old?.label || $('source-name').value || file.name} · selected region`.slice(0,250));form.append('file',file);form.append('extractor_provider','local_ocr');form.append('image_options',JSON.stringify(options));
    const result=await request('/api/extract',{method:'POST',body:form});
    const source={...result.source,_preview:preview,_originalPreview:URL.createObjectURL(file),_originalFile:file,_fileType:'image/png'};preview=null;
    if(old){state.archivedSources.push(old);state.sources=state.sources.filter(s=>s!==old);state.observations=state.observations.filter(row=>row.source_id!==old.source_id);}
    startSessionMetrics();state.metrics.regionReads++;
    state.sources.push(source);state.observations.push(...result.observations);invalidateReport();closeWorkbench();renderSources();renderReview();
    $('source-form').reset();$('source-file').value='';$('camera-file').value='';$('file-name').textContent='';
    const count=result.observations.length;status(`${count} observation(s) proposed from the selected region. ${(result.quality.issues || []).join(' ')}`);screen(count ? 'review' : 'sources',true);
  } catch(error){if(preview)URL.revokeObjectURL(preview);$('workbench-error').textContent=error.message;}
  finally{busy(false);$('apply-region').disabled=false;}
});
