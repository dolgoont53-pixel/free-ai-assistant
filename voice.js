'use strict';
(() => {
  const panel=$('voicePanel'), state=$('voiceState'), player=$('voicePlayer'), words=$('voiceWords');
  const clock=$('voiceTime'), stop=$('voiceStop'), meter=$('voiceLevel'), pen=meter.getContext('2d');
  const maxSeconds=120;
  let active=null, clip=null;
  function lock(on) {
    input.readOnly=on;
    for(const id of ['attach','openTools','deep','codeMode','addProject','prefs','fresh']) {
      if($(id))$(id).disabled=on;
    }
    for(const b of document.querySelectorAll('#ideas button'))b.disabled=on;
    resize();
  }
  function closeMic(s) {
    if(s.stream)for(const t of s.stream.getTracks())t.stop();
    clearInterval(s.timer);
    clearTimeout(s.flushTimer);
    if(s.source)s.source.disconnect();
    if(s.capture)s.capture.disconnect();
    if(s.context && s.context.state!=='closed')s.context.close().catch(()=>{});
    s.stream=s.source=s.capture=s.context=null;
  }
  function endSession(s) {
    active=null;
    closeMic(s);
    if(s.worker)s.worker.terminate();
    clearTimeout(s.timeout);
    s.chunks.length=0;
    lock(false);
  }
  function clear() {
    if(active)endSession(active);
    if(clip){
      player.pause();
      player.removeAttribute('src');player.load();
      URL.revokeObjectURL(clip.url);
      $('voiceSave').removeAttribute('href');
      clip=null;
    }
    panel.hidden=true;
    words.textContent='';
  }
  window.dictation={clear,get active(){return !!active}};
  function wav(chunks,n,rate) {
    const buffer=new ArrayBuffer(44+2*n), view=new DataView(buffer);
    function str(start,text){for(let i=0;i<text.length;i++)view.setUint8(start+i,text.charCodeAt(i))}
    str(0,'RIFF');view.setUint32(4,36+2*n,true);str(8,'WAVEfmt ');view.setUint32(16,16,true);
    view.setUint16(20,1,true);view.setUint16(22,1,true);view.setUint32(24,rate,true);
    view.setUint32(28,rate*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
    str(36,'data');view.setUint32(40,n*2,true);
    let offset=44;
    for(const chunk of chunks)for(const v of chunk){
      view.setInt16(offset, Math.max(-32768, Math.min(32767, Math.round(32768*v))),true);
      offset+=2;
    }
    return URL.createObjectURL(new Blob([buffer],{type:'audio/wav'}));
  }
  function showMeter(s,block){
    let total=0;
    for(const x of block)total+=x*x;
    s.bars.shift();
    s.bars.push(Math.min(1,Math.sqrt(total/block.length)*5));
    pen.clearRect(0,0,400,56);
    pen.fillStyle='#227463';
    s.bars.forEach((level,i)=>{const h=4+level*48;pen.fillRect(i*10+1,28-h/2,6,h)});
  }
  function complete(s) {
    if(active!==s)return;
    if(s.count<s.rate*0.15){
      clear();hint('The recording was too short. Tap the mic and speak for a moment.',true);return;
    }
    const url=wav(s.chunks,s.count,s.rate);
    const text=s.results.join(' ').replace(/\s+/g,' ').trim();
    const original=input.value;
    const proposed=original+(original&&!/\s$/.test(original)?' ':'')+text;
    const fits=proposed.length<=input.maxLength;
    clip={url,original,after:text&&fits?proposed:original};
    endSession(s);
    $('voiceCapture').hidden=true;$('voiceReview').hidden=false;
    words.textContent='';
    player.src=url;$('voiceSave').href=url;
    if(text&&fits){
      input.value=proposed;
      hint(s.failed?'Partial transcript. Check the words before sending.':'Review or edit the transcript. Audio stays in this tab.',s.failed);
    }else if(text){
      words.textContent=text;hint('The message is full. Shorten it and copy the transcript you need.',true);
    }else{
      hint(s.failed?'Recording ready. Transcription failed. Replay or save the audio.':'No clear speech detected. Replay the clip or try again.',true);
    }
    resize();input.focus({preventScroll:true});input.setSelectionRange(input.value.length,input.value.length);
    input.scrollTop=input.scrollHeight;
  }
  function failed(s) {
    if(active!==s)return;
    s.failed=true;
    if(s.worker)s.worker.terminate();
    s.worker=null;
    if(s.flushed)complete(s);
    else words.textContent='Recording audio only. English transcription is unavailable.';
  }
  function pump(s){
    if(active!==s||!s.ready||s.failed||s.inFlight)return;
    if(s.sent<s.chunks.length){
      const data=s.chunks[s.sent++].map(v=>Math.max(-32768,Math.min(32767,v*32768)));
      s.inFlight=true;
      s.worker.postMessage({action:'audioChunk',recognizerId:'dictation',data,sampleRate:s.rate},[data.buffer]);
    }else if(s.flushed&&!s.finishing){
      s.finishing=true;
      s.worker.postMessage({action:'retrieveFinalResult',recognizerId:'dictation'});
    }
  }
  function startSpeech(s){
    try{
      const worker=s.worker=new Worker('/voice/speech-worker.js');
      s.timeout=setTimeout(()=>failed(s),45000);
      worker.onerror=()=>failed(s);
      worker.onmessage=({data:m})=>{
        if(active!==s||s.failed||!m)return;
        if(m.event==='error'){failed(s);return}
        if(m.event==='load'){
          if(!m.result){failed(s);return}
          if(!s.flushed)clearTimeout(s.timeout);
          worker.postMessage({action:'create',recognizerId:'dictation',sampleRate:s.rate});
          s.ready=true;words.textContent='';pump(s);return;
        }
        if(m.event!=='result'&&m.event!=='partialresult')return;
        s.inFlight=false;
        if(m.event==='result'&&m.result?.text)s.results.push(m.result.text);
        words.textContent=[...s.results,m.result?.partial||''].join(' ').trim();
        words.scrollTop=words.scrollHeight;
        if(s.finishing)complete(s);else pump(s);
      };
      worker.postMessage({action:'set',key:'logLevel',value:-1});
      worker.postMessage({action:'load',modelUrl:'/voice/en-us-0.15.tar.gz'});
    }catch{failed(s)}
  }
  function flush(s){
    if(active!==s||s.flushed)return;
    s.flushed=true;
    closeMic(s);
    if(s.failed||!s.count){complete(s);return}
    clearTimeout(s.timeout);
    s.timeout=setTimeout(()=>failed(s),45000);
    pump(s);
  }
  function finish(){
    const s=active;
    if(!s||s.stopping||!s.capture)return;
    s.stopping=true;stop.disabled=true;state.textContent='Transcribing';
    clearInterval(s.timer);
    for(const t of s.stream.getTracks())t.stop();
    s.capture.port.postMessage('flush');
    s.flushTimer=setTimeout(()=>flush(s),350);
  }
  function cancel(){
    if(!active)return;
    clear();hint('Recording discarded.');input.focus({preventScroll:true});
  }
  async function start(){
    if(active||request||loading)return;
    if(!navigator.mediaDevices?.getUserMedia||!window.AudioContext||!window.AudioWorkletNode){
      hint('For recording, open the local assistant link in a recent Edge or Chrome browser.',true);return;
    }
    clear();menu(false);
    const s=active={chunks:[],count:0,results:[],sent:0,bars:Array(40).fill(0)};
    lock(true);
    panel.hidden=false;$('voiceCapture').hidden=false;$('voiceReview').hidden=true;
    state.textContent='Starting mic';clock.textContent='0:00';stop.disabled=true;
    pen.clearRect(0,0,400,56);
    hint('Allow microphone access when asked. Audio stays in this tab.');
    try{
      const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false});
      if(active!==s){stream.getTracks().forEach(t=>t.stop());return}
      s.stream=stream;
      const context=s.context=new AudioContext({sampleRate:16000});
      s.rate=context.sampleRate;
      await context.audioWorklet.addModule('/voice/capture.js');
      if(active!==s)return;
      await context.resume();
      if(active!==s)return;
      s.source=context.createMediaStreamSource(stream);
      s.capture=new AudioWorkletNode(context,'voice-capture',{numberOfInputs:1,numberOfOutputs:1,outputChannelCount:[1],channelCount:1,channelCountMode:'explicit'});
      s.capture.onprocessorerror=()=>{if(active===s){clear();hint('The recording stopped unexpectedly. Please try again.',true)}};
      s.capture.port.onmessage=({data:block})=>{
        if(active!==s||s.flushed)return;
        if(block==='flushed'){flush(s);return}
        const remain=s.rate*maxSeconds-s.count;
        if(remain>0){
          const samples=block.length>remain?block.slice(0,remain):block;
          s.chunks.push(samples);s.count+=samples.length;
          showMeter(s,samples);pump(s);
        }
        if(s.count>=s.rate*maxSeconds)finish();
      };
      s.source.connect(s.capture);s.capture.connect(context.destination);
      const since=performance.now();
      s.timer=setInterval(()=>{
        const delta=Math.floor((performance.now()-since)/1000);
        clock.textContent=Math.floor(delta/60)+':'+String(delta%60).padStart(2,'0');
        if(delta>=maxSeconds)finish();
      },200);
      for(const t of stream.getTracks())t.onended=()=>{if(active===s)finish()};
      stop.disabled=false;state.textContent='Recording';
      hint('English dictation · Up to 2 minutes · Escape to discard');
      words.textContent='Preparing offline transcription…';
      startSpeech(s);
    }catch(err){
      if(active!==s)return;
      clear();
      const message={NotAllowedError:'Microphone blocked. Allow it in the site permissions and press the mic again.',
        NotFoundError:'No microphone found. Connect a microphone and try again.',
        NotReadableError:'Microphone busy or unavailable. Check your input device and try again.'}[err.name];
      hint(message||'Could not start the microphone. Check the input device and browser permissions.',true);
    }
  }
  $('mic').onclick=start;
  stop.onclick=finish;
  $('voiceCancel').onclick=cancel;
  $('voiceDiscard').onclick=()=>{
    if(clip&&input.value===clip.after)input.value=clip.original;
    clear();resize();hint('Recording removed.');input.focus();
  };
  document.addEventListener('keydown',e=>{if(active&&e.key==='Escape'){e.preventDefault();cancel()}});
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&active){if(active.capture)finish();else if(!active.stopping)cancel()}
  });
  window.addEventListener('pagehide',clear);
})();
