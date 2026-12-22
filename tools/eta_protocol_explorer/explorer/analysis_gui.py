import json
from zoneinfo import ZoneInfo
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from pathlib import Path
import numpy as np
import pandas as pd
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QFileDialog,QLabel,QComboBox,QTabWidget,QTableWidget,QTableWidgetItem,QPlainTextEdit,QSpinBox,QMessageBox,QListWidget,QListWidgetItem,QCheckBox,QSizePolicy
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from analysis_core import load,signed,stats,edges,lag

class Loader(QThread):
    result=Signal(object)
    def __init__(self,path): super().__init__(); self.path=path
    def run(self):
        try: self.result.emit(load(self.path))
        except Exception as e: self.result.emit(e)

class Analysis(QWidget):
    def __init__(self,root):
        super().__init__(); self.root=root; self.data=None; self.worker=None; self.other=None; self.compare_next=False
        l=QVBoxLayout(self); bar=QHBoxLayout(); l.addLayout(bar)
        for name,fn in [('SQLite öffnen',lambda:self.open(False)),('Vergleich öffnen',lambda:self.open(True)),('Aktuelle DB',lambda:self.start(root/'measurements.sqlite3',False))]:
            b=QPushButton(name); b.clicked.connect(fn); bar.addWidget(b)
        self.info=QLabel('Offline-Analyse: keine Verbindung zum Gateway erforderlich'); l.addWidget(self.info)
        self.tabs=QTabWidget(); l.addWidget(self.tabs)
        self.summary=QPlainTextEdit(); self.summary.setReadOnly(True); self.tabs.addTab(self.summary,'Qualität / Vergleich')
        self.stat=QTableWidget(); self.tabs.addTab(self.stat,'Statistik')
        self.corr=QTableWidget(); self.tabs.addTab(self.corr,'Korrelation INT16')
        self.events=QTableWidget(); self.tabs.addTab(self.events,'Markierungen')
        self.gap_table=QTableWidget(); self.tabs.addTab(self.gap_table,'Lücken >10s')
        p=QWidget(); pl=QVBoxLayout(p); controls=QHBoxLayout(); pl.addLayout(controls)
        self.a=QComboBox(); self.b=QComboBox(); self.mode=QComboBox(); self.mode.addItems(['Automatisch','INT16','UINT16','Normiert']); self.threshold=QSpinBox(); self.threshold.setRange(0,65535)
        for label,w in [('A',self.a),('B',self.b),('Darstellung',self.mode),('Flanke A >',self.threshold)]: controls.addWidget(QLabel(label)); controls.addWidget(w)
        for name,fn in [('Kurven',self.plot),('Flanken',self.flanks),('Zeitversatz',self.lags)]:
            b=QPushButton(name); b.clicked.connect(fn); controls.addWidget(b)
        extra=QHBoxLayout(); pl.addLayout(extra,0)
        self.signals=QListWidget(); self.signals.setMaximumHeight(100); self.signals.setSelectionMode(QListWidget.SelectionMode.MultiSelection); extra.addWidget(self.signals,2)
        opts=QVBoxLayout(); extra.addLayout(opts,1)
        self.shared=QCheckBox('Gemeinsames Diagramm'); opts.addWidget(self.shared)
        self.markers=QCheckBox('Markierungen / Lücken'); self.markers.setChecked(True); opts.addWidget(self.markers)
        profiles=QHBoxLayout(); opts.addLayout(profiles)
        for name,fn in [('Brennerstart',self.burner),('Profil speichern',self.save_profile),('Profil laden',self.load_profile)]:
            b=QPushButton(name); b.clicked.connect(fn); profiles.addWidget(b)
        self.cursor=QLabel('Messcursor: Maus über Diagramm bewegen'); self.cursor.setWordWrap(True); self.cursor.setFixedHeight(64); self.cursor.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed); pl.addWidget(self.cursor,0)
        self.fig=Figure(figsize=(8,4)); self.canvas=FigureCanvasQTAgg(self.fig); pl.addWidget(NavigationToolbar2QT(self.canvas,p)); self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding); pl.addWidget(self.canvas,1); self.tabs.addTab(p,'Kurven / Zeitversatz'); self.canvas.mpl_connect('motion_notify_event',self.motion); self.plot_series=[]; self.cursor_lines=[]
        self.edge_table=QTableWidget(); self.tabs.addTab(self.edge_table,'Flanken A')
        self.state=QTableWidget(); self.tabs.addTab(self.state,'Signalzustände (experimentell)')
    def open(self,compare):
        path,_=QFileDialog.getOpenFileName(self,'SQLite',str(self.root),'SQLite (*.sqlite3 *.db);;Alle (*)')
        if path:self.start(path,compare)
    def start(self,path,compare):
        if self.worker and self.worker.isRunning():return
        if compare and self.data is None:return
        self.compare_next=compare; self.info.setText('Lade '+str(path)); self.worker=Loader(path); self.worker.result.connect(self.loaded); self.worker.start()
    def fill(self,t,d):
        t.clear(); t.setRowCount(len(d)); t.setColumnCount(len(d.columns)); t.setHorizontalHeaderLabels(list(map(str,d.columns)))
        for i,row in enumerate(d.itertuples(index=False,name=None)):
            for j,v in enumerate(row):t.setItem(i,j,QTableWidgetItem('—' if pd.isna(v) else f'{v:.4f}' if isinstance(v,float) else str(v)))
        t.resizeColumnsToContents()
    def loaded(self,result):
        if isinstance(result,Exception):self.info.setText(str(result));return
        if self.compare_next:self.other=result
        else:self.data=result; self.other=None
        d,w,g,e,dup=self.data
        def report(data):
            d,w,g,e,dup=data
            return f'UTC: {w.index[0]} bis {w.index[-1]}\nDauer: {w.index[-1]-w.index[0]}\nWerte: {len(d)}; Zyklen: {len(w)}; vollständige Zyklen: {w.notna().all(axis=1).sum()}\nDuplikate: {dup}; fehlende Zellen: {w.isna().sum().sum()}\nIntervall Mittel: {g.mean():.3f}s; Median: {g.median():.3f}s; Lücken >10s: {g.gt(10).sum()}; Max: {g.max():.3f}s\nDatenalter Mittel: {d.age_ms.mean():.1f}ms; Max: {d.age_ms.max()}ms\n'
        self.summary.setPlainText(report(self.data)+( '\nVERGLEICH\n'+report(self.other) if self.other else '')+'\nLückenursache unbekannt. Duplikate: letzter Wert je Zeit/Index verwendet.')
        self.fill(self.stat,stats(w,g)); self.fill(self.corr,signed(w).corr().reset_index()); self.fill(self.events,e); self.fill(self.gap_table,g[g>10].rename('Sekunden').reset_index())
        self.signals.clear()
        for k in w.columns:
            item=QListWidgetItem(self.label(k)); item.setData(256,k); self.signals.addItem(item)
        for c in (self.a,self.b):
            c.clear()
            for k in w.columns:c.addItem(self.label(k),k)
        self.b.setCurrentIndex(min(1,len(w.columns)-1)); self.info.setText('Analyse bereit (MEZ/MESZ)'); self.states(); self.plot()
    def catalog(self):
        try:return {x['key']:x for x in json.loads((self.root/'database/monitor_indices.json').read_text())}
        except (OSError,ValueError,KeyError,TypeError):return {}
    def label(self,k):
        x=self.catalog().get(k,{})
        return f"{x.get('index','?')} – {x.get('name',k)}" if x else k
    def keys(self):
        return [i.data(256) for i in self.signals.selectedItems()] or list(dict.fromkeys([self.a.currentData(),self.b.currentData()]))
    def select_keys(self,keys):
        for i in range(self.signals.count()):
            item=self.signals.item(i); item.setSelected(item.data(256) in keys)
    def burner(self):
        self.select_keys(['flue_temperature','boiler_temperature','fan_speed','ignition','stoker_current','lambda_signal']); self.plot()
    def save_profile(self):
        path,_=QFileDialog.getSaveFileName(self,'Analyseprofil',str(self.root/'analyseprofil.json'),'JSON (*.json)')
        if path:
            try:Path(path).write_text(json.dumps(dict(keys=self.keys(),mode=self.mode.currentText(),shared=self.shared.isChecked(),markers=self.markers.isChecked()),indent=2))
            except Exception as e: QMessageBox.warning(self,'Profil',str(e))
    def load_profile(self):
        path,_=QFileDialog.getOpenFileName(self,'Analyseprofil',str(self.root),'JSON (*.json)')
        if path:
            try:
                d=json.loads(Path(path).read_text()); self.select_keys(d['keys']); self.mode.setCurrentText(d['mode']); self.shared.setChecked(bool(d['shared'])); self.markers.setChecked(bool(d['markers'])); self.plot()
            except Exception as e: QMessageBox.warning(self,'Profil',str(e))
    def plot(self):
        if self.data is None:return
        keys=self.keys(); self.fig.clear(); self.plot_series=[]; self.cursor_lines=[]; mode=self.mode.currentText(); cat=self.catalog(); tz=ZoneInfo('Europe/Berlin')
        axes=self.fig.subplots(1 if self.shared.isChecked() else len(keys),1,sharex=True,squeeze=False).ravel()
        for j,k in enumerate(keys):
            ax=axes[0 if self.shared.isChecked() else j]; meta=cat.get(k,{}); unit='RAW'; scale=1
            if mode=='Automatisch':
                scale=meta.get('scale') or 1; unit=meta.get('unit') or 'RAW'; use_signed=(meta.get('datatype') or ('INT16' if k in ('lambda_signal','ash_removal') else 'UINT16'))=='INT16'; unit='RAW (INT16)' if k in ('lambda_signal','ash_removal') and use_signed and unit=='RAW' else unit
            else:use_signed=mode!='UINT16'
            for data,label in [(self.data,'Messung'),(self.other,'Vergleich')]:
                if data is None:continue
                _,w,g,_,_=data
                if k not in w:continue
                x=(signed(w) if use_signed else w)[k].copy()*scale
                if mode=='Normiert':
                    sd=x.std(); x=(x-x.mean())/(sd if pd.notna(sd) and sd>0 else 1); unit='z'
                self.plot_series.append((self.label(k)+' '+label,x,unit))
                # Insert NaN at the midpoint of each gap, preserving both endpoints.
                breaks=g[g>10].index; mid=breaks-pd.to_timedelta(g.loc[breaks].values/2,unit='s'); plotx=pd.concat([x,pd.Series(np.nan,index=mid)]).sort_index()
                ax.plot(plotx.index,plotx,label=self.label(k)+' · '+label+' ['+unit+']',linewidth=.8)
            if not self.shared.isChecked():ax.set_ylabel(unit)
        for ax in axes:
            ax.legend(fontsize=8,loc='upper right'); ax.grid(alpha=.2)
            if self.markers.isChecked():
                for data in (self.data,self.other):
                    if data is None:continue
                    _,w,g,e,_=data
                    for t,v in g[g>10].items():ax.axvspan(t-pd.Timedelta(seconds=v),t,color='orange',alpha=.15)
                    for row in e.itertuples():
                        t=pd.to_datetime(row.ts,utc=True); ax.axvline(t,color='purple',alpha=.6,linewidth=.8); ax.annotate(str(row.note),(t,1),xycoords=('data','axes fraction'),fontsize=7,rotation=90,va='top')
            self.cursor_lines.append(ax.axvline(ax.get_xlim()[0],color='gray',visible=False,linewidth=.8))
        locator=AutoDateLocator(tz=tz); axes[-1].xaxis.set_major_locator(locator); axes[-1].xaxis.set_major_formatter(ConciseDateFormatter(locator,tz=tz)); axes[-1].set_xlabel('Ortszeit (MEZ/MESZ)')
        self.fig.tight_layout(); self.canvas.draw_idle(); self.tabs.setCurrentIndex(5)
    def motion(self,event):
        if event.inaxes not in self.fig.axes or event.xdata is None or not self.plot_series:return
        from matplotlib.dates import num2date
        t=pd.Timestamp(num2date(event.xdata)); values=[]
        for name,x,unit in self.plot_series:
            i=x.index.get_indexer([t],method='nearest',tolerance=pd.Timedelta(seconds=3))[0]
            values.append(f'{name}: {x.iloc[i]:.3g} {unit}' if i>=0 and pd.notna(x.iloc[i]) else name+': —')
        message=t.tz_convert('Europe/Berlin').strftime('%d.%m. %H:%M:%S')+' | '+' | '.join(values)
        self.cursor.setText(message); self.cursor.setToolTip(message)
        for line in self.cursor_lines:line.set_xdata([event.xdata,event.xdata]); line.set_visible(True)
        self.canvas.draw_idle()
    def flanks(self):
        if self.data is None:return
        _,w,g,_,_=self.data; self.fill(self.edge_table,edges(w,g,self.a.currentData(),self.threshold.value())); self.tabs.setCurrentWidget(self.edge_table)
    def lags(self):
        if self.data is None:return
        _,w,g,_,_=self.data; r=lag(w,g,self.a.currentData(),self.b.currentData()); self.plot_series=[]; self.cursor_lines=[]; self.fig.clear(); ax=self.fig.subplots(); ax.plot(r.iloc[:,0],r.Pearson); ax.set(xlabel='B nach A (Sekunden)',ylabel='Pearson',title='5s Raster, keine Interpolation'); ax.grid(); self.canvas.draw_idle(); self.tabs.setCurrentIndex(5)
    def states(self):
        _,w,g,_,_=self.data; rows=[]
        for k in ['stoker_current','discharge_current','fan_speed','hot_water_pump','ignition','cleaning']:
            if k not in w:continue
            x=w[k]; active=x>0; valid=g.le(10)&x.notna()&x.shift().notna(); rows.append([k,int((active&~active.shift(fill_value=False)&valid).sum()),round(float(g[valid&active&active.shift(fill_value=False)].sum()/60),2),round(float(active.sum()/x.count()*100),2)])
        self.fill(self.state,pd.DataFrame(rows,columns=['Signal >0 (keine bestätigte Funktion)','ON Flanken','Aktive Minuten (Untergrenze)','Aktive Samples %']))
