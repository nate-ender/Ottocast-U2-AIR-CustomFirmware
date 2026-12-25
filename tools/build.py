#!/usr/bin/env python3
"""Prepare v0.4.1 from a user-supplied, verified OEM update. Never flashes hardware."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from pack_ota import pack

ROOT=Path(__file__).resolve().parents[1]
VERSION='0.4.1'
OTA_SHA='3b7df319d2d781b3f4d58b8d9d511467242cd4e21b3bfd59cac8452e9d20c1d6'
CUSTOMER_SHA='9378c6ef401842ad9e0c08b950028f80e8320a75190acf2bb48a5c218065672d'
MANIFEST_SHA='4f782f9bff65d481f30e95c7ba8deb1748ab9d73c4c56de0689aebaccf7752e4'
PARTITION_SIZE=0x600000
CHANGED={'app/lyLink.sh','app/lyLoadModule.sh','app/lyUpdate.sh'}
EPOCH=1749105289 # Fixed source date for reproducible filesystem metadata.

def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def cpio_members(raw:bytes)->dict[str, bytes]:
    if len(raw)<45 or raw[:45]!=hashlib.md5(raw[45:]).hexdigest().encode()+b'  update.swu\n':raise ValueError('OEM MD5 wrapper mismatch')
    archive=raw[45:];p=0;out={}
    while p+110<=len(archive):
        if archive[p:p+6]!=b'070702':raise ValueError('Not CRC newc CPIO')
        f=[int(archive[p+6+i*8:p+14+i*8],16) for i in range(13)]
        start=p+110;n=f[11];size=f[6]
        if not 1<=n<=256 or start+n>len(archive) or archive[start+n-1]!=0:raise ValueError('Invalid name')
        name=archive[start:start+n-1].decode('ascii')
        pos=(start+n+3)&~3;end=pos+size
        if end>len(archive):raise ValueError('Truncated CPIO member')
        data=archive[pos:end];p=(end+3)&~3
        if (sum(data)&0xffffffff)!=f[12]:raise ValueError('CRC mismatch')
        if name=='TRAILER!!!':
            if size or any(archive[p:]):raise ValueError('Invalid CPIO trailer')
            return out
        if name in out or name not in ('sw-description','customer','kernel'):raise ValueError('Unexpected image member '+name)
        out[name]=data
    raise ValueError('Missing CPIO trailer')

def make_template(desc:bytes)->str:
    if sha(desc)!=MANIFEST_SHA:raise ValueError('Unsupported vendor manifest')
    s=desc.decode('utf-8')
    s,n=re.subn(r'\{\s*filename = "kernel";\s*device = "/dev/by-name/boot";\s*installed-directly = true;\s*\},\s*','',s,count=1)
    if n!=1 or s.count('filename = "customer"')!=1:raise ValueError('Unknown manifest layout')
    return s.rstrip()+'\n\n/* LY1501 bench firmware: @VERSION@ */\n'

def run(args,**kw):return subprocess.run([str(a) for a in args],check=True,**kw)
def regular_files(p):return {str(x.relative_to(p)):x for x in p.rglob('*') if x.is_file() and not x.is_symlink()}
def build(input_path:Path,out:Path):
    for tool in ('unsquashfs','mksquashfs','patch'):
        if not shutil.which(tool):raise RuntimeError('Missing prerequisite: '+tool)
    raw=input_path.read_bytes()
    if sha(raw)!=OTA_SHA:raise ValueError('OEM update SHA-256 does not match supported release; do not build or flash')
    members=cpio_members(raw)
    if set(members)!={'customer','kernel','sw-description'}:raise ValueError('Unexpected OEM package')
    customer=members['customer']
    if sha(customer)!=CUSTOMER_SHA:raise ValueError('Unsupported customer filesystem')
    manifest=make_template(members['sw-description'])
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ly1501-build-') as td:
        td=Path(td);img=td/'customer.squashfs';img.write_bytes(customer)
        stock=td/'stock';tree=td/'tree'
        result=subprocess.run(['unsquashfs','-no-xattrs','-d',str(stock),str(img)],capture_output=True,text=True)
        if result.returncode:
            # Unprivileged extraction cannot create the original /dev/console.
            # Reject any additional extraction failure.
            lines=[l for l in result.stderr.splitlines() if l.strip()]
            if not lines or any('could not create character device' not in l or 'dev/console' not in l for l in lines):
                raise RuntimeError('Extraction failed: '+result.stderr)
        files=regular_files(stock)
        if len(files)!=63 or not CHANGED<=files.keys():raise RuntimeError('Unexpected stock file count')
        # The known source archive has one character-device entry; regenerate it at pack time.
        console=stock/'dev/console'
        if console.exists():console.unlink()
        shutil.copytree(stock,tree,symlinks=True)
        run(['patch','-p1','-F','0','-t','-i',ROOT/'patches/customer.patch'],cwd=tree)
        overlay=regular_files(ROOT/'overlay')
        if len(overlay)!=16 or set(overlay)&set(files):raise RuntimeError('Unexpected overlay')
        for name,p in overlay.items():
            dst=tree/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
        validator=tree/'ota/www/js/lydiag-ota-validator.js'
        text=validator.read_text();token='/* BUILD_TEMPLATE */ null'
        if text.count(token)!=1:raise RuntimeError('Missing validator template token')
        validator.write_text(text.replace(token,json.dumps(manifest)))
        after=regular_files(tree)
        if set(after)!=set(files)|set(overlay):raise RuntimeError('Unexpected output files')
        if {k for k in files if after[k].read_bytes()!=files[k].read_bytes()}!=CHANGED:raise RuntimeError('Unexpected vendor file changes')
        if any((after[k].stat().st_mode&0o777)!=(files[k].stat().st_mode&0o777) for k in files):raise RuntimeError('Stock file mode changed')
        sq=td/'patched.squashfs'
        run(['mksquashfs',tree,sq,'-noappend','-comp','xz','-b','262144','-all-root','-no-xattrs','-all-time',str(EPOCH),'-mkfs-time',str(EPOCH),'-p','dev/console c 600 0 0 5 1','-no-progress','-processors','1'])
        packed=sq.read_bytes()
        if not 0<len(packed)<PARTITION_SIZE:raise RuntimeError('Customer image too large')
        part=packed+b'\xff'*(PARTITION_SIZE-len(packed))
        ota=pack(part,VERSION,manifest)
        # Verify emitted SquashFS by extracting and comparing every regular file.
        verified=td/'verify'
        result=subprocess.run(['unsquashfs','-no-xattrs','-d',str(verified),str(sq)],capture_output=True,text=True)
        if result.returncode and any('could not create character device' not in l or 'dev/console' not in l for l in result.stderr.splitlines() if l.strip()):
            raise RuntimeError('Output extraction failed: '+result.stderr)
        check=regular_files(verified)
        if set(check)!=set(after) or any(check[k].read_bytes()!=after[k].read_bytes() for k in after):raise RuntimeError('Packed filesystem mismatch')
        listing=subprocess.check_output(['unsquashfs','-lln',str(sq)],text=True)
        if not re.search(r'^crw-------\s+0/0\s+5,\s*1.*squashfs-root/dev/console$',listing,re.M):raise RuntimeError('Missing original console device')
        if cpio_members(ota)!={'sw-description':manifest.replace('@VERSION@',VERSION).encode(),'customer':part}:raise RuntimeError('OTA verification failed')
        # Validate before writing outputs. These local outputs contain OEM binaries and must not be published.
        names={'customer-v041.bin':part,'LY1501_OTA_v0.4.1.img':ota}
        for name,blob in names.items():(out/name).write_bytes(blob)
        (out/'SHA256SUMS').write_text(''.join(f'{sha(blob)}  {name}\n' for name,blob in names.items()))
        print('\nBuild verified:\n'+(out/'SHA256SUMS').read_text())
        print('Local-only firmware files:',out.resolve())
        return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stock-ota',type=Path,required=True)
    ap.add_argument('--out',type=Path,default=ROOT/'dist')
    ap.add_argument('--acknowledge-bench',action='store_true',help='Acknowledge that this image exposes an unauthenticated root console')
    a=ap.parse_args()
    if not a.acknowledge_bench:ap.error('This is an isolated-bench build with unauthenticated root commands. Pass --acknowledge-bench only if you understand that risk.')
    try:build(a.stock_ota,a.out)
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as e:
        print('Build stopped:',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
