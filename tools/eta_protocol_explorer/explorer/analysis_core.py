import sqlite3
from pathlib import Path
import pandas as pd
import numpy as np

def load(path):
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        d=pd.read_sql_query('SELECT ts,key,raw,age_ms FROM samples',db)
        events=pd.read_sql_query('SELECT ts,note FROM events ORDER BY ts',db)
    d['ts']=pd.to_datetime(d.ts,utc=True,format='ISO8601')
    if d.empty: raise ValueError('Keine Messwerte')
    if not d.raw.between(0,65535).all(): raise ValueError('Ungueltige RAW-Werte')
    duplicates=int(d.duplicated(['ts','key']).sum())
    w=d.pivot_table(index='ts',columns='key',values='raw',aggfunc='last').sort_index()
    gaps=w.index.to_series().diff().dt.total_seconds()
    return d,w,gaps,events,duplicates

def signed(w): return w.where(w<32768,w-65536)

def stats(w,gaps):
    s=signed(w); rows=[]
    for k in w:
        x=w[k]; valid=x.notna() & x.shift().notna() & gaps.le(10)
        rows.append([k,int(x.count()),int(x.min()),int(x.max()),int(s[k].min()),int(s[k].max()),int(x.nunique()),int((x.ne(x.shift()) & valid).sum()),int(x.isna().sum()),', '.join(map(str,sorted(x.dropna().astype(int).unique()))) if x.nunique()<=16 else ''])
    return pd.DataFrame(rows,columns=['Index','N','U min','U max','S min','S max','Distinct','Changes','Missing','Values'])

def edges(w,gaps,key,threshold=0):
    x=w[key]; active=x>threshold; valid=x.notna() & x.shift().notna() & gaps.le(10)
    change=active.ne(active.shift()) & valid
    return pd.DataFrame({'Zeit':w.index[change].astype(str),'Flanke':np.where(active[change],'ON','OFF')})

def lag(w,gaps,a,b,seconds=300):
    # Match on a regular 5s grid; no interpolation across missing bins.
    x=signed(w[[a,b]]).resample('5s').last() if a!=b else signed(w[[a]]).resample('5s').last()
    rows=[]
    for n in range(-seconds//5,seconds//5+1):
        p=pd.concat([x[a],x[b].shift(-n)],axis=1).dropna()
        rows.append([n*5,len(p),p.iloc[:,0].corr(p.iloc[:,1]) if len(p)>=20 else np.nan])
    return pd.DataFrame(rows,columns=['B nach A (s)','Paare','Pearson'])
