'use strict';
const $=id=>document.getElementById(id);
let selected=null,busy=false,checking=false,seq=0,baseline=null,watch=null,pollTimer=null;
function log(s){const e=$('log');e.textContent=(e.textContent+'\n'+new Date().toLocaleTimeString()+' · '+s).slice(-15000);e.scrollTop=e.scrollHeight}
function state(s){$('phase').textContent=s}
function buttons(){$('file').disabled=busy;$('confirm').disabled=busy;$('upload').disabled=busy||checking||!selected||!$('confirm').checked}
async function jsonGet(url,ms=5000){const c=new AbortController(),t=setTimeout(()=>c.abort(),ms);try{const r=await fetch(url,{cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);return await r.json()}finally{clearTimeout(t)}}
function loadWatch(){try{return JSON.parse(sessionStorage.getItem('ly1501-ota-watch')||'null')}catch(e){return null}}
function saveWatch(){try{if(watch)sessionStorage.setItem('ly1501-ota-watch',JSON.stringify(watch));else sessionStorage.removeItem('ly1501-ota-watch')}catch(e){}}
function finish(msg){state(msg);log(msg);busy=false;watch=null;saveWatch();buttons();clearTimeout(pollTimer)}
async function poll(){
  clearTimeout(pollTimer);
  let d=null,h=null;
  try{d=await jsonGet('/cgi-bin/diag.cgi');$('firmware').textContent=d.firmware+' · uptime '+Math.round(d.uptime)+' s'}catch(e){$('firmware').textContent='Custom firmware API unavailable'}
  try{h=await jsonGet('/cgi-bin/index.cgi?id=host')}catch(e){}
  if(!watch){if(h){state('OEM updater state: '+h.update);baseline=d;log('Device state '+h.update)}return}
  const elapsed=(Date.now()-watch.start)/1000;
  if(d&&d.firmware==='LY1501 Diagnostics '+watch.version&&Number.isFinite(d.uptime)&&(
      (watch.previous&&watch.previous.firmware!==d.firmware)||
      (watch.previous&&d.uptime<watch.previous.uptime+elapsed-8&&d.uptime<elapsed+15))){
    $('progress').value=100;finish('Verified running v'+watch.version+' after restart.');return;
  }
  if(h&&Number(h.update)===4){finish('OEM updater reported failure (state 4). Check device status before retrying.');return}
  let status=h?({0:'Waiting for updater / normal mode',1:'OEM updater validating package',2:'OEM updater applying firmware',3:'OEM updater reports update complete. Reconnect or power-cycle only if status 3 persists.',5:'OEM updater changing mode'}[h.update]||'OEM updater state '+h.update):'Waiting for adapter to reconnect; keep power connected';
  if(status!==watch.last){watch.last=status;saveWatch();log(status)}
  state(status);
  if(elapsed>480){finish('Monitoring timed out. Installation is not verified. Check the adapter; do not automatically retry.');return}
  pollTimer=setTimeout(poll,4000);
}
$('file').onchange=async()=>{
  const id=++seq; selected=null; checking=true; $('confirm').checked=false;buttons();
  const f=$('file').files[0];
  if(!f){checking=false;$('validation').textContent='No firmware selected.';buttons();return}
  $('validation').textContent='Checking package…';
  try{
    if(f.size<0x600000||f.size>0x610000)throw Error('Choose a customer-only OTA .img.');
    const info=inspectOTA(await f.arrayBuffer());if(id!==seq)return;
    selected={file:f,...info};$('validation').textContent='Valid package: v'+info.version+' · '+(info.bytes/1048576).toFixed(2)+' MiB · MD5 '+info.md5;
  }catch(e){if(id===seq)$('validation').textContent='Rejected: '+e.message}
  finally{if(id===seq){checking=false;buttons()}}
};
$('confirm').onchange=buttons;
$('status').onclick=()=>{if(busy&&!watch)return;poll()};
$('upload').onclick=async()=>{
  if(busy||!selected||!$('confirm').checked)return;
  busy=true;buttons();state('Checking updater state…');
  try{
    const h=await jsonGet('/cgi-bin/index.cgi?id=host');if(Number(h.update)!==0)throw Error('Updater is not idle: '+h.update);
    try{baseline=await jsonGet('/cgi-bin/diag.cgi')}catch(e){}
  }catch(e){busy=false;buttons();state('Preflight failed: '+e.message);log('No upload started.');return}
  watch={version:selected.version,start:Date.now(),previous:baseline,last:''};saveWatch();state('Uploading…');log('Sending v'+watch.version+' to original updater.');
  const x=new XMLHttpRequest(),fd=new FormData();
  fd.append('file',selected.file,'update.img');
  x.upload.onprogress=e=>{if(e.lengthComputable){$('progress').value=100*e.loaded/e.total;state('Uploading '+Math.floor(100*e.loaded/e.total)+'%')}}
  x.onload=()=>{try{const r=JSON.parse(x.responseText);if(x.status!==200||Number(r.code)!==0)throw Error('HTTP '+x.status+' '+(r.msg||''));log('Upload accepted. Waiting for native updater.')}catch(e){log('Upload response not confirmed: '+e.message+'. Monitoring instead of retrying.')}poll()};
  x.onerror=x.ontimeout=()=>{log('Upload connection lost; checking update status before any retry.');poll()};
  x.open('POST','/cgi-bin/index.cgi?id=upload');x.timeout=180000;x.send(fd);
};
watch=loadWatch();if(watch&&Date.now()-watch.start<480000){busy=true;log('Resuming update monitoring.')}else{watch=null;saveWatch()}buttons();poll();
