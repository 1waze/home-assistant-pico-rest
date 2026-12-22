import asyncio,network,machine,json,gc,time,binascii
from eta_monitor import Monitor
from rest_server import REST
VERSION='0.4.7'
from eta_monitor import CATALOG
import ota_manager as ota
with open('/config.json') as f: cfg=json.load(f)
# AELT catalogue plus AEL index 23; retain existing names/scales.
PROFILE='aelt_full'
ALL_IDS=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 30, 31, 32, 34, 35, 36, 38, 39, 40, 41, 42, 44, 51, 52, 88, 93, 94, 95, 96, 97, 98, 104, 108, 118, 125, 134, 135, 136, 141, 142, 143, 145, 146, 147, 148, 149, 150, 151, 152, 159]
FIXED=[19, 20, 21, 22, 23, 24, 28, 30, 31, 32, 36, 44, 143]
p=[]
for x in CATALOG:
    spec={'index':x['index'],'name':x['key']}
    if x['scale'] is not None:
        spec['signed']=x['datatype']=='INT16'
        spec['scale']=x['scale']
    p.append(spec)
cfg['parameters']=p
cfg['fixed_indices']=FIXED
assert 1<=cfg['interval']<=255 and 0<=cfg['node']<=255
assert len(set(x['name'] for x in p))==len(p)
uart=machine.UART(cfg['uart'],baudrate=cfg['baud'],bits=8,parity=None,stop=1,tx=machine.Pin(cfg['tx']),rx=machine.Pin(cfg['rx']),rxbuf=4096,timeout=0)
mon=Monitor(uart,cfg); nic=network.WIZNET5K(); start=time.ticks_ms()
net={'connected':False,'outages':0,'recoveries':0,'restarts':0,'ip':None,'listener':False}
server=None

def info(): return {'api':'pico-rest','api_version':1,'device_id':'eta-'+binascii.hexlify(machine.unique_id()).decode(),'device_type':'eta_gateway','device_name':'HSZ ETA Gateway','manufacturer':'HSZ-IT','firmware':VERSION,'auth':{'write':'bearer'},'security':{'secrets_external':True,'secrets_migration':False},'device':'HSZ ETA Gateway','version':VERSION,'release':'RC1','hardware':'W5100S-EVB-Pico','network':'ethernet','read_only':True,'monitor_profile':PROFILE,'capabilities':['monitor','diagnostics','errors','ota','reboot','rollback','ethernet_recovery','rs232_recovery','rs232_capture','aelt_full_io','ota_stream','monitor_explore']}
def status():
    s=mon.status(); s['errors']=mon.errors.summary(); s.update({'version':VERSION,'ip':nic.ifconfig()[0],'ethernet_connected':nic.isconnected(),'uptime_s':time.ticks_diff(time.ticks_ms(),start)//1000}); s['system']={'ip':s['ip'],'firmware':VERSION,'free_mem':gc.mem_free(),'ethernet':{'connected':s['ethernet_connected']}}; return s
def diagnostics():
    gc.collect(); return {'free_mem':gc.mem_free(),'rx_bytes':mon.rx_bytes,'frames':mon.frames,'parser_errors':mon.parser.errors,'bad_md':mon.bad_md,'active_clients':rest.active,'parser_buffer':len(mon.parser.buf),'reset_cause':machine.reset_cause(),'running':ota.running,'mc_requests':mon.mc_requests,'batch_switches':mon.batch_switches,'recovery_requests':mon.recovery_requests,'watchdog':ota.wdt is not None,'eta_outages':mon.outages,'eta_recoveries':mon.recoveries,'network':dict(net)}
with open('/ota_token.txt') as f: token=f.read().strip()
assert len(token)>=32
rest=REST({'/api/info':info,'/api/explore/status':mon.explore_status,'/api/status':status,'/api/io':mon.io_status,'/api/io/catalog':lambda:CATALOG,'/api/io/di':lambda:mon.io_status('DI'),'/api/io/ai':lambda:mon.io_status('AI'),'/api/io/do':lambda:mon.io_status('DO'),'/api/io/ao':lambda:mon.io_status('AO'),'/api/config':lambda:cfg,'/api/diagnostics':diagnostics,'/api/errors':mon.errors.status,'/api/update/status':ota.status,'/api/update/events':lambda:{'events':ota.events()},'/api/capture/status':mon.capture.status,'/api/capture/stats':mon.capture.status},token,mon.capture,mon)
async def critical(coro, name):
    try:
        await coro
        if name != 'trial_guard': raise RuntimeError(name+' stopped')
    except Exception as exc:
        ota.record('task_error',name+': '+str(exc)[:120])
        machine.reset()
async def supervise():
    while True:
        if time.ticks_diff(time.ticks_ms(),mon.heartbeat)>4000:
            ota.record('heartbeat_timeout','monitor'); machine.reset()
        if ota.wdt: ota.wdt.feed()
        await asyncio.sleep_ms(500)
async def close_listener():
    global server
    if server is not None:
        server.close()
        await asyncio.wait_for(server.wait_closed(),3)
        server=None
    net['listener']=False

async def ethernet():
    global server
    down=time.ticks_ms(); last_retry=down; known=None
    nic.active(True)
    while True:
        now=time.ticks_ms()
        connected=nic.isconnected()
        ip=nic.ifconfig()[0] if connected else None
        connected=bool(connected and ip and ip!='0.0.0.0')
        if connected:
            if server is None or ip!=net['ip']:
                await close_listener()
                server=await asyncio.start_server(rest.handle,'0.0.0.0',cfg['port'])
                net['listener']=True
            if known is not True:
                if known is False: net['recoveries']+=1
                ota.record('ethernet_up',ip)
            known=True; net['connected']=True; net['ip']=ip
            down=now; last_retry=now
        else:
            if known is True or (known is None and time.ticks_diff(now,down)>=30000):
                known=False; net['outages']+=1; ota.record('ethernet_down','link or IP unavailable')
            net['connected']=False
            if time.ticks_diff(now,down)>=30000 and time.ticks_diff(now,last_retry)>=30000 and not rest.busy:
                await close_listener()
                nic.active(False)
                await asyncio.sleep_ms(500)
                nic.active(True)
                net['restarts']+=1; last_retry=time.ticks_ms()
        await asyncio.sleep_ms(500)

async def main():
    asyncio.create_task(critical(mon.run(),'monitor'))
    asyncio.create_task(critical(ota.trial_guard(),'trial_guard'))
    asyncio.create_task(critical(ethernet(),'ethernet'))
    await supervise()
asyncio.run(main())
