import sys, sqlite3, json, csv, time, ipaddress, shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QTimer, QThread, Signal
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QTableWidget,QTableWidgetItem,QSpinBox,QFileDialog,QInputDialog,QTabWidget,QPlainTextEdit,QHeaderView)
import requests
from analysis_gui import Analysis
from actor_gui import ActorPanel
from explore_gui import ExplorePanel
ROOT=Path(__file__).resolve().parents[1]

def signed(n): return n-65536 if n>=32768 else n

def stamp(): return datetime.now().astimezone().isoformat(timespec='milliseconds')

class Poll(QThread):
    result=Signal(object)
    def __init__(self,host): super().__init__(); self.host=host
    def run(self):
        try:
            with requests.Session() as s:
                s.trust_env=False
                r=s.get(f'http://{self.host}/api/status',timeout=(2,3)); r.raise_for_status(); d=r.json()
                if d.get('version') not in ('0.4.0','0.4.1','0.4.2','0.4.3','0.4.4','0.4.5','0.4.6','0.4.7') or not isinstance(d.get('raw'),dict): raise ValueError('raw fehlt')
                try:
                    r=s.get(f"http://{self.host}/api/errors",timeout=(2,3)); r.raise_for_status(); d["error_history"]=r.json()
                except Exception: d["error_history"]=None
                self.result.emit(d)
        except Exception as e: self.result.emit(str(e))

class Window(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('HSZ ETA Protocol Explorer V0.3.8'); self.resize(1250,720)
        catalog_path=ROOT/"database/monitor_indices.json"
        if not catalog_path.exists() or json.loads(catalog_path.read_text()) != json.loads((ROOT/"defaults/monitor_indices.json").read_text()):
            catalog_path.parent.mkdir(parents=True,exist_ok=True)
            if catalog_path.exists() and not catalog_path.with_suffix(".pre034.json").exists(): shutil.copyfile(catalog_path,catalog_path.with_suffix(".pre034.json"))
            shutil.copyfile(ROOT/"defaults/monitor_indices.json",catalog_path)
        self.indices=json.loads((ROOT/'database/monitor_indices.json').read_text()); self.names={x['key']:x for x in self.indices}
        self.db=sqlite3.connect(ROOT/'measurements.sqlite3'); self.db.executescript('CREATE TABLE IF NOT EXISTS samples(ts TEXT,key TEXT,raw INTEGER,age_ms INTEGER); CREATE TABLE IF NOT EXISTS events(ts TEXT,note TEXT);'); self.stats={}; self.worker=None; self.record=False; self.last_sample={}
        mapping={'raw_0': 'emergency_stop_ok', 'raw_1': 'water_level_ok', 'raw_2': 'safety_temperature_limiter_ok', 'raw_3': 'ash_container', 'raw_4': 'grate_closed', 'raw_5': 'ember_bed', 'raw_6': 'container_full', 'raw_7': 'external_demand', 'raw_8': 'stoker_current', 'raw_9': 'discharge_current', 'raw_10': 'lambda_current', 'raw_11': 'lambda_voltage', 'raw_12': 'lambda_signal', 'raw_14': 'external_reference_voltage', 'raw_15': 'positive_supply_voltage', 'raw_16': 'negative_supply_voltage', 'raw_17': 'stepper_supply_voltage', 'raw_18': 'air_slider_position', 'raw_26': 'circuit_0_room_temperature', 'raw_27': 'board_temperature', 'raw_28': 'fan_speed', 'raw_30': 'hot_water_pump', 'raw_32': 'heating_circuit_0_pump', 'raw_34': 'discharge_auger', 'raw_35': 'stoker_auger', 'raw_36': 'heating_circuit_0_mixer', 'raw_38': 'ash_removal', 'raw_39': 'air_slider_output', 'raw_40': 'ignition', 'raw_41': 'transport_fan', 'raw_42': 'cleaning', 'raw_44': 'fault_signal', 'raw_51': 'direct_circuit_party', 'raw_52': 'circuit_0_party', 'raw_88': 'external_heat_temperature', 'raw_93': 'external_heat_valve_93', 'raw_94': 'burner_interlock', 'raw_95': 'thermostat_output', 'raw_96': 'thermostat_hot_temperature', 'raw_97': 'thermostat_cold_temperature', 'raw_98': 'external_0_1', 'raw_104': 'circulation_pump', 'raw_108': 'external_heat_valve_108', 'raw_118': 'smoke_detector_ok', 'raw_125': 'pressure_sensor', 'raw_134': 'hot_water_bottom_temperature', 'raw_135': 'cleaning_switch', 'raw_136': 'oil_gas_boiler', 'raw_141': 'boost_input', 'raw_142': 'boost_pump', 'raw_143': 'fan_output', 'raw_145': 'free_temperature_1', 'raw_146': 'free_temperature_2', 'raw_147': 'free_temperature_3', 'raw_148': 'free_temperature_4', 'raw_149': 'free_temperature_5', 'raw_150': 'position_input', 'raw_151': 'zero_position', 'raw_152': 'revolver', 'raw_159': 'circuit_0_led'}
        if any(self.db.execute("SELECT 1 FROM samples WHERE key=? LIMIT 1",(k,)).fetchone() for k in mapping):
            backup=sqlite3.connect(ROOT/("measurements.pre040."+str(time.time_ns())+".sqlite3")); self.db.backup(backup); backup.close()
            with self.db:
                for old,new in mapping.items(): self.db.execute("UPDATE samples SET key=? WHERE key=?",(new,old))
        layout=QVBoxLayout(self); bar=QHBoxLayout(); layout.addLayout(bar)
        self.host=QLineEdit(''); self.host.setPlaceholderText('Gateway IP address'); self.interval=QSpinBox(); self.interval.setRange(2,300); self.interval.setValue(5)
        for w in [QLabel('Gateway IPv4'),self.host,QLabel('Intervall (s)'),self.interval]: bar.addWidget(w)
        self.start=QPushButton('Start'); self.start.clicked.connect(self.toggle); bar.addWidget(self.start)
        self.rec=QPushButton('Aufzeichnung AUS'); self.rec.setCheckable(True); self.rec.toggled.connect(self.recording); bar.addWidget(self.rec)
        self.status=QLabel('Bereit'); layout.addWidget(self.status)
        tabs=QTabWidget(); layout.addWidget(tabs); self.table=QTableWidget(0,12); self.table.setHorizontalHeaderLabels(['Index','Bedeutung','Status','UINT16','INT16','HEX','BIN','Min','Max','Anzahl Werte','Änderungen','Alter ms']); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents); tabs.addTab(self.table,'Live-Monitor')
        self.catalog=QPlainTextEdit(json.dumps(self.indices,ensure_ascii=False,indent=2)); self.catalog.setReadOnly(True); tabs.addTab(self.catalog,'Index-Datenbank')
        self.analysis=Analysis(ROOT); tabs.addTab(self.analysis,'Offline-Analyse')
        self.actor=ActorPanel(self.names,self.actor_mark); tabs.addTab(self.actor,'Aktor-Analyse'); tabs.addTab(ExplorePanel(lambda:self.host.text().strip(),self.names),'Schnellmessung')
        save=QPushButton('Index-Datenbank speichern'); save.clicked.connect(self.save_catalog); save.setEnabled(False); layout.addWidget(save)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.document().setMaximumBlockCount(2000); tabs.addTab(self.log,'Ereignisse')
        self.error_data=None; panel=QWidget(); el=QVBoxLayout(panel); self.error_view=QPlainTextEdit(); self.error_view.setReadOnly(True); el.addWidget(self.error_view); b=QPushButton('IM JSON Export'); b.clicked.connect(self.export_errors); el.addWidget(b); tabs.addTab(panel,'ETA Fehler')
        buttons=QHBoxLayout(); layout.addLayout(buttons)
        for label,fn in [('Ereignis markieren',self.mark),('CSV Export',lambda:self.export('csv')),('JSON Export',lambda:self.export('json')),('Statistik zurücksetzen',self.stats.clear)]:
            b=QPushButton(label); b.clicked.connect(fn); buttons.addWidget(b)
        self.timer=QTimer(self); self.timer.timeout.connect(self.poll)
    def export_errors(self):
        if self.error_data is None: return
        path,_=QFileDialog.getSaveFileName(self,"IM Export","eta_errors.json","JSON (*.json)")
        if path: Path(path).write_text(json.dumps(self.error_data,ensure_ascii=False,indent=2))
    def save_catalog(self):
        try:
            data=json.loads(self.catalog.toPlainText()); assert isinstance(data,list) and all(isinstance(x,dict) and isinstance(x.get("key"),str) and isinstance(x.get("index"),int) for x in data); assert len({x["key"] for x in data})==len(data)
            p=ROOT/"database/monitor_indices.json"; tmp=p.with_suffix(".tmp"); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)); tmp.replace(p); self.indices=data; self.names={x["key"]:x for x in data}; self.status.setText("Index-Datenbank gespeichert")
        except Exception as e:self.status.setText("Index-Datenbank ungültig: "+str(e))
    def recording(self,on): self.record=on; self.rec.setText('Aufzeichnung EIN' if on else 'Aufzeichnung AUS')
    def toggle(self):
        if self.timer.isActive(): self.timer.stop(); self.start.setText('Start'); self.host.setEnabled(True); self.interval.setEnabled(True); self.status.setText('Gestoppt'); return
        try: ipaddress.IPv4Address(self.host.text().strip())
        except ValueError: self.status.setText('Ungültige IPv4-Adresse'); return
        self.host.setEnabled(False); self.interval.setEnabled(False); self.start.setText('Stop'); self.timer.start(self.interval.value()*1000); self.poll()
    def poll(self):
        if self.worker and self.worker.isRunning(): return
        self.worker=Poll(self.host.text().strip()); self.worker.result.connect(self.update_data); self.worker.start()
    def update_data(self,d):
        if not self.timer.isActive(): return
        if isinstance(d,str): self.status.setText('Fehler: '+d); self.table.setRowCount(0); return
        self.error_data=d.get("error_history"); self.error_view.setPlainText(json.dumps(self.error_data,ensure_ascii=False,indent=2) if self.error_data is not None else "Fehlerhistorie nicht erreichbar")
        self.actor.ingest(d)
        raw=d['raw']; ages=d.get('value_age_ms',{}); ts=stamp(); self.status.setText(f'{ts} | ETA: {d.get("eta_connected")} | Ethernet: {d.get("ethernet_connected")} | Firmware: {d.get("version")}')
        keys=sorted(set(self.names)|set(raw),key=lambda k:self.names.get(k,{}).get('index',99999)); self.table.setRowCount(len(keys))
        for i,k in enumerate(keys):
            meta=self.names.get(k,{}); n=raw.get(k); age=ages.get(k); valid=d.get('eta_connected') and type(n) is int and 0<=n<=65535
            if valid:
                st=self.stats.setdefault(k,{'min':n,'max':n,'seen':set(),'last':n,'changes':0}); st['min']=min(st['min'],n); st['max']=max(st['max'],n); st['seen'].add(n); st['changes']+=int(st['last']!=n); st['last']=n
                vals=[n,signed(n),f'0x{n:04X}',f'{n:016b}',st['min'],st['max'],len(st['seen']),st['changes'],age]
                fresh = k not in self.last_sample or age is None or self.last_sample[k][1] is None or age < self.last_sample[k][1]+(time.monotonic()-self.last_sample[k][0])*1000-500
                if (self.record or self.actor.active) and fresh:
                    self.db.execute('INSERT INTO samples VALUES(?,?,?,?)',(ts,k,n,age))
                    self.last_sample[k]=(time.monotonic(),age)
            else: vals=['—']*9
            for j,v in enumerate([meta.get('index',k),meta.get('name','Unbekannt'),meta.get('status','UNKNOWN')]+vals): self.table.setItem(i,j,QTableWidgetItem(str(v)))
        self.db.commit()
    def actor_mark(self,note,ts):
        self.db.execute('INSERT INTO events VALUES(?,?)',(ts,note)); self.db.commit(); self.log.appendPlainText(ts+' '+note)
    def mark(self):
        note,ok=QInputDialog.getText(self,'Ereignis','Beschreibung:')
        if ok and note.strip():
            ts=stamp(); self.db.execute('INSERT INTO events VALUES(?,?)',(ts,note)); self.db.commit(); self.log.appendPlainText(ts+' '+note)
    def export(self,fmt):
        path,_=QFileDialog.getSaveFileName(self,'Export',str(ROOT/f'export_{int(time.time())}.{fmt}'),f'{fmt.upper()} (*.{fmt})')
        if not path:return
        try:
            rows=self.db.execute('SELECT ts,key,raw,age_ms FROM samples ORDER BY rowid'); events=self.db.execute('SELECT ts,note FROM events ORDER BY rowid')
            if fmt=='csv':
                with open(path,'w',encoding='utf-8',newline='') as f:
                    w=csv.writer(f,delimiter=';'); w.writerow(['timestamp','type','key','uint16','int16','age_ms','note']); w.writerows((t,'sample',k,n,signed(n),a,'') for t,k,n,a in rows); w.writerows((t,'event','','','','',note) for t,note in events)
            else:
                with open(path,'w',encoding='utf-8') as f: json.dump({'samples':[dict(timestamp=t,key=k,uint16=n,int16=signed(n),age_ms=a) for t,k,n,a in rows],'events':[dict(timestamp=t,note=n) for t,n in events]},f,ensure_ascii=False,indent=2)
            self.status.setText('Export: '+path)
        except Exception as e:self.status.setText('Exportfehler: '+str(e))
    def closeEvent(self,e):
        self.timer.stop()
        if self.worker and self.worker.isRunning(): self.worker.wait()
        if self.analysis.worker and self.analysis.worker.isRunning(): self.analysis.worker.wait()
        self.db.close(); e.accept()

if __name__=='__main__':
    app=QApplication(sys.argv); w=Window(); w.show(); sys.exit(app.exec())
