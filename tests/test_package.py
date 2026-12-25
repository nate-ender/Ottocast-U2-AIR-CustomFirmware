"""Synthetic fixtures only. No vendor firmware needed; do not flash the fixtures."""
import hashlib, json, pathlib, subprocess, sys, tempfile
P=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'tools'))
from build import cpio_members
from pack_ota import pack
template='software = { magic = "0xAA55A55A"; ly_project_name = "ly1501"; filename = "customer"; };\n/* LY1501 bench firmware: @VERSION@ */\n'
part=bytearray(b'\xff'*0x600000);part[:4]=b'hsqs';part[40:48]=(96).to_bytes(8,'little')
blob=pack(bytes(part),'0.4.1',template)
assert cpio_members(blob)=={'sw-description':template.replace('@VERSION@','0.4.1').encode(),'customer':bytes(part)}
broken=bytearray(blob);broken[-2000]^=1
try:cpio_members(bytes(broken))
except ValueError:pass
else:raise AssertionError('accepted corrupted image')
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);(d/'fixture.img').write_bytes(blob)
    s=(P/'overlay/ota/www/js/lydiag-ota-validator.js').read_text().replace('/* BUILD_TEMPLATE */ null',json.dumps(template))
    (d/'validator.js').write_text(s)
    subprocess.run(['node','-e',r"""
const assert=require('assert'),fs=require('fs'),crypto=require('crypto');
const {md5,inspectOTA}=require(process.argv[1]);
const f=fs.readFileSync(process.argv[2]);
assert.equal(inspectOTA(f).version,'0.4.1');
assert.equal(md5(Buffer.from('abc')),crypto.createHash('md5').update('abc').digest('hex'));
const bad=Buffer.from(f);bad[bad.length-2000]^=1;
assert.throws(()=>inspectOTA(bad),/MD5 mismatch/);
bad.write(crypto.createHash('md5').update(bad.subarray(45)).digest('hex'),0,'ascii');
assert.throws(()=>inspectOTA(bad),/checksum|header|trailing/);
console.log('PASS: browser package validator using synthetic fixture');
""",str(d/'validator.js'),str(d/'fixture.img')],check=True)
print('PASS: CRC CPIO packaging/parser roundtrip and corruption rejection')
