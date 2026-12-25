import json, pathlib, subprocess, re
P=pathlib.Path(__file__).resolve().parents[1]
parser=P/'overlay/app/lydiag-call.awk'
log='''01-01 00:00:45.100 812 812 D linkapp : AudioPlayerCreate sampleRate: 16000 , sampleSize: 16,channels 1,audioType : 8 , hasInput 1
01-01 00:00:45.101 812 812 D linkapp : phone call rate=16000, sz=16
01-01 00:00:45.102 812 812 D linkapp : ReceiveModesChanged screen= 1,mainaudio=2,phonecall=1,speechentity=0,speechmode=0,turnByTurn=0
01-01 00:00:45.103 812 812 D linkapp : AudioPlayerCreate sampleRate: 48000 , sampleSize: 24,channels 2,audioType : 1 , hasInput 0
01-01 00:00:45.104 812 812 D other : Warn: bufferMs current(10) < needed(20)
01-01 00:00:45.105 812 812 D other : Get 'bufferMs' value(43ms)
01-01 00:00:45.106 812 812 D other : caller ID private-test-value
'''
def run(s): return json.loads(subprocess.check_output(['awk','-f',str(parser)],input=s,text=True))
d=run(log); assert d['log_lines']==7 and d['telephony_records']==2 and d['general_buffer_warning_lines']==1 and d['general_buffer_info_lines']==1,d
assert d['events']==[{'time':'00:00:45.100','event':'telephony_stream','rate_hz':16000,'sample_size':16,'channels':1,'audio_type':8,'has_input':1},{'time':'00:00:45.101','event':'call_format','rate_hz':16000,'sample_size':16},{'time':'00:00:45.102','event':'phonecall_mode','mode_value':1}],d
assert 'private-test-value' not in json.dumps(d)
assert len(run(log*20)['events'])==24
assert run('')['events']==[]
# Malformed/partial lines can't leak free text or fabricate format fields.
assert run('phone call rate=bogus, sz=16')['events'][0]['rate_hz'] is None
js=re.search(r'<script>(.*?)</script>',(P/'overlay/ota/www/diag.html').read_text(),re.S).group(1)
link='\n'.join(l[1:] for l in (P/'patches/customer.patch').read_text().splitlines() if l.startswith('+') and not l.startswith('+++')); assert link.index('wifi_parallel_enabled')<link.index('while [ ! -f "$myFile" ]'); assert link.index('rcp_wait_timeout')<link.index('lydiag_mark linkapp_launch'); assert 'lydiag_parallel_wifi' in link and 'WIFI_MODULE" = 8821cs' in link
print('PASS: telephony numeric parser, no unrelated music format or private log text, bounded event history, invalid/missing fields, warning counts, startup gate structure.')
