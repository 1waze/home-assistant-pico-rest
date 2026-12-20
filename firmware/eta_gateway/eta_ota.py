import argparse,base64,hashlib,json,time,getpass,urllib.request,urllib.error,sys
p=argparse.ArgumentParser(); p.add_argument('bundle'); p.add_argument('--host',required=True); p.add_argument('--version',required=True); p.add_argument('--legacy',action='store_true'); a=p.parse_args()
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
url='http://'+a.host+'/api/'; token=getpass.getpass('OTA-Token: ')
def call(path,data=None,headers=None):
 h={'Authorization':'Bearer '+token}; h.update(headers or {})
 try:
  with urllib.request.urlopen(urllib.request.Request(url+path,data=data,headers=h),timeout=10) as r: return json.load(r)
 except urllib.error.HTTPError as e: raise RuntimeError(f'HTTP {e.code}: {e.read().decode(errors="replace")}') from e
def wait():
 time.sleep(5)
 for _ in range(10):
  try: return call('info')
  except Exception: time.sleep(1)
 raise RuntimeError('Gateway nicht erreichbar')
def reboot():
 try: call('reboot',b'')
 except (OSError,ValueError) as e: print('Reboot-Antwort:',e)
 return wait()
def main():
 blob=open(a.bundle,'rb').read(); bundle=json.loads(blob); files={k:base64.b64decode(v['data'],validate=True) for k,v in bundle.items()}
 if set(files)!={'app.py','eta_monitor.py','eta_protocol.py','rest_server.py'}: raise RuntimeError('Dateiliste')
 for k,b in files.items():
  if hashlib.sha256(b).hexdigest()!=bundle[k]['sha256']: raise RuntimeError('Hash '+k)
  compile(b,k,'exec')
 s=call('update/status'); print('Ausgang:',s)
 if s['trial'] or s['pending'] or s['active']!=s['running']: raise RuntimeError('OTA nicht stabil')
 old=s['active']; info=reboot(); print('Neustart:',info['version'])
 if a.legacy: result=call('update',blob,{'Content-Type':'application/json'})
 else:
  if 'ota_stream' not in info['capabilities']: raise RuntimeError('Streaming nicht verfuegbar')
  m={k:{'size':len(b),'sha256':bundle[k]['sha256']} for k,b in files.items()}
  call('update/stream/begin',json.dumps(m).encode())
  for k,b in files.items():
   for off in range(0,len(b),2048):
    chunk=b[off:off+2048]; r=call('update/stream/block',chunk,{'X-File':k,'X-Offset':str(off)})
    if r['offset']!=off+len(chunk): raise RuntimeError('Offset')
   print('Uebertragen:',k,len(b))
  result=call('update/stream/finish',b'')
 print('Upload:',result); s=call('update/status'); slot=s['pending']
 if not slot or slot==old or s['trial']: raise RuntimeError('Pending ungueltig')
 info=reboot(); s=call('update/status'); print('Trial:',s)
 if info['version']!=a.version or not info['read_only'] or not s['trial'] or s['running']!=slot: raise RuntimeError('Trial-Pruefung fehlgeschlagen; nicht bestaetigt')
 for _ in range(4):
  st=call('status'); d=call('diagnostics')
  if st['eta_connected'] and st['ethernet_connected'] and not d['parser_errors'] and not d['bad_md']: break
  time.sleep(2)
 else: raise RuntimeError('Kommunikationspruefung fehlgeschlagen; nicht bestaetigt')
 if not call('update/confirm',b'').get('confirmed'): raise RuntimeError('Bestaetigung fehlgeschlagen')
 s=call('update/status'); print('Endstatus:',s)
 if s['active']!=slot or s['running']!=slot or s['trial'] or s['pending']: raise RuntimeError('Endstatus ungueltig')
 print('Update erfolgreich:',a.version)
try: main()
except Exception as e: print('ABBRUCH:',e,file=sys.stderr); sys.exit(1)
