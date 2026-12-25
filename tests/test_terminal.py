import pathlib,tempfile,subprocess,os,re
P=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(dir=P) as td:
    t=pathlib.Path(td);(t/'tmp/lydiag').mkdir(parents=True)
    s=(P/'overlay/app/lydiag-terminal').read_text().replace('/tmp/lydiag',str(t/'tmp/lydiag')).replace('/mnt/customer/app/lydiag-peer.sh',str(P/'overlay/app/lydiag-peer.sh'))
    # Only ordinary read/printf commands, never live device mutations.
    script=t/'terminal'; script.write_text(s); script.chmod(0o755)
    route=t/'diag.cgi';route.write_text((P/'overlay/ota/www/cgi-bin/diag.cgi').read_text().replace('/mnt/customer/app/lydiag-terminal',str(script)))
    def req(body=None,addr='192.168.1.102',ct='application/x-lydiag-command',length=None):
        b=b'' if body is None else body.encode()
        out=subprocess.check_output(['sh',str(route)],input=b,env={**os.environ,'REMOTE_ADDR':addr,'REQUEST_METHOD':'GET' if body is None else 'POST','QUERY_STRING':'terminal=1','CONTENT_TYPE':ct,'CONTENT_LENGTH':str(len(b)) if length is None else length},timeout=15)
        h,d=out.split(b'\r\n\r\n',1);assert h.startswith(b'Content-Type: text/plain'),h
        return d.decode()
    assert 'LY1501 bench console v0.4.1' in req()
    for addr in ['','192.168.1.102','::ffff:c0a8:166','::FFFF:C0A8:0166','::ffff:192.168.1.102']:
        assert 'keyless-ok' in req("printf keyless-ok\n",addr=addr)
    assert 'fixture command; quoted' in req("printf '%s' 'fixture command; quoted'\n")
    assert 'keyless-ok' in req('printf keyless-ok\n',addr='192.168.68.1')
    assert 'keyless-ok' in req('printf keyless-ok\n',addr='[::ffff:192.168.1.102]:50922')
    assert 'content type' in req('printf bad\n',ct='text/plain')
    assert 'One command' in req('printf bad\nps\n')
    assert 'Invalid command length' in req('printf bad\n',length='invalid')
    assert 'must end' in req('printf bad')
    assert 'Control characters' in req('printf bad\r\n')
    assert 'exit 7' in req('exit 7\n')
    assert len(req('yes x | head -c 40000\n'))<33000
    direct=t/'terminal.cgi'
    direct.write_text((P/'overlay/ota/www/cgi-bin/terminal.cgi').read_text().replace('/mnt/customer/app/lydiag-terminal',str(script)))
    b=b'printf direct-ok\n'
    raw=subprocess.check_output(['sh',str(direct)],input=b,env={**os.environ,'REQUEST_METHOD':'POST','REMOTE_ADDR':'unrecognised','CONTENT_TYPE':'application/x-lydiag-command','CONTENT_LENGTH':str(len(b))})
    assert b'direct-ok' in raw
    assert not (t/'tmp/lydiag/terminal.lock').exists()
assert not (P/'overlay/app/lydiag-terminal-admin').exists()
assert 'lydiag-terminal.sha256' in (P/'overlay/app/lydiag-common.sh').read_text()
print('PASS: common CGI route, keyless shell, absent/mapped peer formats, unrecognised peers accepted, strict POST body, content-type, output cap, exit status, old key cleanup.')
