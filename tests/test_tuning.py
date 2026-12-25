import json, pathlib,tempfile,subprocess,os,re
P=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(dir=P) as td:
    t=pathlib.Path(td)
    for d in ['mnt/UDISK','tmp/lydiag','proc','sys/class/udc/g1','bin']:(t/d).mkdir(parents=True)
    (t/'proc/mounts').write_text(f'/dev/mtdblock7 {t}/mnt/UDISK jffs2 rw 0 0\n')
    (t/'tmp/lydiag/boot.tsv').write_text('4.01\twifi_legacy_enabled\n4.02\trcp_wait_stock\n14.73\trcp_wait_timeout\n')
    (t/'sys/class/udc/g1/state').write_text('configured\n')
    sync=t/'bin/sync';sync.write_text('#!/bin/sh\nexit 0\n');sync.chmod(0o755)
    s=(P/'overlay/app/lydiag-tuning').read_text().replace('/mnt/customer/app/lydiag-peer.sh',str(P/'overlay/app/lydiag-peer.sh')).replace('/mnt/UDISK',str(t/'mnt/UDISK')).replace('/tmp/lydiag',str(t/'tmp/lydiag')).replace('/tmp/lyrcpok',str(t/'tmp/lyrcpok')).replace('/proc/mounts',str(t/'proc/mounts')).replace('/sys/class/udc',str(t/'sys/class/udc'))
    s=re.sub(r'^PATH=.*$',f'PATH={t}/bin:/usr/bin:/bin:/usr/sbin:/sbin',s,flags=re.M); script=t/'cgi';script.write_text(s)
    def req(body=None,addr='192.168.1.102',ctype='application/json'):
        b='' if body is None else body+'\n';e={**os.environ,'REMOTE_ADDR':addr,'REQUEST_METHOD':'GET' if body is None else 'POST','CONTENT_TYPE':ctype,'CONTENT_LENGTH':str(len(b.encode()))}
        raw=subprocess.check_output(['sh',str(script)],input=b.encode(),env=e); h,v=raw.split(b'\r\n\r\n',1);return h.decode(),json.loads(v)
    h,d=req(); assert h.startswith('Content-Type: application/json'); assert {k:v for k,v in d.items() if k not in ('write_allowed','peer_format','peer')}=={'ok':True,'next_startup':'legacy','next_wait':'stock','current_startup':'legacy','current_wait':'stock','rcp_ready_marker':False,'usb_state':'configured'},d
    for addr in ['','192.168.1.102','::FFFF:C0A8:166','::ffff:192.168.1.102','::ffff:c0a8:166','::ffff:c0a8:0166','0:0:0:0:0:ffff:c0a8:166']:
        assert req(addr=addr)[1]['write_allowed'],addr
    for addr in ['192.168.68.3','::ffff:c0a8:266','192.168.1.999','192.168.1.102:50','[::ffff:192.168.1.102]:50922','unknown-peer','fe80::ad1%wlan0']:
        h,d=req(addr=addr); assert h.startswith('Content-Type: application/json') and d['ok'] and d['write_allowed'],(addr,d)
        h,d=req('{"startup":"parallel"}',addr=addr); assert h.startswith('Content-Type: application/json') and d['ok'],(addr,d)
    assert req('{"startup":"parallel"}',addr="")[1]['next_startup']=='parallel'
    assert req('{"wait":"5"}')[1]['next_wait']=='5'
    assert req('{"wait":"3"}')[1]['next_wait']=='3'
    assert req('{"wait":"0"}')[1]['ok'] is False
    assert req('{"wait":"3"};touch /tmp/evil')[1]['ok'] is False
    assert req('{"command":"reboot"}')[1]['ok'] is False
    assert req('{"startup":"legacy"}',addr='192.168.68.3')[1]['ok'] is True
    assert req('{"startup":"legacy"}',ctype='text/plain')[1]['ok'] is False
    assert req('{"reset":"1"}')[1]['next_wait']=='stock' and req()[1]['next_startup']=='legacy'
    (t/'tmp/lyrcpok').touch();assert req()[1]['rcp_ready_marker'] is True
    (t/'proc/mounts').write_text('');assert req('{"startup":"parallel"}',addr="")[1]['ok'] is False
    (t/'mnt/UDISK/lydiag_rcp_wait').write_text('malicious\n');assert req()[1]['next_wait']=='stock'
    script.chmod(0o755)
    route=t/'diag.cgi'
    route.write_text((P/'overlay/ota/www/cgi-bin/diag.cgi').read_text().replace('/mnt/customer/app/lydiag-tuning',str(script)))
    raw=subprocess.check_output(['sh',str(route)],env={**os.environ,'REQUEST_METHOD':'GET','QUERY_STRING':'startup=1','REMOTE_ADDR':'::ffff:c0a8:166'})
    assert raw.startswith(b'Content-Type: application/json') and json.loads(raw.split(b'\r\n\r\n',1)[1])['write_allowed']
    direct=t/'tuning.cgi'
    direct.write_text((P/'overlay/ota/www/cgi-bin/tuning.cgi').read_text().replace('/mnt/customer/app/lydiag-tuning',str(script)))
    result=subprocess.check_output(['sh',str(direct)],env={**os.environ,'REQUEST_METHOD':'GET','REMOTE_ADDR':'[::ffff:192.168.1.102]:50922'})
    d=json.loads(result.split(b'\r\n\r\n',1)[1])
    assert d['peer'] is None and d['peer_format']=='other' and d['write_allowed'] is True,d
    print('PASS: startup tuning readback, exact allowed values, reset, unrecognised peers allowed by bench policy, JSON-only, invalid/malicious inputs, no arbitrary command, missing UDISK, safe invalid config fallback.')
# Check legacy startup default and limits remain exact.
link=(P/'patches/customer.patch').read_text();assert 'lydiag_wait_limit=20' in link and '3) lydiag_wait_limit=5' in link and '5) lydiag_wait_limit=9' in link and 'trial -le $lydiag_wait_limit' in link
print('PASS: stock wait unchanged by default; 3s/5s cap selected only by validated next-boot setting.')
