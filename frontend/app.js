const FIELDS = [
  ['name','नाम','Name'],['age_years','उम्र','Age (years)'],['months_pregnant','गर्भ के महीने','Months pregnant'],
  ['bp_systolic','बीपी ऊपर','BP systolic'],['bp_diastolic','बीपी नीचे','BP diastolic'],['weight_kg','वज़न','Weight (kg)'],
  ['haemoglobin_g_dl','हीमोग्लोबिन','Haemoglobin (g/dL)'],['iron_tablets_given','आयरन की गोलियां','Iron tablets given'],
  ['next_visit_date','अगली मुलाक़ात','Next visit'],['danger_signs','बताए गए लक्षण','Reported signs']
];
const ui = {
  voiceTitle:['बोलकर रिकॉर्ड करें','Speak to record'], voiceSub:['एक बार में पूरी मुलाक़ात बताएं। बीपी ऐसे बोलें: “एक सौ बीस बाय अस्सी।” अगली मुलाक़ात की तारीख भी बताएं।','Speak the whole visit at once. Say BP as “120 over 80,” and include the next meeting date.'],
  micStart:['सुनना शुरू करें','Start listening'], micStop:['सुनना रोकें','Stop listening'], sampleLabel:['डेमो नोट','Demo note'], sampleEmpty:['एक नमूना चुनें','Choose a sample'], sampleButton:['नमूना चलाएं','Play sample'],
  transcriptTitle:['आपकी बात','Your note'], transcriptEmpty:['माइक दबाएं, नमूना चुनें, या नीचे लिखें।','Tap the mic, choose a sample, or type below.'], responseTitle:['अगला कदम','Next step'], replay:['फिर सुनें','Replay'], stop:['आवाज़ रोकें','Stop speaking'],
  confirm:['सही है','Confirm'], undo:['वापस','Undo'], typeLabel:['बोलना उपलब्ध न हो तो यहां लिखें','If speech is unavailable, type here'], send:['भेजें','Send'], recordTitle:['मुलाक़ात का रिकॉर्ड','Visit record'], exportTitle:['निर्यात करें','Export'],
  exportHint:['सभी ज़रूरी जानकारी मिलने पर निर्यात खुलेगा।','Exports unlock when all required fields are complete.'], copy:['कॉपी · रजिस्टर पंक्ति','Copy · register row'], csv:['CSV डाउनलोड','Download CSV'], json:['JSON डाउनलोड','Download JSON'],
  visitsTitle:['आज की मुलाक़ातें','Today’s visits'], clear:['सब हटाएं','Clear all'], emptyVisits:['आज अभी कोई रिकॉर्ड सहेजा नहीं गया।','No records saved today yet.']
};
const STATUS = {confirmed:['✓','पुष्टि','Confirmed'],heard:['◉','सुना','Heard'],missing:['!','बाकी','Missing'],check:['×','जांचें','Check']};
const $ = (id) => document.getElementById(id);
let uiLang = 'hi';
let speechLang = 'hi-IN';
let samples = [];
let transcriptText = '';
let interimText = '';
let sessionState = 'LISTENING';
let record = {};
let lastResponse = '';
let recognition = null;
let listening = false;
let finalSent = false;
let finalTranscript = '';

function text(key){return ui[key]?.[uiLang === 'hi' ? 0 : 1] ?? key;}
function phase(){return typeof sessionState === 'object' ? (sessionState.phase || sessionState.state || 'LISTENING') : sessionState;}
function escapeHtml(value){return String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function entry(key){const item=record?.[key];return item&&typeof item==='object'&&'value'in item?item:{value:item??null,status:item==null?'missing':'heard',source:'',reason:''};}
function prettyValue(key,value){
  if(key==='danger_signs'&&(value===null||value===undefined||(Array.isArray(value)&&value.length===0))) return uiLang==='hi'?'कोई नहीं बताया गया':'None reported';
  if(value===null||value===undefined||value==='') return uiLang==='hi'?'—':'—';
  if(key==='iron_tablets_given') return value?(uiLang==='hi'?'दी गई':'Given'):(uiLang==='hi'?'नहीं दी':'Not given');
  if(key==='danger_signs') return Array.isArray(value)?(value.length?value.join(', '):(uiLang==='hi'?'कोई नहीं बताया गया':'None reported')):value;
  return String(value);
}
function renderRecord(statuses={}){
  const container=$('recordFields');
  container.innerHTML=FIELDS.map(([key,hi,en])=>{
    const item=entry(key), noSigns=key==='danger_signs'&&(!Array.isArray(item.value)||item.value.length===0), status=noSigns?'none-reported':(statuses[key]||item.status||'missing'), def=noSigns?(uiLang==='hi'?['–','कोई नहीं बताया गया','None reported']:['–','कोई नहीं बताया गया','None reported']):(STATUS[status]||STATUS.missing);
    const label=uiLang==='hi'?hi:en;
    const source=(item.source_span||item.source||'').trim();
    const reason=item.reason||'';
    const neutralStyle=noSigns?' style="color:#59636e;background:#f1f3f5"':'';
    return `<article class="record-field" data-field="${key}"><span class="field-label">${label}</span><span class="field-value">${escapeHtml(prettyValue(key,item.value))}</span><span class="status ${status}"${neutralStyle}><span class="status-icon" aria-hidden="true">${def[0]}</span><span>${uiLang==='hi'?def[1]:def[2]}</span></span>${reason?`<span class="field-reason">${escapeHtml(reason)}</span>`:''}</article>`;
  }).join('');
  const required=FIELDS.slice(0,9).map(([key])=>key);
  const done=required.filter(key=>entry(key).value!==null&&entry(key).value!==undefined&&entry(key).value!==''&&entry(key).status!=='check').length;
  $('completeBadge').textContent=uiLang==='hi'?`${done} / 9 पूरे`:`${done} / 9 complete`;
  const danger=entry('danger_signs').value||[];
  $('dangerFlag').classList.toggle('hidden',!Array.isArray(danger)||danger.length===0);
  const complete=done===9;
  ['copyRow','downloadCsv','downloadJson'].forEach(id=>$(id).disabled=!complete);
  const focus=typeof sessionState==='object'?(sessionState.focus_field||sessionState.prompted_field):null;
  document.querySelectorAll('.record-field').forEach(row=>row.classList.toggle('focused',row.dataset.field===focus));
  if(transcriptText){
    const spans=[...new Set(FIELDS.flatMap(([key])=>{
      const item=entry(key);const many=Array.isArray(item.source_spans)?item.source_spans:[];
      return [...many,item.source_span||item.source||''].map(value=>String(value).trim()).filter(Boolean);
    }))].sort((a,b)=>b.length-a.length);
    let cursor=0,html='';
    while(cursor<transcriptText.length){
      let bestIndex=-1,bestSpan='';
      for(const span of spans){const index=transcriptText.indexOf(span,cursor);if(index>=0&&(bestIndex<0||index<bestIndex||(index===bestIndex&&span.length>bestSpan.length))){bestIndex=index;bestSpan=span;}}
      if(bestIndex<0){html+=escapeHtml(transcriptText.slice(cursor));break;}
      html+=escapeHtml(transcriptText.slice(cursor,bestIndex))+`<mark>${escapeHtml(bestSpan)}</mark>`;
      cursor=bestIndex+bestSpan.length;
    }
    $('transcript').innerHTML=html+(interimText?` ${escapeHtml(interimText)}`:'');
  }
}
function setTranscript(textValue, stateLabel){
  transcriptText=textValue||'';
  $('transcript').textContent=transcriptText||text('transcriptEmpty');
  $('transcriptState').textContent=stateLabel|| (transcriptText?(uiLang==='hi'?'सुना गया':'Heard'):(uiLang==='hi'?'अभी खाली':'Empty'));
  if(record) renderRecord();
}
function speak(textValue){
  if(!('speechSynthesis'in window)||!textValue)return;
  window.speechSynthesis.cancel();
  const utterance=new SpeechSynthesisUtterance(textValue);
  utterance.lang='hi-IN';
  const voices=window.speechSynthesis.getVoices();
  utterance.voice=voices.find(v=>v.lang?.toLowerCase().startsWith('hi'))||voices.find(v=>v.lang?.toLowerCase().startsWith('en-in'))||null;
  utterance.rate=.92; window.speechSynthesis.speak(utterance);
}
function showResponse(hi,roman){
  lastResponse=hi||'';
  $('sayText').textContent=uiLang==='hi'?hi:(roman||hi);
  speak(hi);
}
function updateStaticText(){
  document.documentElement.lang=uiLang==='hi'?'hi':'en';
  $('voiceTitle').textContent=text('voiceTitle'); $('voiceSub').textContent=text('voiceSub');
  $('micLabel').textContent=listening?text('micStop'):text('micStart');
  $('sampleLabel').textContent=text('sampleLabel'); $('sampleButtonText').textContent=text('sampleButton');
  $('transcriptTitle').textContent=text('transcriptTitle'); $('responseTitle').textContent=text('responseTitle');
  $('replayText').textContent=text('replay'); $('stopText').textContent=text('stop'); $('confirmText').textContent=text('confirm'); $('undoText').textContent=text('undo');
  $('typeLabel').textContent=text('typeLabel'); $('sendTyped').textContent=text('send'); $('recordTitle').textContent=text('recordTitle'); $('exportTitle').textContent=text('exportTitle');
  $('exportHint').textContent=text('exportHint'); $('copyRow').textContent=text('copy'); $('downloadCsv').textContent=text('csv'); $('downloadJson').textContent=text('json');
  $('visitsTitle').textContent=text('visitsTitle'); $('clearVisits').textContent=text('clear'); if($('emptyVisits')) $('emptyVisits').textContent=text('emptyVisits');
  if(!transcriptText)$('transcript').textContent=text('transcriptEmpty');
  if(lastResponse)$('sayText').textContent=uiLang==='hi'?lastResponse:$('sayText').textContent;
  renderRecord(); renderVisits();
}
function updateSpeechButton(){ $('speechLanguage').textContent=speechLang==='hi-IN'?'हिंदी · hi-IN':'English · en-IN'; $('speechLanguage').setAttribute('aria-pressed',String(speechLang==='en-IN')); $('speechLanguage').setAttribute('aria-label',`Speech language: ${speechLang}`); }
async function submitTurn(utterance){
  const value=String(utterance||'').trim(); if(!value)return;
  setTranscript(value,uiLang==='hi'?'प्रक्रिया हो रही है…':'Processing…');
  try{
    const res=await fetch('/api/turn',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session:{state:sessionState,record},utterance:value})});
    if(!res.ok) throw new Error(`Server returned ${res.status}`);
    const data=await res.json(); sessionState=data.state; record=data.record; renderRecord(data.statuses);
    setTranscript(value,uiLang==='hi'?'सुन लिया':'Heard'); showResponse(data.say_hi,data.say_roman);
    $('connectionStatus').innerHTML='<i></i> '+(phase()==='DONE'?'DONE':'READY');
    if(phase()==='DONE') saveVisit();
  }catch(error){showNotice(uiLang==='hi'?'सर्वर से संपर्क नहीं हो पाया। नमूना चुनें या लिखकर भेजें।':'Could not reach the server. Choose a sample or type your note.');}
}
function showNotice(message){$('speechNotice').textContent=message;$('speechNotice').classList.remove('hidden');}
function initRecognition(){
  const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SpeechRecognition){
    $('micButton').disabled=true;$('micButton').classList.add('unsupported');
    showNotice(uiLang==='hi'?'इस ब्राउज़र में voice recognition उपलब्ध नहीं है। नमूना या लिखने वाला विकल्प इस्तेमाल करें।':'Speech recognition is not supported in this browser. Use a sample or the typing fallback.');
    return;
  }
  recognition=new SpeechRecognition(); recognition.lang=speechLang; recognition.continuous=true; recognition.interimResults=true;
  recognition.onstart=()=>{listening=true;finalSent=false;finalTranscript='';interimText='';$('micButton').classList.add('listening');$('micButton').setAttribute('aria-label',text('micStop'));$('micLabel').textContent=text('micStop');$('connectionStatus').classList.add('listening');$('connectionStatus').innerHTML='<i></i> LISTENING';$('speechNotice').classList.add('hidden');};
  recognition.onresult=(event)=>{
    let finals='';let interim='';
    for(let i=0;i<event.results.length;i++){const part=event.results[i][0].transcript;if(event.results[i].isFinal)finals+=part+' ';else interim+=part;}
    finalTranscript=finals.trim();
    interimText=interim;
    const shown=[finalTranscript,interim.trim()].filter(Boolean).join(' '); if(shown){$('transcript').textContent=shown;$('transcriptState').textContent=uiLang==='hi'?'सुन रहे हैं…':'Listening…';}
  };
  recognition.onerror=(event)=>{
    listening=false;$('micButton').classList.remove('listening');$('connectionStatus').classList.remove('listening');$('micLabel').textContent=text('micStart');
    const msg=event.error==='not-allowed'?(uiLang==='hi'?'माइक अनुमति नहीं मिली। नीचे लिखें या नमूना चलाएं।':'Microphone permission was denied. Type below or play a sample.'):(event.error==='network'?'Speech needs internet in Chrome; use sample or typing.':(uiLang==='hi'?'आवाज़ नहीं मिली। फिर कोशिश करें या लिखकर भेजें।':'No speech detected. Try again or type your note.'));
    showNotice(msg);
  };
  recognition.onend=()=>{listening=false;$('micButton').classList.remove('listening');$('micButton').setAttribute('aria-label',text('micStart'));$('micLabel').textContent=text('micStart');$('connectionStatus').classList.remove('listening');if($('connectionStatus').textContent.includes('LISTENING'))$('connectionStatus').innerHTML='<i></i> READY';const value=finalTranscript.trim();finalTranscript='';interimText='';if(value&&!finalSent){finalSent=true;submitTurn(value);}};
}
$('micButton').addEventListener('click',()=>{
  if(!recognition){showNotice(uiLang==='hi'?'नमूना या लिखने वाला विकल्प इस्तेमाल करें।':'Use a sample or typing fallback.');return;}
  if(listening){recognition.stop();return;}
  recognition.lang=speechLang;interimText='';finalSent=false;
  try{recognition.start();}catch(_){showNotice(uiLang==='hi'?'माइक शुरू नहीं हुआ। कुछ क्षण बाद फिर कोशिश करें।':'Could not start microphone. Try again in a moment.');}
});
$('speechLanguage').addEventListener('click',()=>{speechLang=speechLang==='hi-IN'?'en-IN':'hi-IN';updateSpeechButton();if(recognition){recognition.stop();recognition.lang=speechLang;} });
$('uiLanguage').addEventListener('change',e=>{uiLang=e.target.value;updateStaticText();});
$('typingForm').addEventListener('submit',e=>{e.preventDefault();const value=$('typedNote').value;submitTurn(value);$('typedNote').value='';});
$('confirmButton').addEventListener('click',()=>submitTurn('haan'));
$('undoButton').addEventListener('click',()=>submitTurn('undo'));
$('replay').addEventListener('click',()=>speak(lastResponse));
$('stopSpeaking').addEventListener('click',()=>window.speechSynthesis?.cancel());
$('playSample').addEventListener('click',()=>{const item=samples.find(s=>s.id===$('sampleSelect').value);if(item)submitTurn(item.transcript);else showNotice(uiLang==='hi'?'पहले नमूना चुनें।':'Choose a sample first.');});
async function loadSamples(){try{const res=await fetch('/api/samples');samples=await res.json();$('sampleSelect').innerHTML=`<option value="">${text('sampleEmpty')}</option>`+samples.map(s=>`<option value="${escapeHtml(s.id)}">${escapeHtml(s.label)}</option>`).join('');}catch(_){showNotice('Could not load samples. Type a note instead.');}}
function todayKey(){const now=new Date();const pad=value=>String(value).padStart(2,'0');return `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}`;}
function readVisits(){try{const all=JSON.parse(localStorage.getItem('ashabol.visits')||'{}');return all[todayKey()]||[];}catch(_){return [];}}
function writeVisits(visits){try{const all=JSON.parse(localStorage.getItem('ashabol.visits')||'{}');all[todayKey()]=visits;localStorage.setItem('ashabol.visits',JSON.stringify(all));}catch(_){showNotice(uiLang==='hi'?'इस ब्राउज़र में localStorage उपलब्ध नहीं है।':'Browser localStorage is unavailable.');}}
function saveVisit(){if(!record||phase()!=='DONE')return;const visits=readVisits();const value=entry('name').value||`Visit ${visits.length+1}`;const signature=JSON.stringify(record);if(visits.some(v=>v.signature===signature))return;visits.unshift({name:value,at:new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}),signature,record});writeVisits(visits);renderVisits();}
function renderVisits(){const visits=readVisits();const list=$('visitsList');if(!list)return;if(!visits.length){list.innerHTML=`<p id="emptyVisits" class="muted">${text('emptyVisits')}</p>`;return;}list.innerHTML=visits.map(v=>`<div class="visit-item"><div><strong>${escapeHtml(v.name)}</strong><small>${escapeHtml(v.at)} · ${escapeHtml(v.record?.next_visit_date?.value||'')}</small></div><button class="text-button view-visit" data-signature="${escapeHtml(v.signature)}">${uiLang==='hi'?'देखें':'View'}</button></div>`).join('');list.querySelectorAll('.view-visit').forEach(button=>button.addEventListener('click',()=>{const item=readVisits().find(v=>v.signature===button.dataset.signature);if(item){record=item.record;sessionState={phase:'DONE'};renderRecord();}}));}
$('clearVisits').addEventListener('click',()=>{writeVisits([]);renderVisits();});
async function exportAs(format){try{const res=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({record,format})});const data=await res.json();if(!res.ok)throw new Error(data.detail||'Export failed');if(format==='row'){await navigator.clipboard.writeText(data.text);$('exportFeedback').textContent=uiLang==='hi'?'रजिस्टर पंक्ति कॉपी हो गई।':'Register row copied.';}else{const blob=new Blob([data.text],{type:format==='csv'?'text/csv;charset=utf-8':'application/json;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`ashabol-visit.${format}`;a.click();URL.revokeObjectURL(url);$('exportFeedback').textContent=uiLang==='hi'?'फ़ाइल डाउनलोड हो गई।':'File downloaded.';}}catch(error){$('exportFeedback').textContent=error.message.includes('clipboard')?(uiLang==='hi'?'कॉपी की अनुमति नहीं मिली।':'Clipboard permission was not granted.'):error.message;}}
$('copyRow').addEventListener('click',()=>exportAs('row'));$('downloadCsv').addEventListener('click',()=>exportAs('csv'));$('downloadJson').addEventListener('click',()=>exportAs('json'));
async function init(){
  try{const health=await fetch('/api/health').then(r=>r.json());$('llmStatus').textContent=`LLM assist: ${health.llm_assist} · rule-based extraction`;}catch(_){$('llmStatus').textContent='LLM assist: key not set · rule-based extraction';}
  await loadSamples();initRecognition();updateSpeechButton();renderRecord();renderVisits();updateStaticText();
}
init();
