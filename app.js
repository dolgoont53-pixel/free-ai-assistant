'use strict';
const $ = id => document.getElementById(id);
const paths = {
 mic:'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0ZM5 11v1a7 7 0 0 0 14 0v-1M12 19v3m-3 0h6',
 cloud:'M6 18h12a4.5 4.5 0 1 0-.8-8.9A6.5 6.5 0 0 0 4.6 10.8 3.7 3.7 0 0 0 6 18Z',
 settings:'M4 7h8m4 0h4M4 17h4m4 0h8M12 5v4m-4 6v4',
 new:'M12 5v14M5 12h14',
 attach:'M20 11.5 11 20.4A6 6 0 0 1 2.5 12L13 1.7a4.2 4.2 0 0 1 6 6L8.8 17.6a2.2 2.2 0 0 1-3.1-3.1L15 5.4',
 globe:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20M12 2a16 16 0 0 0 0 20 16 16 0 0 0 0-20',
 search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-2.5 6 6 6',
 calc:'M7 2h10q3 0 3 3v14q0 3-3 3H7q-3 0-3-3V5q0-3 3-3ZM8 7h8m-8 5h.4m3.5 0h.4m3.5 0h.4M8 17h.4m3.5 0h.4m3.5 0h.4',
 deep:'M9 18h6m-5 3h4M8 15c0-2-3-3-3-7a7 7 0 0 1 14 0c0 4-3 5-3 7M12 11v4m-2-6 2 2 2-2',
 send:'M12 20V4m-7 7 7-7 7 7',stop:'M6 6h12v12H6Z',
 x:'M6 6 18 18M18 6 6 18',code:'m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1Zm0 0v14',
 copy:'M9 8h10q2 0 2 2v9q0 2-2 2H9q-2 0-2-2v-9q0-2 2-2ZM3 15V5q0-2 2-2h10'
};
function icon(name) {
 const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg'), path=document.createElementNS(ns,'path');
 for (const [k,v] of Object.entries({viewBox:'0 0 24 24',stroke:'currentColor','stroke-width':'1.75',fill:name==='stop'?'currentColor':'none','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'})) svg.setAttribute(k,v);
 path.setAttribute('d',paths[name]); svg.append(path); return svg;
}
for(const el of document.querySelectorAll('[data-icon]'))el.prepend(icon(el.dataset.icon));
for(let i=0;i<13;i++){
 const p=document.createElementNS('http://www.w3.org/2000/svg','path');
 p.setAttribute('d','M-4 '+(52+i*4)+'Q57 '+(16+i*5)+' 101 '+(50+i*3)+'T245 '+(30+i*6));$('contours').append(p);
}
function add(parent,tag,cls,text){
 const node=document.createElement(tag);if(cls)node.className=cls;if(text)node.textContent=text;parent.append(node);return node;
}
const input=$('input'),send=$('send'),deep=$('deep'),stage=$('stage');
let historyPairs=[],sources=[],image=null,request=null,note='',provider='Wikipedia',loading=false;
let fastModel='',deepModel='';
function showMode(on){
 deep.setAttribute('aria-pressed',String(on));
 $('model').textContent=(on?'Deep · ':'Local · ')+(on?deepModel:fastModel);
}
try{note=localStorage.getItem('local-assistant-note')||''}catch{}
function hint(text,error=false){$('hint').textContent=text;$('hint').className=error?'error':''}
fetch('/info').then(r=>r.json()).then(data=>{
 fastModel=data.model;deepModel=data.deepModel||data.model;showMode(deep.getAttribute('aria-pressed')==='true');
 window.checkModels();provider=data.search;$('search').lastChild.textContent='Search '+provider;
}).catch(()=>hint('Close and reopen Local Assistant.',true));
function resize(){
 input.style.height='auto';input.style.height=input.scrollHeight+'px';
 send.disabled=loading||!!window.dictation?.active||(!request&&!input.value.trim());
 $('mic').disabled=loading||!!request||!!window.dictation?.active;
}
input.oninput=()=>{resize(); hint('')};
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!request&&!loading)submit()}};
deep.onclick=()=>{const on=deep.getAttribute('aria-pressed')!=='true';showMode(on);hint(on?'Deep uses '+deepModel+' for your next question. Switching models can take longer.':'');input.focus()};
for (const b of document.querySelectorAll('[data-prompt]')) b.onclick=()=>{input.value=b.dataset.prompt;resize();input.focus()};
function menu(open){$('menu').hidden=!open;$('openTools').setAttribute('aria-expanded',String(open))}
$('openTools').onclick=()=>menu($('menu').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('.tools'))menu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape')menu(false)});
for(const b of document.querySelectorAll('[data-prefix]'))b.onclick=()=>{
 const prefix=b.dataset.prefix;input.value=prefix+input.value.replace(/^\/(calc|web|search)\s+/i,'');menu(false);resize();input.focus();
 const hints={'/web ':'Add a public URL and an optional question. The page will be requested online.',
  '/search ':'Your query will be sent to '+provider+'.','/calc ':'Example   /calc sqrt(144) * 1.5',
  '/solve ':'Example   /solve 3(x + 4) = 21','/stats ':'Attach a CSV or TSV, then enter the column name. Example   /stats Quantity',
  '/find ':'Type a name or phrase to find matching lines.', '/symbols ':'Optionally type a name to filter declarations.', '/lint ':'Check syntax in attached Python and JSON files.',
  '/check ':'Your default model drafts and reviews one answer. This takes longer than Fast.'};
 if(['/find ','/symbols ','/lint '].includes(prefix))setCode(true);
 if(prefix==='/check ')showMode(false);
 hint(hints[prefix]);
};
$('prefs').onclick=()=>{$('note').value=note;$('settings').showModal()};
$('close').onclick=()=>$('settings').close();
$('forget').onclick=()=>{$('note').value='';$('save').click()};
$('save').onclick=()=>{
 note=$('note').value.trim();$('settings').close();
 try{if(note)localStorage.setItem('local-assistant-note',note);else localStorage.removeItem('local-assistant-note');hint(note?'Preferences saved in this app.':'Preferences cleared.')}
 catch{hint('Preferences apply to this window only.',true)}
};
function reset(){
 if(request||loading)return;
 window.dictation?.clear();
 setCode(false);projectInfo=null;historyPairs=[];sources=[];image=null;$('thread').replaceChildren();document.body.classList.remove('chatting');
 input.value='';showMode(false);hint('');chips();resize();input.focus();stage.hidden=true;
}
$('fresh').onclick=reset;
function chips(){
 const wrap=$('chips');wrap.replaceChildren();
 function badge(label,remove,preview){
  const tag=add(wrap,'div','tag');if(preview)add(tag,'img').src='data:image/jpeg;base64,'+preview;
  add(tag,'span','',label).title=label;
  const b=add(tag,'button');b.title='Detach '+label;b.append(icon('x'));b.disabled=!!request||loading;
  b.onclick=()=>{remove();chips()};
 }
 if(image)badge(image.name,()=>image=null,image.data);
 if(sources.length&&sources[0].url)badge(sources.length===1?sources[0].title:sources.length+' search sources',()=>sources=[]);
 else if(grouped()&&sources.length){
  const summary=sources.length+' files · '+(projectInfo?projectInfo.tokens.toLocaleString()+' / 1M '+projectInfo.unit:'project');
  badge(summary,()=>{sources=[];projectInfo=null});
  wrap.lastChild.classList.add('projectTag');
 }else sources.forEach((s,i)=>badge(s.title,()=>sources.splice(i,1)));
}
async function attach(files,folder=false){
 if(request||loading||window.dictation?.active||!files.length)return;
 loading=true;chips();resize();hint('Reading attachments locally…');
 let docs=sources[0]?.url?[]:sources.slice(),pic=image,added=false;
 try{
  let skipped=0,bytes=docs.reduce((total,d)=>total+new TextEncoder().encode(d.text).length,0);
  for(const f of files){
   if(folder&&(!acceptSource(f)||!f.size)){skipped++;continue}
   if(f.size>12000000&&f.type.startsWith('image/'))throw Error('Choose an image under 12 MB or a smaller text file.');
   if(/^image\/(png|jpeg|webp)$/.test(f.type)){
    const bitmap=await createImageBitmap(f),canvas=document.createElement('canvas');
    const k=Math.min(1,1200/Math.max(bitmap.width,bitmap.height));
    canvas.width=Math.max(1,Math.round(bitmap.width*k));canvas.height=Math.max(1,Math.round(bitmap.height*k));
    const c=canvas.getContext('2d');c.fillStyle='white';c.fillRect(0,0,canvas.width,canvas.height);
    c.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
    pic={name:f.name,data:canvas.toDataURL('image/jpeg',0.91).split(',')[1]};
   }else{
    if(f.size>16000000||/\.pdf$/i.test(f.name))throw Error('Use a text or code file, or attach an image of the page.');
    bytes+=f.size;
    if(bytes>16000000||docs.length>=1000)throw Error('Choose a smaller folder. Limit 1,000 files or 16 MB of text.');
    const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());
    if(folder&&!text.trim()){skipped++;continue}
    if(text.includes('\0')||!text.trim())throw Error('Choose a readable UTF-8 text file.');
    docs.push({title:folder?f.webkitRelativePath:f.name,text,url:'',folder});added=true;
   }
  }
  if(folder&&!added)throw Error('No supported source files found. Choose a code folder.');
  if(added){
   hint('Counting project tokens locally…');
   const counts=await countProject(docs);
   sources=docs;projectInfo=counts;
   if(grouped(docs)||folder)setCode(true);
  }
  image=pic;
  chips();hint(grouped()?'Local project ready.'+(skipped?' Skipped '+skipped+' excluded or empty files.':''):'Attached for follow-ups. Use × to detach.');input.focus();
 }catch(e){hint(e.message,true)}finally{loading=false;chips();resize()}
}
$('attach').onclick=()=>$('files').click();
$('files').onchange=e=>{attach([...e.target.files]);e.target.value=''};
input.addEventListener('paste',e=>{if(e.clipboardData.files.length){e.preventDefault();attach([...e.clipboardData.files])}});
document.addEventListener('dragover',e=>e.preventDefault());
document.addEventListener('drop',e=>{e.preventDefault();attach([...e.dataTransfer.files])});
// Render only text and a small Markdown subset. Never insert model HTML.
function render(node,text){
 node.replaceChildren();
 const parts=text.split('\x60\x60\x60');
 parts.forEach((part,i)=>{
  if(i%2){add(node,'pre','',part.replace(/^[\w.+#-]*\n/,'').trimEnd());return}
  const regex=/(\*\*[^*\n]+\*\*|\x60[^\x60\n]+\x60|^#{1,4} .+$)/gm;
  for(const segment of part.split(regex)){
   if(segment.startsWith('**')&&segment.endsWith('**'))add(node,'strong','',segment.slice(2,-2));
   else if(segment.startsWith('\x60')&&segment.endsWith('\x60'))add(node,'code','',segment.slice(1,-1));
   else if(/^#{1,4} /.test(segment))add(node,'h3','',segment.replace(/^#+ /,''));
   else node.append(document.createTextNode(segment));
  }
 });
}
function links(parent,refs,selected=null){
 if(!refs.length)return;
 const wrap=add(parent,'div','links');
 refs.forEach((s,i)=>{
  if(selected&&!selected.includes(i+1)||i>=10&&!selected||selected&&selected.indexOf(i+1)>=10)return;
  const link=/^https?:\/\//i.test(s.url);const el=add(wrap,link?'a':'span','', '['+(i+1)+'] '+s.title);
  if(link){el.href=s.url;el.target='_blank';el.rel='noopener noreferrer';el.title=s.url}
 });
}
function busy(on){
 for(const id of ['fresh','codeMode','addProject','deep','attach','openTools'])$(id).disabled=on;
 send.replaceChildren(icon(on?'stop':'send'));send.title=on?'Stop':'Send';send.setAttribute('aria-label',send.title);
 chips();resize();
}
send.onclick=()=>request?request.abort():submit();
async function submit(){
 const prompt=input.value.trim();if(!prompt||request||loading||window.dictation?.active)return;
 if(prompt==='/clear'){reset();return}
 if(prompt==='/detach'){sources=[];image=null;chips();input.value='';resize();hint('Attachments removed.');return}
 const body={prompt,sources,image,history:historyPairs,note,preferred:fastModel,deep:deep.getAttribute('aria-pressed')==='true',coding};
 window.dictation?.clear();
 request=new AbortController();document.body.classList.add('chatting');input.value='';hint('');busy(true);
 const q=add($('thread'),'div','user',prompt),box=add($('thread'),'article','answer');
 const by=add(box,'div','byline');by.append(document.querySelector('.brand .logo').cloneNode(true),'Local assistant');
 let selectedRefs=null;
 const reply=add(box,'div','reply');stage.hidden=false;stage.textContent='Getting ready';
 let follow=true,done=false,started=Date.now(),label='Getting ready';
 let frame=0;
 const scroll=()=>{if(follow&&!frame)frame=requestAnimationFrame(()=>{frame=0;if(follow)window.scrollTo(0,document.body.scrollHeight)})};
 const track=()=>follow=window.scrollY+window.innerHeight>=document.body.scrollHeight-100;
 window.addEventListener('scroll',track);scroll();
 const timer=setInterval(()=>{stage.textContent=label+' · '+Math.floor((Date.now()-started)/1000)+'s'},1000);
 try{
  const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json','X-Local-Chat':'1'},body:JSON.stringify(body),signal:request.signal});
  if(!r.ok)throw Error(r.status===413?'This request is too large. Remove an attachment.':'Local server error '+r.status);
  const reader=r.body.getReader(),decoder=new TextDecoder();let pending='';
  while(true){
   const chunk=await reader.read();if(chunk.done)break;
   const lines=(pending+decoder.decode(chunk.value,{stream:true})).split('\n');pending=lines.pop();
   for(const line of lines){
    if(!line)continue;const [event,data]=JSON.parse(line);
    if(event==='error')throw Error(data);
    if(event==='status'){label=data;stage.textContent=data;stage.hidden=false}
    if(event==='context'){selectedRefs=data.refs;contextNote(box,data)}
    if(event==='math')add(box,'div','math','Local calculation   '+data);
    if(event==='warning')add(box,'div','warning',data);
    if(event==='replace'){render(reply,data);stage.hidden=true}
    if(event==='token'){if(!reply.firstChild)reply.append(document.createTextNode(''));reply.firstChild.appendData(data);stage.hidden=true}
    if(event==='sources'){sources=data;chips()}
    if(event==='done'){
     done=true;render(reply,data);links(box,sources,selectedRefs);showMode(false);
     historyPairs=[...historyPairs.slice(-39),[prompt,data]];
     const b=add(by,'button','','Copy');b.prepend(icon('copy'));
     b.onclick=async()=>{try{await navigator.clipboard.writeText(data);b.lastChild.textContent='Copied';setTimeout(()=>b.lastChild.textContent='Copy',1300)}catch{hint('Select the answer to copy it.',true)}};
    }
   }
   scroll();
  }
  if(!done)throw Error('The local connection closed. Please try again.');
 }catch(e){
  if(!done){
   if(!input.value)input.value=prompt;
   if(!reply.textContent){q.remove();box.remove()}else add(box,'div','warning','Incomplete answer');
   if(!$('thread').childElementCount)document.body.classList.remove('chatting');
   hint(e.name==='AbortError'?'Stopped.':e.message,true);
  }
 }finally{
  clearInterval(timer);stage.hidden=true;request=null;busy(false);input.focus({preventScroll:true});scroll();window.removeEventListener('scroll',track);
 }
}
resize();

let coding=false,projectInfo=null;
function grouped(list=sources){
 return list.some(s=>s.folder)||list.length>5||list.reduce((n,d)=>n+d.text.length,0)>1000000;
}
function setCode(value){
 coding=value;
 $('codeMode').setAttribute('aria-pressed',String(value));
 $('codeBar').hidden=!value;
 input.placeholder=value?'Ask about a function, bug or change…':'Ask anything…';
 resize();
}
$('codeMode').onclick=()=>{setCode(!coding);hint(coding?'Add a project or paste code. Try /find, /symbols or /lint.':'');input.focus()};
$('addProject').onclick=$('projectMenu').onclick=()=>{menu(false);$('projectInput').click()};
$('projectInput').onchange=e=>{const files=[...e.target.files];e.target.value='';if(files.length)attach(files,true)};
$('fullMenu').onclick=()=>{menu(false);$('fullDialog').showModal()};
$('fullCancel').onclick=()=>$('fullDialog').close();
$('fullUse').onclick=()=>{
 $('fullDialog').close();setCode(true);
 input.value='/million '+input.value.replace(/^\/(?:million|code)\s+/i,'');
 hint('Full 1M for this message only. Requires an installed high-memory model.');resize();input.focus();
};
function acceptSource(file){
 const path=file.webkitRelativePath||file.name;
 const parts=path.toLowerCase().split('/');
 const blocked=new Set(['node_modules','venv','env','target','dist','build','coverage','vendor','out','bin','obj','__pycache__','secrets','credentials','keys','cache']);
 if(parts.some(p=>p.startsWith('.')||blocked.has(p)))return false;
 return !/(?:^|[_.-])(secrets?|credentials?|tokens?|private[-_]?key|passwords?|id_rsa|id_ed25519|service[-_]?account)(?:[_.-]|$)|\.min\.\w+$|(?:package-lock|yarn.lock|pnpm-lock)/i.test(file.name)
  && /(?:^dockerfile$|^makefile$|^cmakelists\.txt$|\.(?:py|pyi|js|jsx|cjs|mjs|ts|tsx|html?|css|scss|vue|svelte|java|cs|cpp|c|cc|h|hpp|go|rs|rb|php|kt|kts|swift|scala|sql|lua|r|dart|zig|exs?|sh|ps1|bat|cmd|gd|csproj|toml|yml|yaml|md|txt|json|xml|graphql|proto))$/i.test(file.name);
}
async function countProject(docs){
 const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json','X-Local-Chat':'1'},body:JSON.stringify({action:'measure',sources:docs})});
 if(!r.ok)throw Error('Choose a smaller project or reopen the assistant.');
 const [kind,data]=JSON.parse((await r.text()).trim());
 if(kind!=='done')throw Error(data||'Unable to count this project.');
 return data;
}
function contextNote(box,data){
 const label=data.full?'Full 1M · complete files':(data.files?'Project search · '+data.refs.length+' of '+data.files+' files selected · ':'Code · ')+data.window.toLocaleString()+' token window';
 add(box,'div','contextNote',label);
}

;
(() => {
 const dialog=$('models'), opener=$('chooseModel'), status=$('availability');
 const tags={4:'qwen3.5:4b',9:'qwen3.5:9b'};
 let known=[], runner=false, transfer=null, checking=false;
 const setup={method:'POST',headers:{'X-Model-Setup':'1'}};
 function select(tag,save){
   fastModel=tag;
   if(save)try{localStorage.setItem('default-chat-model',tag)}catch{}
   showMode(deep.getAttribute('aria-pressed')==='true');
 }
 function refresh(){
   const custom=!Object.values(tags).includes(fastModel);
   opener.classList.toggle('setup',(!runner||!known.length)&&!custom);
   $('ollamaHelp').hidden=runner;
   $('modelChoices').hidden=!runner;
   $('retry').disabled=checking||!!transfer;
   $('stopPull').hidden=!transfer;
   $('modelsDone').textContent=transfer?'Hide':'Done';
   for(const id of [4,9]){
     const btn=$('pick'+id),name=tags[id],has=known.includes(name),selected=has&&fastModel===name;
     btn.textContent=selected?'Selected':has?'Use model':'Download';
     btn.disabled=selected||!!transfer||checking;
     btn.classList.toggle('selected',selected);
     btn.onclick=()=>{if(has){select(name,true);refresh()}else download(id)};
   }
 }
 async function scan(start=false){
   if(transfer||checking)return;
   checking=true;
   status.className='';
   status.textContent='Checking Ollama…';
   $('retry').disabled=true;
   try{
     const resp=await (start?fetch('/model-start',setup):fetch('/models'));
     if(!resp.ok)throw Error();
     const data=await resp.json();
     runner=data.running;known=data.installed;
     if(Object.values(tags).includes(fastModel)&&known.length){
       let pref;
       try{pref=localStorage.getItem('default-chat-model')}catch{}
       if(known.includes(pref))select(pref,false);
       else if(!known.includes(fastModel))select(known[0],false);
     }
     status.textContent=!runner?'Ollama is not running.':known.length?'Ollama is ready.':'Download a model to start chatting on this PC.';
   }catch{status.textContent='Could not check the local models. Reopen Local Assistant.';status.className='failed'}
   finally{checking=false;refresh()}
 }
 async function download(id){
   if(transfer||checking||!runner)return;
   transfer=new AbortController();
   status.textContent='Contacting Ollama…';status.className='';refresh();
   let success=false;
   try{
     const res=await fetch('/get-'+id+'b',{...setup,signal:transfer.signal});
     if(!res.ok)throw Error('Download unavailable. Check Ollama and try again.');
     const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
     let pending='';
     while(true){
       const {done,value}=await reader.read();if(done)break;
       const lines=(pending+value).split('\n');pending=lines.pop();
       for(const line of lines){
         if(!line)continue;
         const [event,text]=JSON.parse(line);
         if(event==='error')throw Error(text);
         if(event==='done')success=true;
         if(event==='progress')status.textContent=text;
       }
     }
     if(!success)throw Error('Download interrupted. Try again.');
   }catch(e){status.textContent=e.name==='AbortError'?'Download canceled.':e.message;status.className='failed'}
   finally{transfer=null;refresh()}
   if(success)await scan();
 }
 $('stopPull').onclick=()=>transfer?.abort();
 $('retry').onclick=()=>scan(true);
 $('modelsDone').onclick=$('closeModels').onclick=()=>dialog.close();
 opener.onclick=()=>{dialog.showModal();if(!transfer)scan()};
 window.checkModels=scan;
})();
