'use strict';
const state = {sources: [], observations: [], report: null, synthetic: false, health:null, fixtures:[], terminologyMode: 'demo', filter: 'all', busy: false, selectedEvidence: null, reviewRegions: {}, archivedSources: [], metrics: {started:null,editedFields:new Set(),manualDrafts:0,reviewSaves:0,regionReads:0}};
const $ = id => document.getElementById(id);
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
const fixtureLabel = fixture => (fixture.label || fixture.fixture_id).replace(/-/g,' ').replace(/\b\w/g,letter=>letter.toUpperCase());
const sourceById = id => state.sources.find(source => source.source_id === id);
const categories = {MATCH: 'match', UNCERTAIN: 'uncertain'};
const findingNames = {MATCH:'Sources agree', STRENGTH_MISMATCH:'Strength differs', DOSE_MISMATCH:'Dose differs', DURATION_MISMATCH:'Duration differs', FREQUENCY_MISMATCH:'Frequency differs', MEDICATION_ONLY_IN_SOURCE:'Only in one source', MISSING_FROM_SOURCE:'Not found in a source', POSSIBLE_DUPLICATE:'Possible duplicate', UNCERTAIN:'Needs confirmation'};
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
function startSessionMetrics(){if(!state.metrics.started)state.metrics.started=Date.now();}
function workflowMetrics(){return {measurement_basis:'Local UI counters; elapsed time includes pauses; no external telemetry',elapsed_seconds:state.metrics.started ? Math.round((Date.now()-state.metrics.started)/1000) : 0,edited_fields:state.metrics.editedFields.size,manual_drafts:state.metrics.manualDrafts,human_review_saves:state.metrics.reviewSaves,region_reads:state.metrics.regionReads};}
function sourceProvenance(source) {
  const meta = source?.metadata || {};
  if (meta.extraction_kind === 'fixture_replay') return '<div class="source-provenance"><span class="mock-badge">MOCK FIXTURE REPLAY</span><small>Bundled annotation · not OCR</small></div>';
  if (meta.provider === 'mock' || meta.extractor_provider === 'mock') return `<div class="source-provenance"><span class="mock-badge">OFFLINE MOCK</span><small>${meta.extraction_kind === 'fixture_lookup' ? 'Unknown image · no extraction' : meta.extraction_kind === 'quality_gate' ? 'Image quality insufficient · no extraction' : 'No paid model inference'}</small></div>`;
  if (meta.provider === 'local_ocr') return '<div class="source-provenance"><span class="mock-badge">LOCAL OCR</span><small>Recognized text · review highlighted evidence · incomplete coverage</small></div>';
  return '';
}
async function loadCapabilities() {
  try {
    state.health = await request('/api/health');
    const providers = state.health.available_providers || ['mock'];
    $('extraction-provider').innerHTML = providers.filter(p => ['mock','local_ocr'].includes(p)).map(p => `<option value="${p}">${p === 'local_ocr' ? 'Local OCR · English printed text' : 'Offline mock · fixture replay'}</option>`).join('');
    $('extraction-provider').value = providers.includes(state.health.extractor_provider) ? state.health.extractor_provider : 'mock';
    $('provider-name').textContent = providers.includes('local_ocr') ? 'Local OCR available' : 'Offline mock provider';
    $('provider-capability').textContent = providers.includes('local_ocr') ? 'Read new English printed images locally. Every field requires review.' : 'Known fixture replay; unknown images abstain. Install Tesseract for local OCR.';
    $('provider-badge').textContent = 'NO PAID API REQUIRED';
    $('provider-help').textContent = 'Mock replays known fixtures. Local OCR reads pixels on this server; no model service is contacted. OCR can miss or misread text.';
  } catch { $('provider-name').textContent = 'Provider status unavailable'; $('provider-capability').textContent = 'Fixture replay availability could not be verified.'; $('provider-badge').textContent='NOT VERIFIED'; }
  try {
    const data = await request('/api/fixtures'); state.fixtures = data.fixtures || [];
    const featured = [state.fixtures.find(item => item.source_type === 'discharge'), state.fixtures.find(item => item.source_type === 'bottle' && !item.fixture_id.includes('package')), state.fixtures.find(item => item.fixture_id.includes('package'))].filter(Boolean);
    const featuredIds = new Set(featured.map(item => item.fixture_id));
    const remaining = state.fixtures.filter(item => !featuredIds.has(item.fixture_id));
    const card = fixture => {
      const label = fixtureLabel(fixture);
      return `<article class="fixture-card"><a class="fixture-preview" href="${escapeHtml(fixture.file_url)}" download="${escapeHtml(fixture.filename)}" aria-label="Download ${escapeHtml(label)}"><img src="${escapeHtml(fixture.file_url)}" alt="${escapeHtml(label)} — synthetic fixture" loading="lazy"></a><div class="fixture-body"><h5>${escapeHtml(label)}</h5><p>${escapeHtml(fixture.description || 'Fictional evidence with a bundled annotation.')}${fixture.mock_readable === false ? ' Expected outcome: abstention.' : ''}</p><div class="fixture-actions"><button class="button secondary" type="button" data-fixture="${escapeHtml(fixture.fixture_id)}">Add fixture →</button><a href="${escapeHtml(fixture.file_url)}" download="${escapeHtml(fixture.filename)}">Download image ↓</a></div></div></article>`;
    };
    $('fixture-list').innerHTML = featured.map(card).join('') + (remaining.length ? `<details class="fixture-more"><summary>Explore all ${state.fixtures.length} synthetic fixtures <span aria-hidden="true">＋</span></summary><div class="fixture-list">${remaining.map(card).join('')}</div></details>` : '') || '<p class="evidence-meta">No offline fixtures are available on this server. You can still enter fictional source text.</p>';
  } catch { $('fixture-list').innerHTML = '<p class="evidence-meta">Synthetic fixture files are unavailable. You can still enter fictional source text below.</p>'; }
}
async function useFixture(id) {
  if (state.busy) return;
  const fixture = state.fixtures.find(item => item.fixture_id === id); if (!fixture) return;
  busy(true); status('Loading the synthetic fixture file…');
  try {
    const response = await fetch(fixture.file_url); if (!response.ok) throw new Error('The fixture image could not be downloaded.');
    const blob = await response.blob(); const file = new File([blob],fixture.filename,{type:blob.type || 'image/png'});
    busy(false); await extract({preventDefault(){}}, file, fixture);
  } catch (error) { status(`Unable to use this fixture: ${error.message}`,true); }
  finally { busy(false); }
}
function clearSources() { if(typeof closeWorkbench==='function')closeWorkbench(); [...state.sources,...state.archivedSources].forEach(source => { if (source._preview) URL.revokeObjectURL(source._preview); if(source._originalPreview && source._originalPreview!==source._preview) URL.revokeObjectURL(source._originalPreview); }); state.archivedSources=[]; state.reviewRegions={}; state.selectedEvidence=null; $('reviewer-label').value=''; $('review-reason').value=''; state.metrics={started:null,editedFields:new Set(),manualDrafts:0,reviewSaves:0,regionReads:0}; }
const publicSource = source => Object.fromEntries(Object.entries(source).filter(([key])=>!key.startsWith('_')));
function evidenceImage(source, fragments = []) {
  if (!source?._preview || !source._fileType?.startsWith('image/')) return '';
  const meta = source.metadata || {};
  const boxes = fragments.filter(e => Array.isArray(e.bounding_box) && e.bounding_box.length === 4).map(e => {
    let [x,y,w,h] = e.bounding_box.map(Number);
    if (![x,y,w,h].every(Number.isFinite)) return '';
    if (e.kind !== 'manual' && meta.bbox_format !== 'normalized_xywh') {
      if (!meta.image_width || !meta.image_height) return '';
      x /= meta.image_width; w /= meta.image_width; y /= meta.image_height; h /= meta.image_height;
    }
    if (x < 0 || y < 0 || w <= 0 || h <= 0 || x+w > 1.001 || y+h > 1.001) return '';
    return `<span class="evidence-box" style="left:${x*100}%;top:${y*100}%;width:${w*100}%;height:${h*100}%" title="${escapeHtml(e.field.replace(/_raw$/,''))}"></span>`;
  }).join('');
  return `<div class="evidence-image"><img src="${escapeHtml(source._preview)}" alt="Original source with highlighted evidence regions">${boxes}</div>`;
}
function evidenceMarkup(evidence, sourceIds = []) {
  const ids = [...new Set([...sourceIds, ...(evidence || []).map(item => item.source_id)])];
  if (!ids.length) return '<p class="evidence-meta">No source evidence was provided. This finding requires review.</p>';
  return ids.map(id => {
    const source = sourceById(id);
    const fragments = (evidence || []).filter(item => item.source_id === id);
    const text = source?.text || source?.metadata?.ocr_text || [...new Set(fragments.map(item => item.original_text).filter(Boolean))].join('\n');
    return `<div class="evidence-source"><h5>${escapeHtml(source?.label || id)}</h5>${sourceProvenance(source)}${evidenceImage(source, fragments)}${text ? `<blockquote>${escapeHtml(text)}</blockquote>` : '<p class="evidence-meta">No readable text was extracted. Inspect the original upload.</p>'}${source?._preview && !source._fileType?.startsWith('image/') ? `<a class="text-button" href="${escapeHtml(source._preview)}" target="_blank" rel="noopener">Open original document ↗</a>` : ''}<p class="evidence-meta">${source?.source_date ? `Source date: ${escapeHtml(source.source_date)} · ` : 'Source date unknown · '}${escapeHtml(source?.source_type || 'source')} · ${escapeHtml(id)}</p>${fragments.length ? `<p class="evidence-meta">Evidence fields: ${escapeHtml([...new Set(fragments.map(item => item.field?.replace(/_raw$/, '').replace(/_/g,' ')))].filter(Boolean).join(', '))}</p>` : ''}</div>`;
  }).join('');
}
function renderSources() {
  $('demo-badge').hidden = !state.synthetic;
  $('source-count').textContent = `${state.sources.length} source${state.sources.length !== 1 ? 's' : ''} · ${state.observations.length} medication observations${state.archivedSources.length ? ` · ${state.archivedSources.length} previous version(s) retained for export; Clear all removes history` : ''}`;
  $('source-list').innerHTML = state.sources.length ? state.sources.map(source => {
    const count = state.observations.filter(item => item.source_id === source.source_id).length;
    return `<article class="source-card"><div class="source-card-top"><h5>${escapeHtml(source.label || 'Untitled source')}</h5><span class="source-tag">${escapeHtml(source.source_type.toUpperCase())}</span></div>${sourceProvenance(source)}<p>${count} medication${count !== 1 ? 's' : ''} extracted · ${source.source_date ? escapeHtml(source.source_date) : 'date unknown'}</p><details><summary>View original evidence</summary><div class="evidence-content">${evidenceMarkup([], [source.source_id])}</div></details>${layoutCandidatesMarkup(source)}<div class="source-actions"><button type="button" class="button secondary" data-manual-add="${escapeHtml(source.source_id)}">Add medication manually</button>${source._originalFile && source.metadata?.image_width ? `<button type="button" class="button secondary" data-workbench="${escapeHtml(source.source_id)}">Crop / rotate / reread</button>` : ''}<button class="remove-source" data-remove="${escapeHtml(source.source_id)}">Remove from comparison</button></div></article>`;
  }).join('') : '<div class="empty-state">Your sources will appear here.<br>Start with a medication list or label.</div>';
}
function renderReview() {
  const fields = [['drug_name_raw','Medication name'],['strength_raw','Product strength'],['dose_raw','Amount per administration'],['frequency_raw','Frequency'],['dose_form_raw','Form'],['route_raw','Route'],['duration_raw','Duration'],['regimen_raw','Conditional / complex regimen'],['instruction_raw','Original directions']];
  $('review-list').innerHTML = state.observations.map((observation, index) => {
    const source = sourceById(observation.source_id);
    const uncertain = observation.confidence < .85 || !observation.drug_name_raw || !observation.strength_raw || !observation.frequency_raw;
    const selected = state.selectedEvidence?.id === observation.observation_id ? state.selectedEvidence.field : null;
    const selectedRegion=state.reviewRegions[observation.observation_id]?.[selected];
    const fragments = selectedRegion ? [{field:selected,bounding_box:selectedRegion,kind:'manual',source_id:observation.source_id,original_text:observation[selected] || ''}] : selected ? observation.evidence.filter(e => e.field === selected) : observation.evidence;
    return `<article class="review-card" data-observation="${index}"><div class="review-heading"><div><h4>${escapeHtml(source?.label || observation.source_id)}</h4><p>Observation ${index + 1} · Check the original source below</p></div><span class="confidence-pill ${uncertain ? 'uncertain' : ''}">${uncertain ? 'Needs a closer look' : 'Review before comparing'}</span></div>${sourceProvenance(source)}${observation.review_status==='human_transcribed' ? '<p class="human-badge">HUMAN TRANSCRIPTION · identity self-reported · not OCR validation</p>' : ''}${uncertain ? '<div class="review-warning">One or more fields are uncertain or missing. Leave unreadable fields blank; MedLens will flag them for review.</div>' : ''}<div class="review-body"><div class="review-fields">${fields.map(([key,label]) => `<label>${label}<input aria-label="${label}" data-field="${key}" value="${escapeHtml(observation[key])}" placeholder="Not visible / not provided" maxlength="300" autocomplete="off"><button type="button" class="evidence-chip" data-evidence-field="${key}" aria-pressed="${selected === key}">Inspect ${label.toLowerCase()} evidence</button>${source?._preview && source?._fileType?.startsWith('image/') ? `<button type="button" class="evidence-chip" data-locate-field="${key}">Locate ${label.toLowerCase()} in image</button>` : ''}</label>`).join('')}</div><details class="review-evidence" ${(selected || source?._fileType?.startsWith('image/')) ? 'open' : ''}><summary>Inspect original evidence${selected ? ' · '+escapeHtml(selected.replace(/_raw$/,'').replace(/_/g,' ')) : ''}</summary><div class="evidence-content">${evidenceMarkup(fragments, [observation.source_id])}</div></details></div><button type="button" class="button secondary" data-save-human>Save human transcription</button><details><summary>Review history</summary>${reviewHistory(source,observation)}</details><label class="review-confirm"><input type="checkbox" data-confirm ${observation.confirmed ? 'checked' : ''}><span>I checked these fields against the source. Blank fields remain unknown.</span></label></article>`;
  }).join('') || '<div class="empty-state">No medication details to review yet.</div>';
}
function reviewHistory(source, observation) {
  const history=(source?.metadata?.review_history || []).filter(e=>e.observation_id===observation.observation_id);
  return history.length ? history.map(event=>`<div class="review-event"><strong>${escapeHtml(event.reviewer_label)} · ${escapeHtml(event.recorded_at)}</strong><p>${escapeHtml(event.reason)}</p><pre>${escapeHtml(JSON.stringify({original:event.original_fields,previous:event.previous_fields,reviewed:event.reviewed_fields},null,2))}</pre></div>`).join('') : '<p>No saved human transcription. Machine evidence remains separate.</p>';
}
function layoutCandidatesMarkup(source) {
  const candidates=source.metadata?.layout_candidates || [];
  if(!candidates.length) return '';
  return `<details><summary>${candidates.length} possible layout association(s) · choose only after inspecting</summary><p>These are alternatives, not confirmed medication records.</p>${candidates.map(c=>`<button type="button" class="button secondary" data-source-id="${escapeHtml(source.source_id)}" data-layout-candidate="${escapeHtml(c.candidate_id)}">Review ${escapeHtml(c.drug_name_raw || 'name')} · ${escapeHtml(c.strength_raw || 'strength unknown')}</button>`).join('')}</details>`;
}
function addManualObservation(sourceId, values={}, regions={}) {
  if(state.observations.length>=150) {status('Use at most 150 medication observations.',true);return;}
  startSessionMetrics();state.metrics.manualDrafts++;
  const observation={observation_id:crypto.randomUUID(),source_id:sourceId,drug_name_raw:'',strength_raw:null,dose_raw:null,frequency_raw:null,dose_form_raw:null,route_raw:null,duration_raw:null,regimen_raw:null,instruction_raw:null,evidence:[],confidence:0,confirmed:false,review_status:'machine',...values};
  state.observations.push(observation); state.reviewRegions[observation.observation_id]=regions;invalidateReport();renderReview();screen('review',true);status('Transcription draft added. Enter only visible details, locate fields in the image, and save the human transcription.');
}
function addLayoutCandidate(sourceId,candidateId) {
  const candidate=(sourceById(sourceId)?.metadata?.layout_candidates || []).find(c=>c.candidate_id===candidateId); if(!candidate)return;
  const values={}; for(const field of ['drug_name_raw','strength_raw','dose_form_raw','route_raw','frequency_raw','instruction_raw']) if(candidate[field]) values[field]=candidate[field];
  addManualObservation(sourceId,values,candidate.field_regions || {});
}
async function saveHumanReview(index) {
  if(state.busy)return;
  const row=state.observations[index],source=sourceById(row.source_id);
  const reviewer=$('reviewer-label').value.trim(),reason=$('review-reason').value.trim();
  if(!reviewer || !reason){status('Enter a reviewer name/initials and a reason before saving. Identity is self-reported.',true);$('reviewer-label').focus();return;}
  if(!row.drug_name_raw?.trim()){status('Enter the medication name visible in the source.',true);return;}
  const regions={...(state.reviewRegions[row.observation_id] || {})};
  if(source._fileType?.startsWith('image/')) {
    for(const field of ['drug_name_raw','strength_raw','dose_raw','frequency_raw','dose_form_raw','route_raw','duration_raw','regimen_raw','instruction_raw']) {
      if(!row[field] || regions[field])continue;
      const evidence=row.evidence.find(e=>e.field===field && e.bounding_box);
      if(evidence) {
        let [x,y,w,h]=evidence.bounding_box;
        if(evidence.kind!=='manual' && source.metadata.bbox_format!=='normalized_xywh'){x/=source.metadata.image_width;w/=source.metadata.image_width;y/=source.metadata.image_height;h/=source.metadata.image_height;}
        regions[field]=[x,y,w,h];
      } else {status('Locate '+field.replace(/_raw$/,'').replace(/_/g,' ')+' in the image before saving.',true);openWorkbench(source.source_id,'locate',index,field);return;}
    }
  }
  busy(true);
  try {
    const result=await request('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source:publicSource(source),observation:row,reviewer_label:reviewer,reason,field_regions:regions})});
    const updated={...result.source};for(const [key,value] of Object.entries(source))if(key.startsWith('_'))updated[key]=value;
    state.sources[state.sources.indexOf(source)]=updated;state.observations[index]=result.observation;state.metrics.reviewSaves++;
    state.reviewRegions[row.observation_id]=regions;invalidateReport();renderSources();renderReview();status(result.notice);
  } catch(error){status(error.message,true);} finally{busy(false);}
}
function renderReport() {
  const findings = state.report?.discrepancies || [];
  const counts = {match:0, discrepancy:0, uncertain:0};
  findings.forEach(finding => counts[category(finding)]++);
  $('report-provenance').hidden = !state.sources.some(source => source.metadata?.extraction_kind === 'fixture_replay');
  $('summary-strip').innerHTML = [['discrepancy','Differences to discuss','Sources tell different stories'],['uncertain','Uncertain findings','More evidence may be needed'],['match','Matching findings','Consistent across sources']].map(([key,label,caption]) => `<div class="summary-item ${key}"><span class="summary-number">${counts[key]}</span><div><strong>${label}</strong><small>${caption}</small></div></div>`).join('');
  const shown = findings.filter(finding => state.filter === 'all' || category(finding) === state.filter);
  $('results-list').innerHTML = shown.map(finding => {
    const kind = category(finding);
    return `<article class="finding ${kind}"><div class="finding-header"><span class="finding-symbol" aria-hidden="true">${kind === 'match' ? '✓' : kind === 'uncertain' ? '?' : '↔'}</span><div class="finding-title"><h4>${escapeHtml(finding.medication || 'Unresolved medication')}</h4><p>${escapeHtml(finding.explanation || 'These source values need review.')}</p></div><span class="finding-badge">${escapeHtml(findingNames[finding.type] || 'Needs review')}${finding.evidence_basis === 'self_reported_human_transcription' ? ' · human transcribed' : finding.verification === 'uncertain' && finding.type !== 'UNCERTAIN' ? ' · uncertain' : ''}</span></div><div class="source-values">${(finding.source_values || []).map(value => `<div class="value-box"><small>${escapeHtml(sourceById(value.source_id)?.label || value.source_id)}</small><strong>${escapeHtml(value.drug_name || finding.medication)} · ${escapeHtml(value.strength || 'strength unknown')}</strong><p>${escapeHtml(value.frequency || 'frequency unknown')}${value.dose ? ` · Dose: ${escapeHtml(value.dose)}` : ''}${value.duration ? ` · ${escapeHtml(value.duration)}` : ''}${value.regimen ? ` · ${escapeHtml(value.regimen)}` : ''}${value.route ? ` · ${escapeHtml(value.route)}` : ''}${value.dose_form ? ` · ${escapeHtml(value.dose_form)}` : ''}</p></div>`).join('')}</div><details><summary>See the evidence <span aria-hidden="true">↗</span></summary><div class="evidence-content">${evidenceMarkup(finding.evidence, (finding.source_values || []).map(value => value.source_id))}${normalizationMarkup(finding)}</div></details></article>`;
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
  try { const data = await request('/api/demo'); clearSources(); $('terminology-mode').value='demo'; Object.assign(state, {sources:data.sources || [], observations:data.observations || [], report:null, synthetic:true, terminologyMode:data.terminology_mode || 'demo'}); renderSources(); renderReview(); screen('sources'); status('Synthetic demo loaded. Review the original evidence, confirm the extracted fields, then compare the sources.'); }
  catch (error) { status(`Could not load the demo: ${error.message}`,true); }
  finally { busy(false); }
}
function beginNew() {
  clearSources(); startSessionMetrics(); Object.assign(state,{sources:[], observations:[],report:null,synthetic:false,terminologyMode:'demo'}); $('source-form').reset(); $('terminology-mode').value='demo'; $('file-name').textContent = ''; renderSources(); renderReview(); status('Add two or more sources to compare their medication details. Use fictional evidence in this research prototype.'); screen('sources',true);
}
async function extract(event, fixtureFile = null, fixture = null) {
  event.preventDefault();
  if (state.busy) return;
  const file = fixtureFile || $('source-file').files[0] || $('camera-file').files[0];
  const text = fixture ? '' : $('source-text').value.trim();
  if (!file && !text) { status('Choose a photo or document, or paste the medication text.',true); return; }
  if (file && !state.health) { status('Server capabilities could not be verified. Retry before uploading.',true); return; }
  if (file?.size > 8 * 1024 * 1024) { status('This file is larger than 8 MB. Choose a smaller file.',true); return; }
  const previousProvider = $('extraction-provider').value;
  const form = new FormData();
  form.append('source_id', `source-${crypto.randomUUID()}`); form.append('source_type',fixture?.source_type || $('source-type').value); form.append('label',(fixture ? fixtureLabel(fixture) : '') || $('source-name').value.trim() || file?.name || 'Medication source'); form.append('extractor_provider',fixture ? 'mock' : $('extraction-provider').value); form.append('text',text);
  if (file) form.append('file',file);
  startSessionMetrics();busy(true); status('Reading the source and preserving its evidence…');
  try {
    const data = await request('/api/extract',{method:'POST',body:form});
    if (!data.source) throw new Error('The extraction did not return a source.');
    data.source.source_date = (!fixture && $('source-date').value) || data.source.source_date || null;
    startSessionMetrics();
    if (file) { data.source._preview = URL.createObjectURL(file); data.source._originalPreview=data.source._preview; data.source._fileType = file.type || (data.source.metadata?.image_width ? 'image/png' : 'application/octet-stream'); data.source._originalFile=file; }
    if (data.source.metadata?.extraction_kind === 'fixture_replay') { state.synthetic = true; state.terminologyMode = 'demo'; }
    state.sources.push(data.source); state.observations.push(...(data.observations || [])); invalidateReport();
    $('source-form').reset(); $('extraction-provider').value = previousProvider; $('camera-file').value = ''; $('file-name').textContent = ''; renderSources(); renderReview();
    const issues = data.quality?.issues || [];
    const count = data.observations?.length || 0;
    status(`${data.source.metadata?.extraction_kind === 'fixture_replay' ? 'MOCK FIXTURE REPLAY · bundled annotation, not OCR. ' : ''}${count} medication observation${count !== 1 ? 's' : ''} extracted.${issues.length ? ` ${issues.join(' ')}` : ' Check each field against the original source.'}`, !count);
    if (count) screen('review',true);
  } catch (error) { status(`Unable to extract this source: ${error.message}`,true); }
  finally { busy(false); }
}
async function compare() {
  if (state.busy) return;
  if (state.sources.length < 2) { status('Add at least two separate sources before comparing.',true); screen('sources',true); return; }
  const unchecked = state.observations.filter(item => !item.confirmed);
  if (unchecked.length) { status(`Check and confirm all ${unchecked.length} remaining observation${unchecked.length !== 1 ? 's' : ''} before comparing. Leave unsupported fields blank.`,true); screen('review'); document.querySelector('.review-confirm input:not(:checked)')?.focus(); return; }
  state.terminologyMode = $('terminology-mode').value;
  busy(true); status('Normalizing identities and comparing source values…');
  try {
    const sources = state.sources.map(publicSource);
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
$('clear-workspace').addEventListener('click',beginNew);
$('export-report').addEventListener('click',()=>{
  if (!state.report) return;
  const report = {format:'medlens-reviewed-report-v1',exported_at:new Date().toISOString(),sources:state.sources.map(publicSource),archived_sources:state.archivedSources.map(publicSource),observations:state.observations,report:state.report,workflow_metrics:workflowMetrics()};
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
  const a=document.createElement('a'); a.href=url; a.download='medlens-reviewed-report.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$('review-list').addEventListener('click',event=>{
  const rowCard=event.target.closest('[data-observation]');
  const locate=event.target.closest('[data-locate-field]'); if(locate){ openWorkbench(state.observations[Number(rowCard.dataset.observation)].source_id,'locate',Number(rowCard.dataset.observation),locate.dataset.locateField); return; }
  if(event.target.closest('[data-save-human]')) { saveHumanReview(Number(rowCard.dataset.observation)); return; }
  const button=event.target.closest('[data-evidence-field]'); if(!button) return;
  const observation=state.observations[Number(button.closest('[data-observation]').dataset.observation)];
  state.selectedEvidence={id:observation.observation_id,field:button.dataset.evidenceField}; renderReview();document.querySelector(`[data-observation="${rowCard.dataset.observation}"] .review-evidence`)?.scrollIntoView({behavior:'smooth',block:'nearest'});
});
$('print-report').addEventListener('click',()=>window.print());
$('source-file').addEventListener('change',()=>{ $('camera-file').value=''; $('file-name').textContent=$('source-file').files[0]?.name || ''; });
$('camera').addEventListener('click',()=>$('camera-file').click());
$('camera-file').addEventListener('change',()=>{ $('source-file').value=''; $('source-type').value='bottle'; $('file-name').textContent=$('camera-file').files[0]?.name || ''; });
$('source-list').addEventListener('click',event=>{
  const add = event.target.closest('[data-manual-add]'); if(add) { addManualObservation(add.dataset.manualAdd); return; }
  const work = event.target.closest('[data-workbench]'); if(work) { openWorkbench(work.dataset.workbench); return; }
  const candidate=event.target.closest('[data-layout-candidate]'); if(candidate){ addLayoutCandidate(candidate.dataset.sourceId,candidate.dataset.layoutCandidate); return; }
  const button = event.target.closest('[data-remove]'); if (!button) return;
  const id=button.dataset.remove; const source=sourceById(id); if(source?._preview) URL.revokeObjectURL(source._preview); if(source?._originalPreview && source._originalPreview!==source._preview)URL.revokeObjectURL(source._originalPreview);
  state.observations.filter(row=>row.source_id===id).forEach(row=>delete state.reviewRegions[row.observation_id]);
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
  startSessionMetrics();state.metrics.editedFields.add(`${observation.observation_id}:${field}`);
  observation[field]=newValue; observation.confirmed=false;
  event.target.closest('.review-card').querySelector('[data-confirm]').checked=false; invalidateReport();
});
$('review-list').addEventListener('change',event=>{
  if (!event.target.hasAttribute('data-confirm')) return;
  state.observations[Number(event.target.closest('[data-observation]').dataset.observation)].confirmed=event.target.checked; invalidateReport();
});
document.querySelectorAll('.filter').forEach(button=>button.addEventListener('click',()=>{state.filter=button.dataset.filter; document.querySelectorAll('.filter').forEach(item=>item.classList.toggle('active',item===button)); renderReport();}));
$('fixture-list').addEventListener('click',event=>{const button=event.target.closest('[data-fixture]'); if(button) useFixture(button.dataset.fixture);});
renderSources(); loadCapabilities();
