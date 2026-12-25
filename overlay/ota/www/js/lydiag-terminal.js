'use strict';
const $=id=>document.getElementById(id), api='/cgi-bin/terminal.cgi';
let busy=false, history=[], cursor=0;
function append(s){const o=$('output');o.textContent=(o.textContent+'\n'+s).slice(-90000);o.scrollTop=o.scrollHeight}
async function request(options={},ms=12000){
  const ctrl=new AbortController(),timeout=setTimeout(()=>ctrl.abort(),ms);
  try{
    const r=await fetch(api,{...options,cache:'no-store',signal:ctrl.signal});
    const t=await r.text();
    if(!r.ok)throw Error('HTTP '+r.status);
    if(t.trim().startsWith('<'))throw Error('Received HTML instead of command output. Check firmware version.');
    return t;
  }finally{clearTimeout(timeout)}
}
async function check(){
  if(busy)return;
  $('state').textContent='Checking console…';
  try{const t=await request({},6000); if(!t.startsWith('LY1501 bench console'))throw Error(t.slice(0,300)); $('state').textContent=t.trim().replace(/\n/g,' · ');}
  catch(e){$('state').textContent='Console connection failed: '+e.message;append('Connection error: '+e.message)}
}
async function run(command){
  if(busy)return;
  const cmd=command.trim();
  if(!cmd||/[\r\n]/.test(cmd)||new TextEncoder().encode(cmd).length>1024){$('state').textContent='Enter one command (up to 1024 bytes).';return}
  busy=true;$('run').disabled=true;$('state').textContent='Running…';
  history.push(cmd);if(history.length>40)history.shift();cursor=history.length;append('root@LY1501# '+cmd);
  try{
    const t=await request({method:'POST',headers:{'Content-Type':'application/x-lydiag-command'},body:cmd+'\n'});
    append(t.slice(0,35000));$('state').textContent=t.startsWith('[ERROR]')?'Command refused: '+t.trim():'Command returned';
  }catch(e){append('Connection error: '+e.message);$('state').textContent='Request failed: '+e.message;}
  finally{busy=false;$('run').disabled=false;$('command').focus()}
}
$('form').onsubmit=e=>{e.preventDefault();const cmd=$('command').value;$('command').value='';run(cmd)};
for(const b of document.querySelectorAll('[data-cmd]'))b.onclick=()=>run(b.dataset.cmd);
$('clear').onclick=()=>{$('output').textContent='Output cleared.'};$('retry').onclick=check;
$('command').onkeydown=e=>{if(e.key==='ArrowUp'){e.preventDefault();cursor=Math.max(0,cursor-1);$('command').value=history[cursor]||''}else if(e.key==='ArrowDown'){e.preventDefault();cursor=Math.min(history.length,cursor+1);$('command').value=history[cursor]||''}};
check();
