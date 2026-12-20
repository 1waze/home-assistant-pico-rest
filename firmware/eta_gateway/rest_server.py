import asyncio,json,gc,ota_manager as ota
class REST:
    def __init__(self,routes,token,capture,monitor): self.routes=routes; self.active=0; self.token=token; self.busy=False; self.capture=capture; self.session=None; self.monitor=monitor
    def stream(self,path,h,b):
        import os,hashlib,binascii
        s=ota.state()
        if s['trial'] or s['pending'] or ota.running!=s['active']: raise ValueError('slot not stable')
        slot=next(x for x in ('slot_a','slot_b','slot_c') if x not in (s['active'],s['previous']))
        root='/'+slot+'/'
        if path.endswith('/begin'):
            self.session=None
            m=json.loads(b)
            if set(m)!=set(ota.FILES): raise ValueError('file set')
            for v in m.values():
                if not 0<v['size']<=24576 or len(v['sha256'])!=64: raise ValueError('manifest')
            try: os.mkdir(root[:-1])
            except OSError: pass
            for name in ota.FILES:
                with open(root+name,'wb'): pass
            self.session=(slot,m); return {'slot':slot}
        if path.endswith('/abort'):
            self.session=None; return {'aborted':True}
        if not self.session or self.session[0]!=slot: raise ValueError('no session')
        m=self.session[1]
        if path.endswith('/block'):
            name=h.get(b'x-file',b'').decode(); offset=int(h.get(b'x-offset',b'-1'))
            if name not in m or not b: raise ValueError('block')
            size=os.stat(root+name)[6]
            if size!=offset or offset+len(b)>m[name]['size']:
                raise ValueError('%s offset=%d size=%d block=%d total=%d'%(name,offset,size,len(b),m[name]['size']))
            with open(root+name,'r+b') as f:
                f.seek(offset)
                if f.write(b)!=len(b): raise ValueError('short write: '+name)
            return {'offset':offset+len(b)}
        if path.endswith('/finish'):
            for name in ota.FILES:
                sha=hashlib.sha256(); size=0
                with open(root+name,'rb') as f:
                    while True:
                        chunk=f.read(1024)
                        if not chunk: break
                        sha.update(chunk); size+=len(chunk)
                if size!=m[name]['size'] or binascii.hexlify(sha.digest()).decode()!=m[name]['sha256']: raise ValueError('hash or size: '+name)
            os.sync(); s['pending']=slot; ota.save(s); self.session=None
            return {'staged':slot,'reboot_required':True}
        raise ValueError('unknown stream operation')
    async def handle(self,r,w):
        self.active+=1; locked=False; reset=False
        try:
            line=await asyncio.wait_for(r.readline(),3); parts=line.split(); total=len(line); headers={}
            if len(parts)!=3: return
            for _ in range(32):
                line=await asyncio.wait_for(r.readline(),3); total+=len(line)
                if total>4096: return
                if line in (b'\r\n',b'\n'): break
                if b':' not in line: return
                k,v=line.split(b':',1); headers[k.lower()]=v.strip()
            else: return
            path=parts[1].decode().split('?')[0]; code='200 OK'
            if parts[0]==b'GET' and path=='/api/capture/data':
                try:
                    query=parts[1].decode().partition('?')[2]; after=int(query[6:]) if query.startswith('after=') else self.capture.first
                    obj=self.capture.data(after)
                except Exception as e: code='400 Bad Request'; obj={'error':str(e)}
            elif parts[0]==b'GET' and path in self.routes: obj=self.routes[path]()
            elif parts[0]!=b'POST': code='404 Not Found'; obj={'error':'not found'}
            elif headers.get(b'authorization')!=('Bearer '+self.token).encode(): code='401 Unauthorized'; obj={'error':'unauthorized'}
            elif self.busy: code='409 Conflict'; obj={'error':'busy'}
            else:
                self.busy=True; locked=True
                try:
                    if path=='/api/explore/start':
                        if self.session or ota.state()['trial'] or ota.state()['pending']: raise ValueError('OTA busy')
                        n=int(headers.get(b'content-length',b'0'))
                        if not 0<n<=512: raise ValueError('length')
                        obj=self.monitor.explore_start(json.loads(await asyncio.wait_for(r.readexactly(n),3)))
                    elif path=='/api/explore/stop': obj=self.monitor.explore_end()
                    elif (self.monitor.explore or self.monitor.explore_request) and (path.startswith('/api/update') or path.startswith('/api/capture') or path=='/api/rollback'): raise ValueError('exploration active')
                    elif path.startswith('/api/update/stream/'):
                        n=int(headers.get(b'content-length',b'0'))
                        if not 0<=n<=2048: raise ValueError('block length')
                        b=await asyncio.wait_for(r.readexactly(n),5) if n else b''
                        obj=self.stream(path,headers,b)
                    elif path=='/api/update':
                        if self.session: raise ValueError('stream active')
                        n=int(headers.get(b'content-length',b'0'))
                        if not 0<n<=48000: raise ValueError('invalid length')
                        gc.collect(); body=await asyncio.wait_for(r.readexactly(n),30); gc.collect(); obj=ota.stage(body); del body; gc.collect()
                    elif path=='/api/capture/start':
                        n=int(headers.get(b'content-length',b'0'))
                        if not 0<n<=512: raise ValueError('invalid length')
                        body=json.loads(await asyncio.wait_for(r.readexactly(n),3)); obj=self.capture.start(body.get('mode','active'),body.get('duration_s',60))
                    elif path=='/api/capture/stop': obj=self.capture.stop()
                    elif path=='/api/capture/clear': obj=self.capture.clear()
                    elif path=='/api/reboot': obj={'reboot':True}; reset=True
                    elif path=='/api/rollback': self.session=None; obj=ota.rollback(); reset=True
                    elif path=='/api/update/confirm':
                        obj=ota.confirm()
                        if not obj.get('confirmed'): obj['error']='No active trial or confirmation rejected'; code='409 Conflict'
                    else: code='404 Not Found'; obj={'error':'not found'}
                except Exception as e: code='400 Bad Request'; obj={'error':str(e)}
            body=json.dumps(obj).encode(); w.write(('HTTP/1.1 %s\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(code,len(body))).encode()+body); await asyncio.wait_for(w.drain(),3)
        except Exception as e: print('HTTP:',e)
        finally:
            if locked: self.busy=False
            self.active-=1; w.close()
            try: await asyncio.wait_for(w.wait_closed(),3)
            except Exception: pass
            if reset: asyncio.create_task(ota.reboot())
