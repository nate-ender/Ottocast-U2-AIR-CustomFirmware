#!/usr/bin/env python3
"""Generate the original MD5-wrapped CRC CPIO SWUpdate layout, customer only."""
from pathlib import Path
import argparse,hashlib,re,struct

def cpio_entry(name,data,ino):
    name=name.encode('ascii')+b'\0'
    values=[ino,0o100755,0,0,1,0,len(data),0,0,0,0,len(name),sum(data)&0xffffffff]
    header=b'070702'+b''.join(f'{x:08X}'.encode() for x in values)
    out=header+name
    out+=b'\0'*(-len(out)%4)
    out+=data
    return out+b'\0'*(-len(out)%4)

def pack(customer,version,template):
    if not re.fullmatch(r'\d{1,3}\.\d{1,3}(?:\.\d{1,3})?',version): raise ValueError('invalid version')
    if len(customer)!=0x600000 or customer[:4]!=b'hsqs':raise ValueError('Expected a 6 MiB LY1501 SquashFS customer partition')
    used=struct.unpack_from('<Q',customer,40)[0]
    if not 96<=used<=len(customer): raise ValueError('Invalid SquashFS length')
    descriptor=template.replace('@VERSION@',version).encode()
    assert descriptor.count(b'filename = "customer";')==1
    assert b'filename = "kernel"' not in descriptor
    archive=cpio_entry('sw-description',descriptor,1)+cpio_entry('customer',customer,2)+cpio_entry('TRAILER!!!',b'',3)
    archive+=b'\0'*(-len(archive)%512)
    return hashlib.md5(archive).hexdigest().encode()+b'  update.swu\n'+archive

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--template',type=Path,required=True);p.add_argument('customer',type=Path);p.add_argument('version');p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_bytes(pack(a.customer.read_bytes(),a.version,a.template.read_text()))
    print(f'{a.output}: {a.output.stat().st_size} bytes, SHA256 {hashlib.sha256(a.output.read_bytes()).hexdigest()}')
