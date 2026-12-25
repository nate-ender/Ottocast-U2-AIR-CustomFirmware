/* Portable MD5 and CRC CPIO parser; HTTP is not a secure context. MD5 here is
   only the original package corruption check, not a signature or trust check. */
'use strict';
const OTA_TEMPLATE=/* BUILD_TEMPLATE */ null;
function md5(bytes){
  const n=bytes.length, padded=(n+9+63)&~63;
  const data=new Uint8Array(padded);data.set(bytes);data[n]=128;
  const view=new DataView(data.buffer);view.setUint32(padded-8,(n*8)>>>0,true);view.setUint32(padded-4,Math.floor(n/0x20000000),true);
  const K=Array.from({length:64},(_,i)=>Math.floor(Math.abs(Math.sin(i+1))*4294967296)>>>0),S=[7,12,17,22,5,9,14,20,4,11,16,23,6,10,15,21];
  let a0=0x67452301,b0=0xefcdab89,c0=0x98badcfe,d0=0x10325476,x=new Uint32Array(16);
  for(let p=0;p<padded;p+=64){
    for(let i=0;i<16;i++)x[i]=view.getUint32(p+4*i,true);
    let a=a0,b=b0,c=c0,d=d0;
    for(let i=0;i<64;i++){
      let f,g;
      if(i<16){f=(b&c)|(~b&d);g=i}
      else if(i<32){f=(d&b)|(~d&c);g=(5*i+1)%16}
      else if(i<48){f=b^c^d;g=(3*i+5)%16}
      else{f=c^(b|~d);g=(7*i)%16}
      const j=S[(i>>4)*4+(i&3)],z=(a+f+K[i]+x[g])|0;
      a=d;d=c;c=b;b=(b+((z<<j)|(z>>>(32-j))))|0;
    }
    a0=(a0+a)|0;b0=(b0+b)|0;c0=(c0+c)|0;d0=(d0+d)|0;
  }
  return [a0,b0,c0,d0].map(v=>[0,8,16,24].map(i=>((v>>>i)&255).toString(16).padStart(2,'0')).join('')).join('');
}
function inspectOTA(input){
  const a=input instanceof Uint8Array?input:new Uint8Array(input);
  const fail=s=>{throw Error(s)},ascii=x=>String.fromCharCode(...x),align=x=>(x+3)&~3;
  if(a.length<0x600000||a.length>0x600000+65536)fail('Wrong image size; use a customer-only LY1501 bench .img, not a full dump or ZIP.');
  const h=ascii(a.subarray(0,45));
  if(!/^[0-9a-f]{32}  update\.swu\n$/.test(h))fail('Invalid OEM update header.');
  const c=a.subarray(45);if(md5(c)!==h.slice(0,32))fail('Package MD5 mismatch.');
  let pos=0,names=[],descriptor='',customer=null;
  while(pos+110<=c.length){
    if(ascii(c.subarray(pos,pos+6))!=='070702')fail('Invalid CRC CPIO header.');
    const fields=[];
    for(let i=0;i<13;i++){const f=ascii(c.subarray(pos+6+i*8,pos+14+i*8));if(!/^[0-9a-fA-F]{8}$/.test(f))fail('Bad CPIO field.');fields.push(parseInt(f,16))}
    const size=fields[6],len=fields[11],start=pos+110;
    if(len<1||len>64||start+len>c.length||c[start+len-1]!==0)fail('Bad archive member name.');
    const name=ascii(c.subarray(start,start+len-1)),dataStart=align(start+len),dataEnd=dataStart+size;
    if(dataEnd>c.length)fail('Truncated firmware member.');
    const data=c.subarray(dataStart,dataEnd);let crc=0;for(let i=0;i<data.length;i++)crc=(crc+data[i])>>>0;
    if(crc!==fields[12])fail('Member checksum failed: '+name);
    pos=align(dataEnd);names.push(name);
    if(name==='sw-description'&&names.length===1){if(size>8192)fail('Manifest is too large.');descriptor=ascii(data)}
    else if(name==='customer'&&names.length===2){if(size!==0x600000||ascii(data.subarray(0,4))!=='hsqs')fail('Invalid customer partition.');customer=data}
    else if(name==='TRAILER!!!'&&names.length===3&&size===0){break}
    else fail('Unexpected member: '+name+'. Only customer partition allowed.');
  }
  if(names.join(',')!=='sw-description,customer,TRAILER!!!'||!customer)fail('Incomplete archive.');
  for(let i=pos;i<c.length;i++)if(c[i]!==0)fail('Archive has unexpected trailing data.');
  const match=descriptor.match(/\/\* LY1501 bench firmware: (\d{1,3}\.\d{1,3}(?:\.\d{1,3})?) \*\/\n$/);
  if(!match||descriptor.replace(match[0],'/* LY1501 bench firmware: @VERSION@ */\n')!==OTA_TEMPLATE)fail('Unsupported project or manifest. No upload performed.');
  return {version:match[1],bytes:a.length,md5:h.slice(0,32)};
}
if(typeof module!=='undefined'&&module.exports)module.exports={md5,inspectOTA};
