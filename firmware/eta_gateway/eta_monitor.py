import asyncio,time
import ota_manager as ota
from eta_protocol import Parser,request,frame,ErrorLog
class Capture:
    # Fixed allocation: 64 records, each at most 256 bytes.
    def __init__(self):
        self.buf=bytearray(16384); self.meta=[None]*64; self.seq=0; self.first=0
        self.active=False; self.mode='active'; self.deadline=None; self.dropped=0; self.session=0
    def start(self,mode,seconds):
        if self.active: raise ValueError('capture already active')
        if mode not in ('active','passive') or type(seconds) is not int or not 1<=seconds<=300: raise ValueError('invalid mode or duration')
        self.first=self.seq; self.dropped=0; self.session+=1; self.mode=mode; self.active=True
        self.deadline=time.ticks_add(time.ticks_ms(),seconds*1000)
        return self.status()
    def stop(self):
        self.active=False; return self.status()
    def add(self,direction,data):
        if not self.active: return
        for offset in range(0,len(data),256):
            chunk=data[offset:offset+256]; slot=self.seq%64; start=slot*256
            self.buf[start:start+len(chunk)]=chunk
            self.meta[slot]=(time.ticks_ms(),direction,len(chunk)); self.seq+=1
            if self.seq-self.first>64: self.first+=1; self.dropped+=1
    def status(self):
        return {'active':self.active,'mode':self.mode,'session':self.session,'first':self.first,'next':self.seq,'overwritten':self.dropped,'remaining_ms':max(0,time.ticks_diff(self.deadline,time.ticks_ms())) if self.active else 0}
    def data(self,after):
        import binascii
        if after<0: raise ValueError('invalid cursor')
        start=min(self.seq,max(after,self.first)); end=min(self.seq,start+8); records=[]
        for seq in range(start,end):
            slot=seq%64; tick,direction,n=self.meta[slot]; off=slot*256
            records.append({'seq':seq,'tick_ms':tick,'direction':direction,'hex':binascii.hexlify(self.buf[off:off+n]).decode()})
        return {'session':self.session,'first':self.first,'next':self.seq,'cursor':end,'lost':max(0,self.first-after),'records':records}
    def clear(self):
        if self.active: raise ValueError('capture active')
        self.first=self.seq; self.dropped=0; return self.status()

CATALOG=[{'index':0,'key':'emergency_stop_ok','name':'Not-Aus OK?','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':1,'key':'water_level_ok','name':'WassermangelOK?','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':2,'key':'safety_temperature_limiter_ok','name':'STB OK?','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':3,'key':'ash_container','name':'Aschekübel','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':4,'key':'grate_closed','name':'Rost Zu','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':5,'key':'ember_bed','name':'Glutbett','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':6,'key':'container_full','name':'Behälter-Voll','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':7,'key':'external_demand','name':'Fremdanforder.','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':8,'key':'stoker_current','name':'Einschubmotorstrom (RAW)','category':'AI','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN','note':'Korreliert mit Index 35; Einheit/Skala offen.'},{'index':9,'key':'discharge_current','name':'Austragungsmotorstrom (RAW)','category':'AI','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN','note':'Korreliert mit Index 34; Einheit/Skala offen.'},{'index':10,'key':'lambda_current','name':'Lambdas. I','category':'AI','status':'CANDIDATE','scale':0.001,'datatype':'UINT16','unit':'A','decode_status':'CORRELATED'},{'index':11,'key':'lambda_voltage','name':'Lambdas. U','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'UINT16','unit':'V','decode_status':'CORRELATED'},{'index':12,'key':'lambda_signal','name':'Lambdasig.[mV]','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'INT16','unit':'mV','decode_status':'CORRELATED'},{'index':14,'key':'external_reference_voltage','name':'Ref.Sp.Ext','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'UINT16','unit':'V','decode_status':'CANDIDATE'},{'index':15,'key':'positive_supply_voltage','name':'Vers.+12V','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'UINT16','unit':'V','note':'Quelle nennt Index 15 doppelt; Messwert passt zu +12 V.','decode_status':'CANDIDATE'},{'index':16,'key':'negative_supply_voltage','name':'Vers.-12V','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'INT16','unit':'V','decode_status':'CANDIDATE'},{'index':17,'key':'stepper_supply_voltage','name':'Vers.Stmot','category':'AI','status':'CANDIDATE','scale':0.01,'datatype':'UINT16','unit':'V','decode_status':'CANDIDATE'},{'index':18,'key':'air_slider_position','name':'Luftschieberposition','category':'AI','status':'CORRELATED','scale':0.1,'datatype':'UINT16','unit':'%','decode_status':'CORRELATED','note':'Position steigt bei +1 und sinkt bei -1 (Index 39); Skala weiterhin vorlaeufig.'},{'index':19,'key':'flue_temperature','name':'Abgas','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':20,'key':'boiler_temperature','name':'Kessel','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':21,'key':'hot_water_temperature','name':'Boiler','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':22,'key':'outside_temperature','name':'Aussen','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':23,'key':'direct_flow_temperature','name':'Vorlauf Direktkreis','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':24,'key':'mixed_flow_temperature','name':'Vorlauf 0','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':25,'key':'direct_circuit_room_temperature','name':'Raum DK (Reglerwert)','category':'AI','status':'CORRELATED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'CORRELATED','note':'Festwert moeglich, kein realer Raumfuehler'},{'index':26,'key':'circuit_0_room_temperature','name':'Raum 0','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':27,'key':'board_temperature','name':'Boardtemp.','category':'AI','status':'VERIFIED','scale':0.1,'datatype':'INT16','unit':'°C','decode_status':'VERIFIED'},{'index':28,'key':'fan_speed','name':'Saugzuggebläse Drehzahl','category':'AI','status':'VERIFIED','scale':1,'datatype':'UINT16','unit':'U/min','decode_status':'VERIFIED'},{'index':30,'key':'hot_water_pump','name':'Boilerpumpe','category':'AO','status':'VERIFIED','scale':1,'datatype':'UINT16','unit':'%','decode_status':'VERIFIED'},{'index':31,'key':'direct_circuit_pump','name':'Direktkreispumpe','category':'AO','status':'VERIFIED','scale':1,'datatype':'UINT16','unit':'%','decode_status':'VERIFIED','note':'Automatik-Ansteuerung; Messung V3/V4'},{'index':32,'key':'heating_circuit_0_pump','name':'Pumpe 0','category':'AO','status':'VERIFIED','scale':1,'datatype':'UINT16','unit':'%','decode_status':'VERIFIED','note':'Mischkreis:0 = AUS,1-100 = EIN (Ansteuerung)'},{'index':34,'key':'discharge_auger','name':'Austragungsschnecke','category':'DO','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 AUS, 1 EIN; Pelletfoerderung.'},{'index':35,'key':'stoker_auger','name':'Einschubschnecke','category':'DO','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 AUS, 1 EIN; Kesselstart.'},{'index':36,'key':'heating_circuit_0_mixer','name':'Mischer 0','category':'DO','status':'VERIFIED','scale':1,'datatype':'INT16','unit':None,'decode_status':'CORRELATED','note':'+1 AUF beobachtet; -1 ZU abgeleitet, noch offen'},{'index':38,'key':'ash_removal','name':'Entaschung Antrieb','category':'DO','status':'CORRELATED','scale':1,'datatype':'INT16','unit':None,'decode_status':'CORRELATED','note':'0 HALT, +/-1 aktiv; mechanische Richtung offen.'},{'index':39,'key':'air_slider_output','name':'Luftschieber Antrieb','category':'DO','status':'CORRELATED','scale':1,'datatype':'INT16','unit':None,'decode_status':'CORRELATED','note':'-1 ZU, 0 HALT, +1 AUF; Korrelation mit Index 18.'},{'index':40,'key':'ignition','name':'Zündung','category':'DO','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 AUS, 1 EIN; Kesselstart.'},{'index':41,'key':'transport_fan','name':'Pellet-Transportgebläse','category':'DO','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 AUS, 1 EIN; Vor-/Nachlauf zu Index 34.'},{'index':42,'key':'cleaning','name':'Reinigung (vorläufig)','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0/1 beobachtet; genaue Funktion offen.'},{'index':44,'key':'fault_signal','name':'Störungsmeld.','category':'DO','status':'VERIFIED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'VERIFIED','note':'0 = Stoerung,1 = keine Stoerung; RAW unveraendert'},{'index':51,'key':'direct_circuit_party','name':'Betriebsart DK','category':'DI','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 Schaltuhr,1 Tag,2 Nacht; Messung V4'},{'index':52,'key':'circuit_0_party','name':'Betriebsart MK','category':'DI','status':'CORRELATED','scale':None,'datatype':'UINT16','unit':None,'decode_status':'CORRELATED','note':'0 Schaltuhr,1 Tag,2 Nacht; Messung V4'},{'index':88,'key':'external_heat_temperature','name':'Fremdwärme','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':93,'key':'external_heat_valve_93','name':'UV-Fremdwärme','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':94,'key':'burner_interlock','name':'Brennerverbl.','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':95,'key':'thermostat_output','name':'Thermostat','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':96,'key':'thermostat_hot_temperature','name':'ThermostatHeiss','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':97,'key':'thermostat_cold_temperature','name':'Thermostat Kalt','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':98,'key':'external_0_1','name':'Extern 0/1','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':104,'key':'circulation_pump','name':'Zirkulationspu','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':108,'key':'external_heat_valve_108','name':'UV-Fremdwärme','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':118,'key':'smoke_detector_ok','name':'RauchmelderOK?','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':125,'key':'pressure_sensor','name':'Drucksensor','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':134,'key':'hot_water_bottom_temperature','name':'Boiler unten','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':135,'key':'cleaning_switch','name':'Schalter Reinig.','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':136,'key':'oil_gas_boiler','name':'Öl/Gaskessel','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':141,'key':'boost_input','name':'Hochsetz','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':142,'key':'boost_pump','name':'Pumpe Hochsetz','category':'AO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':143,'key':'fan_output','name':'Saugzuggebläse Ansteuerung','category':'AO','status':'CORRELATED','scale':1,'datatype':'UINT16','unit':'%','decode_status':'CORRELATED','note':'Korrelation mit Index 28; Prozent-Skala vorlaeufig.'},{'index':145,'key':'free_temperature_1','name':'Freie Temp.1','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':146,'key':'free_temperature_2','name':'Freie Temp.2','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':147,'key':'free_temperature_3','name':'Freie Temp.3','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':148,'key':'free_temperature_4','name':'Freie Temp.4','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':149,'key':'free_temperature_5','name':'Freie Temp.5','category':'AI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':150,'key':'position_input','name':'Position','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':151,'key':'zero_position','name':'Nullpunkt','category':'DI','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':152,'key':'revolver','name':'Revolver','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'},{'index':159,'key':'circuit_0_led','name':'LED MK 0','category':'DO','status':'CANDIDATE','scale':None,'datatype':'UINT16','unit':None,'decode_status':'UNKNOWN'}]
class Monitor:
    def __init__(self,uart,cfg):
        self.uart=uart; self.cfg=cfg; self.parser=Parser(); self.values={}; self.raw={}; self.seen={}; self.errors=ErrorLog(); self.frames=0; self.rx_bytes=0; self.last=None; self.bad_md=0
        self.heartbeat=time.ticks_ms(); self.mc_requests=0; self.batch_switches=0; self.recovery_requests=0; self.last_request=None
        self.link=None; self.outages=0; self.recoveries=0; self.started=time.ticks_ms(); self.stale_limit=self.cfg['interval']*3000+2000
        self.capture=Capture(); self.passive=False
        self.params={p['index']:p for p in cfg['parameters']}
        fixed=cfg['fixed_indices']; extra=[i for i in self.params if i not in fixed]
        self.batches=[fixed+extra[j:j+20-len(fixed)] for j in range(0,len(extra),20-len(fixed))]
        self.batch=0; self.batch_seen=set(); self.batch_started=None
        self.dwell=max(12000,cfg['interval']*2000+2000)
        self.full_limit=self.dwell*len(self.batches)+self.stale_limit
        self.fixed=set(fixed)
        self.normal_batches=self.batches; self.explore=None; self.explore_request=None; self.explore_stop=False; self.explore_data={}; self.explore_seq=0
    def explore_start(self,body):
        ids=body.get('indices'); interval=body.get('interval_s',1); duration=body.get('duration_s',120)
        if self.explore or self.explore_request or self.capture.active: raise ValueError('monitor busy')
        if not isinstance(ids,list) or not 1<=len(ids)<=20 or any(type(i) is not int or not 0<=i<=65535 for i in ids) or len(set(ids))!=len(ids): raise ValueError('indices')
        if type(interval) is not int or not 1<=interval<=5 or type(duration) is not int or not 10<=duration<=1800: raise ValueError('interval or duration')
        self.explore_request=(ids,interval,duration); self.explore_stop=False
        return {'queued':True}
    def explore_end(self):
        self.explore_request=None; self.explore_stop=True
        return {'stop_requested':True}
    def explore_status(self):
        now=time.ticks_ms(); e=self.explore
        return {'active':e is not None,'queued':self.explore_request is not None,'session':self.explore_seq,'indices':e[0] if e else [],'interval_s':e[1] if e else None,'remaining_ms':max(0,time.ticks_diff(e[2],now)) if e else 0,'values':{str(i):{'raw':v[0],'age_ms':time.ticks_diff(now,v[1])} for i,v in self.explore_data.items()} if e else {}}
    async def switch_explore(self,now):
        if self.explore_request and not self.capture.active:
            ids,interval,duration=self.explore_request; self.explore_request=None
            self.explore=(ids,interval,time.ticks_add(now,duration*1000)); self.explore_seq+=1
        elif self.explore and (self.explore_stop or time.ticks_diff(now,self.explore[2])>=0): self.explore=None
        else: return False
        self.explore_stop=False; self.explore_data={}; self.seen.clear(); self.raw.clear(); self.values.clear(); self.last=None; self.started=now; self.last_request=None; self.batch_started=None; self.batch=0
        self.batches=[self.explore[0]] if self.explore else self.normal_batches
        return True
    def finish_batch(self):
        for idx in self.batches[self.batch]:
            if idx not in self.batch_seen and idx not in self.fixed:
                name=self.params[idx]['name']; self.seen.pop(name,None); self.raw.pop(name,None); self.values.pop(name,None)
    def io_status(self,group=None):
        now=time.ticks_ms(); result={}
        for idx,spec in self.params.items():
            name=spec['name']; age=time.ticks_diff(now,self.seen[name]) if name in self.seen else None
            limit=self.stale_limit if idx in self.fixed else self.full_limit
            meta=next(x for x in CATALOG if x['index']==idx)
            if group and meta['category']!=group: continue
            result[name]={'index':idx,'raw':self.raw.get(name) if age is not None and 0<=age<=limit else None,'age_ms':age,'value':self.values.get(name) if age is not None and 0<=age<=limit else None}
        return {'profile':'aelt_full','batch':self.batch+1,'batches':len(self.batches),'dwell_ms':self.dwell,'values':result}

    def send(self,data):
        n=self.uart.write(data)
        if n: self.capture.add("TX",data[:n])
        return n
    async def run(self):
        try:
            while True:
                self.heartbeat=time.ticks_ms()
                now=self.heartbeat
                await self.switch_explore(now)
                if self.capture.active and time.ticks_diff(now,self.capture.deadline)>=0: self.capture.stop()
                passive=self.capture.active and self.capture.mode=="passive"
                if passive and not self.passive:
                    self.send(frame(b"ME")); self.passive=True; self.last=None; self.seen.clear(); self.raw.clear(); self.values.clear()
                elif not passive and self.passive:
                    self.passive=False; self.batch=0; self.batch_started=None; self.started=now; self.last=None; self.last_request=None; self.seen.clear(); self.raw.clear(); self.values.clear()
                limit=max(15000,self.cfg['interval']*3000+2000)
                rotate=not self.explore and not self.passive and self.batch_started is not None and time.ticks_diff(now,self.batch_started)>=self.dwell
                if rotate:
                    self.finish_batch(); self.batch=(self.batch+1)%len(self.batches)
                if not self.passive and (rotate or ((self.last is None or time.ticks_diff(now,self.last)>limit) and (self.last_request is None or time.ticks_diff(now,self.last_request)>limit))):
                    self.parser.buf=bytearray()
                    self.send(frame(b'ME'))
                    await asyncio.sleep_ms(200)
                    if self.capture.active and self.capture.mode=="passive": continue
                    self.batch_seen=set(); self.send(request(self.cfg['node'],self.batches[self.batch],self.explore[1] if self.explore else self.cfg['interval'])); self.batch_started=time.ticks_ms()
                    if rotate: self.batch_switches+=1
                    elif self.last_request is not None: self.recovery_requests+=1
                    self.last_request=time.ticks_ms(); self.mc_requests+=1
                if self.uart.any():
                    data=self.uart.read(256)
                    if data:
                        self.capture.add("RX",data)
                        self.rx_bytes+=len(data)
                        for svc,p in self.parser.feed(data):
                            self.frames+=1
                            if svc==b'IM':
                                self.errors.add(p)
                            elif svc==b'MD' and not self.passive:
                                if len(p)%5: self.bad_md+=1; continue
                                for j in range(0,len(p),5):
                                    idx=p[j+1]*256+p[j+2]
                                    if p[j]!=self.cfg['node'] or idx not in self.batches[self.batch]: continue
                                    self.batch_seen.add(idx)
                                    if self.explore:
                                        self.explore_data[idx]=(p[j+3]*256+p[j+4],time.ticks_ms()); self.last=time.ticks_ms()
                                        continue
                                    raw=p[j+3]*256+p[j+4]; spec=self.params[idx]; name=spec['name']; val=raw
                                    if spec.get('signed') and val>=32768: val-=65536
                                    if 'scale' in spec: val=round(val*spec['scale'],3)
                                    self.raw[name]=raw; self.values[name]=val; self.seen[name]=time.ticks_ms(); self.last=self.seen[name]
                age=time.ticks_diff(now,self.last if self.last is not None else self.started)
                if self.passive or self.explore: pass
                elif self.last is not None and time.ticks_diff(time.ticks_ms(),self.last)<=self.stale_limit:
                    if self.link is not True:
                        if self.link is False: self.recoveries+=1
                        self.link=True; ota.record('eta_up','valid MD')
                elif age>self.stale_limit and self.link is not False:
                    self.link=False; self.outages+=1; ota.record('eta_down','MD timeout')
                await asyncio.sleep_ms(20)
        finally:
            if not self.passive: self.send(frame(b'ME'))
    def status(self):
        now=time.ticks_ms(); limit=self.cfg['interval']*3000+2000
        def fresh(name):
            idx=next(i for i,p in self.params.items() if p['name']==name)
            return name in self.seen and 0<=time.ticks_diff(now,self.seen[name])<=(limit if idx in self.fixed else self.full_limit)
        age=None if self.last is None else time.ticks_diff(now,self.last)
        return {'eta_connected':not self.explore and age is not None and 0<=age<=limit,'eta_age_ms':age,'values':{p['name']:self.values.get(p['name']) if fresh(p['name']) else None for p in self.params.values()},'raw':{name:raw for name,raw in self.raw.items() if fresh(name)},'value_age_ms':{p['name']:time.ticks_diff(now,self.seen[p['name']]) if p['name'] in self.seen else None for p in self.params.values()}}
