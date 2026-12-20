import json
from datetime import datetime
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTableWidget,QTableWidgetItem,QTabWidget,QFileDialog,QInputDialog,QHeaderView
from actor_core import ActorSession

class ActorPanel(QWidget):
    def __init__(self,names,mark):
        super().__init__(); self.names=names; self.mark=mark; self.session=ActorSession(); self.active=False
        l=QVBoxLayout(self); self.info=QLabel('Bereit. Nur lesend. Messung im Live-Monitor starten.'); l.addWidget(self.info)
        b=QHBoxLayout(); l.addLayout(b)
        self.start=QPushButton('Neue Messung'); self.start.clicked.connect(self.begin); b.addWidget(self.start)
        for label,fn in [('Stop',self.stop),('Vorher',lambda:self.snap(False)),('Nachher',lambda:self.snap(True)),('Kandidaten',self.rank),('JSON Export',self.export)]:
            w=QPushButton(label); w.clicked.connect(fn); b.addWidget(w)
        b=QHBoxLayout(); l.addLayout(b)
        for label in ['DK EIN','DK AUS','MK EIN','MK AUS','Mischer AUF','Mischer ZU','Mischer STOPP','Boiler EIN','Boiler AUS','Geblaese EIN','Geblaese AUS','Betrieb normal']:
            w=QPushButton(label); w.clicked.connect(lambda checked=False,s=label:self.event(s)); b.addWidget(w)
        self.tabs=QTabWidget(); l.addWidget(self.tabs)
        self.delta=self.table('Aenderungen',['Messzeit (geschaetzt)','Index','Signal','Alt','Neu','HEX neu','BIN neu','XOR'])
        self.comp=self.table('Vorher/Nachher',['Index','Signal','Alt','Neu','XOR','Messzeit vorher','Messzeit nachher'])
        self.candidates=self.table('Kandidaten',['Index','Signal','Marker mit Aenderung','Marker gesamt','Median Verzoegerung s'])
        self.markers=self.table('Referenzmarker',['Zeit','Beobachtung'])
    def table(self,title,headers):
        t=QTableWidget(0,len(headers)); t.setHorizontalHeaderLabels(headers); t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents); self.tabs.addTab(t,title); return t
    def row(self,t,values):
        i=t.rowCount(); t.insertRow(i)
        for j,v in enumerate(values): t.setItem(i,j,QTableWidgetItem(str(v)))
    def name(self,k):
        m=self.names.get(k,{}); return m.get('index','?'),m.get('name',k)
    def begin(self):
        self.session.reset(); self.active=True
        for t in (self.delta,self.comp,self.candidates,self.markers): t.setRowCount(0)
        self.info.setText('Messung aktiv. Vorher erst nach vollstaendigem Monitorzyklus erfassen.')
    def stop(self): self.active=False; self.info.setText('Messung gestoppt. Export moeglich.')
    def event(self,note):
        if not self.active:return
        t=datetime.now().astimezone(); self.session.events.append((t,note)); self.row(self.markers,(t.isoformat(),note)); self.mark(note,t.isoformat())
    def ingest(self,d):
        if not self.active:return
        for t,k,a,b,x in self.session.ingest(d,datetime.now().astimezone()):
            self.row(self.delta,(t,*self.name(k),a,b,f'{b:04X}',f'{b:016b}',f'{x:04X}'))
        self.info.setText(f'Aktiv | {len(self.session.latest)}/67 Signale gesehen | {len(self.session.samples)} neue Messwerte | {len(self.session.changes)} Aenderungen')
    def snap(self,after):
        if not self.active:return
        data=self.session.snapshot(datetime.now().astimezone())
        if after:self.session.after=data
        else:self.session.before=data
        self.comp.setRowCount(0)
        for k,a,b,x,t1,t2 in self.session.compare():self.row(self.comp,(*self.name(k),a,b,f'{x:04X}',t1,t2))
        self.tabs.setCurrentWidget(self.comp); self.info.setText(f'Snapshot: {len(data)} Signale; nur neu gemessene Werte verglichen')
    def rank(self):
        self.candidates.setRowCount(0)
        for k,n,total,delay in self.session.rank():self.row(self.candidates,(*self.name(k),n,total,delay))
        self.tabs.setCurrentWidget(self.candidates)
    def export(self):
        p,_=QFileDialog.getSaveFileName(self,'Aktormessung exportieren','aktor_messung.json','JSON (*.json)')
        if p:
            with open(p,'w',encoding='utf-8') as f:json.dump(dict(samples=self.session.samples,changes=self.session.changes,events=[(t.isoformat(),n) for t,n in self.session.events],comparison=self.session.compare(),candidates=self.session.rank()),f,ensure_ascii=False,indent=2)
