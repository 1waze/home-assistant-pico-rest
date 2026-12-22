def frame(service, payload=b''):
    return b'{' + service + bytes((len(payload), sum(payload)&255)) + payload + b'}'

def request(node, indices, interval):
    p=bytearray([interval])
    for i in indices:
        p.extend((node,i>>8,i&255))
    return frame(b'MC',p)

class Parser:
    def __init__(self):
        self.buf=bytearray(); self.errors=0
    def feed(self,data):
        self.buf.extend(data)
        out=[]
        while self.buf:
            if self.buf[0]!=123:
                self.buf = self.buf[1:]; continue
            if len(self.buf)<6: break
            n=self.buf[3]; end=n+6
            if len(self.buf)<end: break
            p=self.buf[5:end-1]
            if self.buf[end-1]!=125 or sum(p)&255!=self.buf[4]:
                self.errors+=1; self.buf = self.buf[1:]; continue
            out.append((bytes(self.buf[1:3]),bytes(p))); self.buf = self.buf[end:]
        return out


# Alternating snapshots: a failed write leaves the previous snapshot intact.
import json, time

def decode_im(payload):
    return "".join(chr(x) for x in payload)

class ErrorLog:
    def __init__(self, path='/eta_errors'):
        self.path=path; self.messages=[]; self.count=0; self.saved=True
        for slot in (0,1):
            try:
                with open(path+str(slot)) as f: d=json.load(f)
                if d['count']>=self.count and isinstance(d['messages'],list):
                    self.count=d['count']; self.messages=d['messages'][-20:]
            except (OSError,ValueError,KeyError,TypeError): pass
        for entry in self.messages:
            try:
                entry["message"]=decode_im(bytes.fromhex(entry["raw_hex"]))
            except (ValueError,KeyError,TypeError): pass
        self.boot_count=self.count
    def add(self,p):
        self.count+=1
        self.messages.append({'id':self.count,'message':decode_im(p),'raw_hex':''.join('%02x'%x for x in p),'ticks_ms':time.ticks_ms()})
        self.messages=self.messages[-20:]
        try:
            with open(self.path+str(self.count%2),'w') as f:
                json.dump({'count':self.count,'messages':self.messages},f)
            self.saved=True
        except (OSError,ValueError,MemoryError): self.saved=False
    def summary(self):
        last=self.messages[-1] if self.messages else None
        age=time.ticks_diff(time.ticks_ms(),last['ticks_ms']) if last and last['id']>self.boot_count else None
        return {'count':self.count,'last':last,'age_ms':age if age is not None and age>=0 else None,'persisted':self.saved}
    def status(self):
        d=self.summary(); d['messages']=self.messages; return d
