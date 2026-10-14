'use strict';
const state = {sources: [], observations: [], report: null, synthetic: false, terminologyMode: 'live', filter: 'all', busy: false};
const $ = id => document.getElementById(id);
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
const sourceById = id => state.sources.find(source => source.source_id === id);
const categories = {MATCH: 'match', UNCERTAIN: 'uncertain'};
const findingNames = {MATCH:'Sources agree', STRENGTH_MISMATCH:'Strength differs', FREQUENCY_MISMATCH:'Frequency differs', MEDICATION_ONLY_IN_SOURCE:'Only in one source', MISSING_FROM_SOURCE:'Not found in a source', POSSIBLE_DUPLICATE:'Possible duplicate', UNCERTAIN:'Needs confirmation'};
const category = finding => finding.verification === 'uncertain' ? 'uncertain' : categories[finding.type] || 'discrepancy';
function status(message, error = false) { $('status').hidden = !message; $('status').textContent = message; $('status').classList.toggle('error', error); }
function busy(value) { state.busy = value; document.querySelectorAll('button').forEach(button => button.disabled = value); $('workspace').setAttribute('aria-busy', String(value)); }
async function request(url, options = {}) {
  const response = await fetch(url, options);
  let data;
  try { data = await response.json(); } catch { throw new Error('The service returned an unreadable response. Please try again.'); }
  if (!response.ok) {
    const detail = data.detail;
    const message = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg || 'Invalid field').join('; ') : data.message || 'Unable to complete this request.';
    throw new Error(message);
  }
  return data;
}
function screen(name, scroll = false) {
  if (name === 'review' && !state.observations.length) { status('Add a source with readable medication details first.'); name = 'sources'; }
  if (name === 'results' && !state.report) { status('Review and confirm the extracted details, then select “Compare sources.”'); name = state.observations.length ? 'review' : 'sources'; }
  document.querySelectorAll('.screen').forEach(element => element.hidden = element.id !== `screen-${name}`);
  document.querySelectorAll('.step').forEach(element => { const active = element.dataset.screen === name; element.classList.toggle('active', active); if (active) element.setAttribute('aria-current', 'step'); else element.removeAttribute('aria-current'); });
  if (scroll) $('workspace').scrollIntoView({behavior: 'smooth', block:'start'});
}
function invalidateReport() { state.report = null; }
function clearSources() { state.sources.forEach(source => { if (source._preview) URL.revokeObjectURL(source._preview); }); }
function evidenceMarkup(evidence, sourceIds = []) {
  const ids = [...new Set([...sourceIds, ...(evidence || []).map(item => item.source_id)])];
  if (!ids.length) return '<p class="evidence-meta">No source evidence was provided. This finding requires review.</p>';
  return ids.map(id => {
    const source = sourceById(id);
    const fragments = (evidence || []).filter(item => item.source_id === id);
    const text = source?.text || [...new Set(fragments.map(item => item.original_text).filter(Boolean))].join('\n');
    return `<div class="evidence-source"><h5>${escapeHtml(source?.label || id)}</h5>${source?._preview && source._fileType?.startsWith('image/') ? `<img src="${escapeHtml(source._preview)}" alt="Original uploaded ${escapeHtml(source.label || 'medication evidence')}">` : ''}${text ? `<blockquote>${escapeHtml(text)}</blockquote>` : '<p class="evidence-meta">No readable text was extracted. Inspect the original upload.</p>'}${source?._preview && !source._fileType?.startsWith('image/') ? `<a class="text-button" href="${escapeHtml(source._preview)}" target="_blank" rel="noopener">Open original document ↗</a>` : ''}<p class="evidence-meta">${source?.source_date ? `Source date: ${escapeHtml(source.source_date)} · ` : 'Source date unknown · '}${escapeHtml(source?.source_type || 'source')} · ${escapeHtml(id)}</p>${fragments.length ? `<p class="evidence-meta">Supported fields: ${escapeHtml([...new Set(fragments.map(item => item.field?.replace(/_raw$/, '').replace(/_/g,' ')))].filter(Boolean).join(', '))}</p>` : ''}</div>`;
  }).join('');
}
function renderSources() {
  $('demo-badge').hidden = !state.synthetic;
  $('source-count').textContent = `${state.sources.length} source${state.sources.length !== 1 ? 's' : ''} · ${state.observations.length} medication observations`;
  $('source-list').innerHTML = state.sources.length ? state.sources.map(source => {
    const count = state.observations.filter(item => item.source_id === source.source_id).length;
    return `<article class="source-card"><div class="source-card-top"><h5>${escapeHtml(source.label || 'Untitled source')}</h5><span class="source-tag">${escapeHtml(source.source_type.toUpperCase())}</span></div><p>${count} medication${count !== 1 ? 's' : ''} extracted · ${source.source_date ? escapeHtml(source.source_date) : 'date unknown'}</p><details><summary>View original evidence</summary><div class="evidence-content">${evidenceMarkup([], [source.source_id])}</div></details><button class="remove-source" data-remove="${escapeHtml(source.source_id)}">Remove source</button></article>`;
  }).join('') : '<div class="empty-state">Your sources will appear here.<br>Start with a medication list or label.</div>';
}
function renderReview() {
  $('review-list').innerHTML = state.observations.map((observation, index) => {
    const source = sourceById(observation.source_id);
    const uncertain = observation.confidence < .85 || !observation.drug_name_raw || !observation.strength_raw || !observation.frequency_raw;
    return `<article class="review-card" data-observation="${index}"><div class="review-heading"><div><h4>${escapeHtml(source?.label || observation.source_id)}</h4><p>Observation ${index + 1} · Check the original source below</p></div><span class="confidence-pill ${uncertain ? 'uncertain' : ''}">${uncertain ? 'Needs a closer look' : 'Review before comparing'}</span></div>${uncertain ? '<div class="review-warning">One or more fields are uncertain or missing. Leave unreadable fields blank; MedLens will flag them for review.</div>' : ''}<div class="review-fields"><label>Medication name<input data-field="drug_name_raw" value="${escapeHtml(observation.drug_name_raw)}" maxlength="200" autocomplete="off"></label><label>Strength<input data-field="strength_raw" value="${escapeHtml(observation.strength_raw)}" placeholder="Not visible" maxlength="100" autocomplete="off"></label><label>Frequency / instruction<input data-field="frequency_raw" value="${escapeHtml(observation.frequency_raw)}" placeholder="Not visible" maxlength="300" autocomplete="off"></label></div><details><summary>Inspect original evidence</summary><div class="evidence-content">${evidenceMarkup(observation.evidence, [observation.source_id])}</div></details><label class="review-confirm"><input type="checkbox" data-confirm ${observation.confirmed ? 'checked' : ''}><span>I checked these fields against the source. Blank fields remain unknown.</span></label></article>`;
  }).join('') || '<div class="empty-state">No medication details to review yet.</div>';
}
function renderReport() {
  const findings = state.report?.discrepancies || [];
  const counts = {match:0, discrepancy:0, uncertain:0};
  findings.forEach(finding => counts[category(finding)]++);
  $('summary-strip').innerHTML = [['discrepancy','Differences to discuss','Sources tell different stories'],['uncertain','Uncertain findings','More evidence may be needed'],['match','Matching findings','Consistent across sources']].map(([key,label,caption]) => `<div class="summary-item ${key}"><span class="summary-number">${counts[key]}</span><div><strong>${label}</strong><small>${caption}</small></div></div>`).join('');
  const shown = findings.filter(finding => state.filter === 'all' || category(finding) === state.filter);
  $('results-list').innerHTML = shown.map(finding => {
    const kind = category(finding);
    return `<article class="finding ${kind}"><div class="finding-header"><span class="finding-symbol" aria-hidden="true">${kind === 'match' ? '✓' : kind === 'uncertain' ? '?' : '↔'}</span><div class="finding-title"><h4>${escapeHtml(finding.medication || 'Unresolved medication')}</h4><p>${escapeHtml(finding.explanation || 'These source values need review.')}</p></div><span class="finding-badge">${escapeHtml(findingNames[finding.type] || 'Needs review')}${finding.verification === 'uncertain' && finding.type !== 'UNCERTAIN' ? ' · uncertain' : ''}</span></div><div class="source-values">${(finding.source_values || []).map(value => `<div class="value-box"><small>${escapeHtml(sourceById(value.source_id)?.label || value.source_id)}</small><strong>${escapeHtml(value.drug_name || finding.medication)} · ${escapeHtml(value.strength || 'strength unknown')}</strong><p>${escapeHtml(value.frequency || 'frequency unknown')}${value.route ? ` · ${escapeHtml(value.route)}` : ''}${value.dose_form ? ` · ${escapeHtml(value.dose_form)}` : ''}</p></div>`).join('')}</div><details><summary>See the evidence <span aria-hidden="true">↗</span></summary><div class="evidence-content">${evidenceMarkup(finding.evidence, (finding.source_values || []).map(value => value.source_id))}${normalizationMarkup(finding)}</div></details></article>`;
  }).join('') || '<div class="empty-state">No findings in this view.</div>';
  $('report-intro').textContent = `Compared ${state.observations.length} observations across ${state.sources.length} sources. A match describes source agreement; it does not establish clinical correctness.`;
}
function normalizationMarkup(finding) {
  const ids = new Set((finding.source_values || []).map(value => value.observation_id));
  const normalized = (state.report.normalized || []).filter(item => ids.has(item.observation_id));
  return normalized.map(item => `<p class="evidence-meta">Identity: ${escapeHtml(item.canonical_name || 'unresolved')} · ${item.rxcui ? `RxCUI ${escapeHtml(item.rxcui)} · ` : ''}${escapeHtml(item.normalization_method || 'unknown method')} · ${escapeHtml(item.ambiguity_status || 'unknown status')}</p>`).join('');
}
async function loadDemo() {
  if (state.busy) return;
  busy(true); status('Loading fictional medication evidence…');
  try { const data = await request('/api/demo'); clearSources(); Object.assign(state, {sources:data.sources || [], observations:data.observations || [], report:null, synthetic:true, terminologyMode:data.terminology_mode || 'demo'}); renderSources(); renderReview(); screen('sources'); status('Synthetic demo loaded. Review the original evidence, confirm the extracted fields, then compare the sources.'); }
  catch (error) { status(`Could not load the demo: ${error.message}`,true); }
  finally { busy(false); }
}
function beginNew() {
  clearSources(); Object.assign(state,{sources:[], observations:[],report:null,synthetic:false,terminologyMode:'live'}); $('source-form').reset(); $('file-name').textContent = ''; renderSources(); renderReview(); status('Add two or more sources to compare their medication details. Use fictional evidence in this research prototype.'); screen('sources',true);
}
async function extract(event) {
  event.preventDefault();
  if (state.busy) return;
  const file = $('source-file').files[0] || $('camera-file').files[0];
  const text = $('source-text').value.trim();
  if (!file && !text) { status('Choose a photo or document, or paste the medication text.',true); return; }
  if (file?.size > 8 * 1024 * 1024) { status('This file is larger than 8 MB. Choose a smaller file.',true); return; }
  const form = new FormData();
  form.append('source_id', `source-${crypto.randomUUID()}`); form.append('source_type',$('source-type').value); form.append('label',$('source-name').value.trim() || file?.name || 'Medication source'); form.append('text',text);
  if (file) form.append('file',file);
  busy(true); status('Reading the source and preserving its evidence…');
  try {
    const data = await request('/api/extract',{method:'POST',body:form});
    if (!data.source) throw new Error('The extraction did not return a source.');
    data.source.source_date = $('source-date').value || data.source.source_date || null;
    if (file) { data.source._preview = URL.createObjectURL(file); data.source._fileType = file.type; }
    state.sources.push(data.source); state.observations.push(...(data.observations || [])); invalidateReport();
    $('source-form').reset(); $('camera-file').value = ''; $('file-name').textContent = ''; renderSources(); renderReview();
    const issues = [...(data.quality?.issues || []), ...(data.notes || [])];
    const count = data.observations?.length || 0;
    status(`${count} medication observation${count !== 1 ? 's' : ''} extracted.${issues.length ? ` ${issues.join(' ')}` : ' Check each field against the original source.'}`, !count);
    if (count) screen('review',true);
  } catch (error) { status(`Unable to extract this source: ${error.message}`,true); }
  finally { busy(false); }
}
async function compare() {
  if (state.busy) return;
  if (state.sources.length < 2) { status('Add at least two separate sources before comparing.',true); screen('sources',true); return; }
  const unchecked = state.observations.filter(item => !item.confirmed);
  if (unchecked.length) { status(`Check and confirm all ${unchecked.length} remaining observation${unchecked.length !== 1 ? 's' : ''} before comparing. Leave unsupported fields blank.`,true); screen('review'); document.querySelector('.review-confirm input:not(:checked)')?.focus(); return; }
  busy(true); status('Normalizing identities and comparing source values…');
  try {
    const sources = state.sources.map(({_preview,_fileType,...source}) => source);
    state.report = await request('/api/reconcile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sources,observations:state.observations,terminology_mode:state.terminologyMode})});
    state.filter = 'all'; document.querySelectorAll('.filter').forEach(button => button.classList.toggle('active', button.dataset.filter === 'all')); renderReport(); status('Comparison complete. Unresolved differences need a conversation with a pharmacist or clinician.'); screen('results',true);
  } catch (error) { status(`Unable to compare the sources: ${error.message}`,true); }
  finally { busy(false); }
}
document.querySelectorAll('.step').forEach(button => button.addEventListener('click', () => screen(button.dataset.screen)));
$('load-demo').addEventListener('click',async () => { await loadDemo(); $('workspace').scrollIntoView({behavior:'smooth'}); });
$('start-new').addEventListener('click',beginNew);
$('source-form').addEventListener('submit',extract);
$('to-review').addEventListener('click',() => screen('review',true));
$('run-comparison').addEventListener('click',compare);
$('print-report').addEventListener('click',()=>window.print());
$('source-file').addEventListener('change',()=>{ $('camera-file').value=''; $('file-name').textContent=$('source-file').files[0]?.name || ''; });
$('camera').addEventListener('click',()=>$('camera-file').click());
$('camera-file').addEventListener('change',()=>{ $('source-file').value=''; $('source-type').value='bottle'; $('file-name').textContent=$('camera-file').files[0]?.name || ''; });
$('source-list').addEventListener('click',event=>{
  const button = event.target.closest('[data-remove]'); if (!button) return;
  const id=button.dataset.remove; const source=sourceById(id); if(source?._preview) URL.revokeObjectURL(source._preview);
  state.sources=state.sources.filter(item=>item.source_id!==id); state.observations=state.observations.filter(item=>item.source_id!==id); invalidateReport(); renderSources(); renderReview(); status('Source removed.');
});
$('review-list').addEventListener('input',event=>{
  const field=event.target.dataset.field; if (!field) return;
  const observation=state.observations[Number(event.target.closest('[data-observation]').dataset.observation)];
  const newValue=event.target.value.trim() || null;
  const source=sourceById(observation.source_id);
  if (source) {
    source.metadata ||= {}; source.metadata.user_corrections ||= {};
    const key=`${observation.observation_id}:${field}`;
    const existing=source.metadata.user_corrections[key];
    source.metadata.user_corrections[key]={observation_id:observation.observation_id,field,original_value:existing ? existing.original_value : observation[field],entered_value:newValue};
  }
  observation[field]=newValue; observation.confirmed=false;
  event.target.closest('.review-card').querySelector('[data-confirm]').checked=false; invalidateReport();
});
$('review-list').addEventListener('change',event=>{
  if (!event.target.hasAttribute('data-confirm')) return;
  state.observations[Number(event.target.closest('[data-observation]').dataset.observation)].confirmed=event.target.checked; invalidateReport();
});
document.querySelectorAll('.filter').forEach(button=>button.addEventListener('click',()=>{state.filter=button.dataset.filter; document.querySelectorAll('.filter').forEach(item=>item.classList.toggle('active',item===button)); renderReport();}));
renderSources(); loadDemo();
