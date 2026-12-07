'use strict';
const $ = (id) => document.getElementById(id);
const form = $('scan-form');
const input = $('url-input');
const button = $('analyze-btn');
let latestReport = null;
let controller = null;
function show(id, visible) { $(id).classList.toggle('hidden', !visible); }
function pct(value) { const n = Number(value); return Number.isFinite(n) ? `${(Math.max(0,Math.min(1,n))*100).toFixed(1)}%` : 'Unavailable'; }
function error(message) { $('error-box').textContent = message; show('error-box', true); }
function text(id, value) { $(id).textContent = value; }
function featureRow(item, max) {
  const row = document.createElement('div'); row.className = 'feature-row';
  const name = document.createElement('span'); name.className = 'feature-name'; name.textContent = String(item.feature || '').replaceAll('_', ' ');
  const bar = document.createElement('div'); bar.className = 'feature-bar';
  const fill = document.createElement('span'); const impact = Number(item.signal_score) || 0;
  fill.style.width = `${Math.min(100, Math.abs(impact) / max * 100)}%`;
  if (impact < 0) fill.classList.add('negative'); bar.appendChild(fill);
  const number = document.createElement('span'); number.className = 'feature-score'; number.textContent = `${impact > 0 ? '+' : ''}${impact.toFixed(3)}`;
  row.append(name, bar, number); return row;
}
function render(data) {
  latestReport = data;
  const phishing = String(data.verdict).toLowerCase() === 'phishing';
  const banner = $('verdict-banner'); banner.className = `verdict-panel ${phishing ? 'danger' : 'safe'}`;
  text('verdict-icon', phishing ? '!' : '✓');
  text('verdict-text', (phishing ? 'PHISHING' : 'NORMAL'));
  text('analyzed-url', data.url || input.value.trim());
  text('confidence-val', pct(data.confidence));
  for (const [prefix, value] of [['svm', data.svm_prob],['knn', data.knn_prob]]) {
    text(`${prefix}-prob-val`, pct(value));
    $( `${prefix}-bar` ).style.width = pct(value) === 'Unavailable' ? '0' : pct(value);
  }
  const chart = $('threat-chart'); chart.replaceChildren();
  const features = Array.isArray(data.threat_matrix) ? data.threat_matrix.filter(f=>Number.isFinite(Number(f.signal_score))).slice(0,10) : [];
  if (features.length) {
    const max = Math.max(.001, ...features.map(f=>Math.abs(Number(f.signal_score))));
    features.forEach(f=>chart.appendChild(featureRow(f,max)));
  } else {
    const p = document.createElement('p'); p.className='muted'; p.textContent='Feature-level explanation is unavailable for this scan.';chart.appendChild(p);
  }
  const reputation = data.reputation || {};
  if (reputation.status === 'available') {
    const malicious = Number(reputation.malicious) || 0;
    const suspicious = Number(reputation.suspicious) || 0;
    text('reputation-note', `VirusTotal reputation: ${malicious} engines flagged malicious and ${suspicious} flagged suspicious. This is separate from the ML verdict.`);
    show('reputation-note',true);
  } else show('reputation-note', false);
  show('results', true); $('results').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
}
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (controller) controller.abort();
  const url = input.value.trim(); show('error-box',false); show('results',false);
  if (!url || url.length > 2048) { error('Enter a valid URL (up to 2,048 characters).'); input.focus(); return; }
  controller = new AbortController(); const timeout = setTimeout(()=>controller.abort(),45000);
  button.disabled = true; text('button-label','Analyzing…'); show('loader',true);
  try {
    const response = await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url}),signal:controller.signal});
    const data = await response.json();
    if (!response.ok) {
      const detail = typeof data.detail === 'string' ? data.detail : 'Unable to analyze this URL.';
      throw new Error(detail);
    }
    if (!data || !['Phishing','Safe'].includes(data.verdict)) throw new Error('Unexpected analysis response.');
    render(data);
  } catch (e) { error(e.name === 'AbortError' ? 'Analysis timed out. Please try again.' : e.message || 'Network error. Confirm that the backend is running.'); }
  finally { clearTimeout(timeout); show('loader',false); button.disabled=false; text('button-label','Analyze URL');controller=null; }
});
$('copy-result').addEventListener('click',async()=>{
  if(!latestReport)return;
  const content=`BLACKTRACE URL assessment\nURL: ${latestReport.url}\nVerdict: ${latestReport.verdict}\nModel confidence: ${pct(latestReport.confidence)}\nSVM phishing probability: ${pct(latestReport.svm_prob)}\nKNN phishing probability: ${pct(latestReport.knn_prob)}\nNote: Statistical assessment, not a safety guarantee.`;
  try { await navigator.clipboard.writeText(content);text('copy-result','Copied ✓');setTimeout(()=>text('copy-result','Copy report ↗'),1800); }
  catch { error('Clipboard access is unavailable in this browser.'); }
});
fetch('/api/health',{signal:AbortSignal.timeout(4500)}).then(r=>{if(!r.ok)throw Error('offline');text('api-status','Analysis engine online');$('api-dot').classList.add('online');}).catch(()=>{text('api-status','Analysis engine offline');$('api-dot').classList.add('offline');});
