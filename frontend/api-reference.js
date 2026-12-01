'use strict';
function details(title, value) {
  const element=document.createElement('details');
  const summary=document.createElement('summary'); summary.textContent=title;
  const pre=document.createElement('pre'); pre.textContent=JSON.stringify(value,null,2); pre.style.whiteSpace='pre-wrap'; pre.style.overflowWrap='anywhere';
  element.append(summary,pre); return element;
}
(async()=>{
  try {
    const response=await fetch('/openapi.json'); if(!response.ok) throw new Error('Schema unavailable');
    const schema=await response.json();
    for(const [path,operations] of Object.entries(schema.paths || {})) {
      for(const [method,operation] of Object.entries(operations)) document.getElementById('api-paths').append(details(`${method.toUpperCase()} ${path}`,operation));
    }
    for(const [name,definition] of Object.entries(schema.components?.schemas || {})) document.getElementById('api-schemas').append(details(name,definition));
    document.getElementById('api-status').textContent=`${schema.info.title} ${schema.info.version} · API inputs are supplied evidence, not clinical facts.`;
  } catch { document.getElementById('api-status').textContent='Unable to load the local schema. Reload after the API starts.'; }
})();
