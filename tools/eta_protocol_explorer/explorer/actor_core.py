"""Read-only observation; timestamps estimated from gateway sample age."""
from datetime import datetime, timedelta
from statistics import median

class ActorSession:
    def __init__(self):
        self.reset()
    def reset(self):
        self.latest={}; self.samples=[]; self.events=[]; self.changes=[]; self.before={}; self.after={}; self.uptime=None
    def ingest(self,d,now):
        uptime=d.get('uptime_s')
        if self.uptime is not None and uptime is not None and uptime<self.uptime: self.latest.clear()
        self.uptime=uptime
        if not d.get('eta_connected'): return []
        changes=[]
        for k,n in d['raw'].items():
            age=d.get('value_age_ms',{}).get(k)
            if type(n) is not int or not 0<=n<=65535 or type(age) is not int or age<0: continue
            t=now-timedelta(milliseconds=age); old=self.latest.get(k)
            if old and (t-old[0]).total_seconds()<0.5: continue
            self.latest[k]=(t,n); self.samples.append((t.isoformat(),k,n,age))
            if old and old[1]!=n:
                row=(t.isoformat(),k,old[1],n,old[1]^n); changes.append(row); self.changes.append(row)
        return changes
    def snapshot(self,now):
        return {k:(t,n) for k,(t,n) in self.latest.items() if 0<=(now-t).total_seconds()<=105}
    def compare(self):
        return [(k,a[1],self.after[k][1],a[1]^self.after[k][1],a[0].isoformat(),self.after[k][0].isoformat()) for k,a in sorted(self.before.items()) if k in self.after and self.after[k][0]>a[0] and a[1]!=self.after[k][1]]
    def rank(self,window=120):
        # Count distinct marked events with a subsequent observed change; not causal correlation.
        rows=[]
        for k in sorted({r[1] for r in self.changes}):
            times=[datetime.fromisoformat(r[0]) for r in self.changes if r[1]==k]; delays=[]
            for t,note in self.events:
                hits=[(x-t).total_seconds() for x in times if 0<=(x-t).total_seconds()<=window]
                if hits: delays.append(min(hits))
            if delays: rows.append((k,len(delays),len(self.events),round(median(delays),1)))
        return sorted(rows,key=lambda r:(-r[1],r[3],r[0]))
