#!/usr/bin/env python3
"""Read-only sanity check for two independently acquired LY1501 SPI dumps."""
import argparse, hashlib, sys
from pathlib import Path
from build import CUSTOMER_SHA, PARTITION_SIZE
OFFSET=0x6e0000
def h(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path);p.add_argument('second',type=Path)
    p.add_argument('--extract-customer',type=Path,help='Optional local recovery copy; do not publish')
    a=p.parse_args()
    x=a.first.read_bytes();y=a.second.read_bytes()
    if len(x)!=0x1000000 or x!=y:raise ValueError('Expected two identical 16 MiB SPI reads')
    c=x[OFFSET:OFFSET+PARTITION_SIZE]
    if c[:4]!=b'hsqs':raise ValueError('Expected SquashFS customer at 0x6e0000')
    used=int.from_bytes(c[40:48],'little')
    if used!=5412716 or h(c[:used])!=CUSTOMER_SHA:raise ValueError('The customer image is not the supported pristine OEM release')
    print('Two 16 MiB dumps match. Expected stock customer image at 0x6e0000 confirmed.')
    print('Full dump SHA256 (keep private):',h(x))
    print('Customer partition SHA256:',h(c))
    if a.extract_customer:
        with a.extract_customer.open('xb') as f:f.write(c)
        print('Wrote recovery partition:',a.extract_customer)
    print('This is an image-layout sanity check, not proof of hardware or flash compatibility. Keep the full dumps private.')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as e:print('Backup check stopped:',e,file=sys.stderr);raise SystemExit(1)
