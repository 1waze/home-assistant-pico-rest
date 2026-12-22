import json, ipaddress, time
from datetime import datetime
import requests
from PySide6.QtCore import QTimer,QThread,Signal
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QSpinBox,QPushButton,QTableWidget,QTableWidgetItem,QInputDialog,QFileDialog,QMessageBox
class Job(QThread):
    result=Signal(object)
    def __init__(self,host,path,body=None,token=''):
        super().__init__(); self.host=host; self.path=path; self.body=body; self.token=token
    def run(self):
        try:
            with requests.Session() as s:
                s.trust_env=False; url='http://'+self.host+'/api/explore/'+self.path
                r=s.get(url,timeout=4) if self.body is None else s.post(url,json=self.body,headers={'Authorization':'Bearer '+self.token},timeout=4)
                r.raise_for_status(); self.result.emit(r.json())
        except Exception as e:self.result.emit({'error':str(e)})
class ExplorePanel(QWidget):
    def __init__(self,host,names):
        super().__init__(); self.host=host; self.names={x['index']:x['name'] for x in names.values()}; self.job=None; self.token=''; self.rows=[]; self.last={}; self.events=[]; self.session=None; self.target=None
        l=QVBoxLayout(self); self.info=QLabel('Nur lesend. HA-Werte pausieren waehrend der Messung.'); l.addWidget(self.info)
        self.ids=QLineEdit('23,24,29,30,31,32,33,36,37,44,51,52,142'); l.addWidget(self.ids)
        b=QHBoxLayout();l.addLayout(b); self.interval=QSpinBox();self.interval.setRange(1,5);self.duration=QSpinBox();self.duration.setRange(10,1800);self.duration.setValue(180)
        for w in (QLabel('RS232 s'),self.interval,QLabel('Dauer s'),self.duration):b.addWidget(w)
        for text,fn in [('Start',self.start),('Stop',self.stop),('Marker',self.mark),('JSON Export',self.export)]:
            w=QPushButton(text);w.clicked.connect(fn);b.addWidget(w)
        self.table=QTableWidget(0,5);self.table.setHorizontalHeaderLabels(['Index','Signal','RAW','HEX','Alter ms']);l.addWidget(self.table)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll)
    def call(self,path,body=None):
        if self.job and self.job.isRunning():return False
        self.job=Job(self.target,path,body,self.token);self.job.result.connect(self.receive);self.job.start();return True
    def start(self):
        if self.timer.isActive():return
        try:
            host=str(ipaddress.IPv4Address(self.host()));ids=[int(x.strip()) for x in self.ids.text().split(',')];assert 1<=len(ids)<=20 and len(set(ids))==len(ids) and all(0<=i<=65535 for i in ids)
        except Exception:self.info.setText('Ungueltige Indizes oder IP');return
        token,ok=QInputDialog.getText(self,'OTA-Token','Token:',QLineEdit.EchoMode.Password)
        if not ok:return
        self.target=host;self.token=token;self.rows=[];self.last={};self.events=[];self.session=None;self.started=time.monotonic();self.expected=self.duration.value();self.config={'indices':ids,'interval_s':self.interval.value(),'duration_s':self.expected}
        if self.call('start',self.config):self.timer.start(500)
    def poll(self):
        if time.monotonic()-self.started>self.expected+15:self.timer.stop();self.token='';self.info.setText('Zeitlimit erreicht; Gateway-Status separat pruefen');return
        self.call('status')
    def stop(self):
        if self.timer.isActive() and not self.call('stop',{}):self.info.setText('Abfrage laeuft; Stop erneut anklicken')
    def receive(self,d):
        if 'error' in d:self.info.setText(d['error']);return
        if 'active' not in d:return
        if not d['active']:
            if not d.get('queued') and (self.session is not None or time.monotonic()-self.started>5):self.timer.stop();self.token='';self.info.setText('Messung beendet; Normalprofil wird wieder aufgebaut')
            return
        self.session=d['session'];now=time.monotonic();stamp=datetime.now().astimezone().isoformat();self.info.setText(f"Session {self.session} | Rest {d['remaining_ms']//1000}s")
        self.table.setRowCount(len(d['indices']))
        for row,i in enumerate(d['indices']):
            v=d['values'].get(str(i),{});n=v.get('raw');age=v.get('age_ms');t=now-age/1000 if age is not None else None
            if t is not None and (i not in self.last or t-self.last[i]>.4):self.last[i]=t;self.rows.append(dict(timestamp=stamp,index=i,raw=n,age_ms=age))
            for j,x in enumerate((i,self.names.get(i,'Unbekannt'),n,f'{n:04X}' if n is not None else '-',age)):self.table.setItem(row,j,QTableWidgetItem(str(x)))
    def mark(self):
        note,ok=QInputDialog.getText(self,'Referenzmarker','Beobachtung:')
        if ok:self.events.append(dict(timestamp=datetime.now().astimezone().isoformat(),note=note))
    def export(self):
        p,_=QFileDialog.getSaveFileName(self,'Export','schnellmessung.json','JSON (*.json)')
        if p:
            with open(p,'w') as f:json.dump(dict(config=getattr(self,'config',{}),samples=self.rows,events=self.events),f,indent=2)
