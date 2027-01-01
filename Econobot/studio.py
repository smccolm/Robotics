"""Local, simulation-only server. No robot or purchasing interface."""
from aiohttp import web
import argparse,asyncio,json,time,math
from simulation import Plant, target
from design import *
from service import frames

def catalog():
    scene=json.loads((OUT/'scene.json').read_bytes())
    rev=json.loads((OUT/'release.json').read_bytes())
    for path,h in rev['files'].items():
        if digest(ROOT/path)!=h: raise ValueError("Changed file, verify and rebuild before serving "+path)
    return dict(**scene,motion=frames(),circuits=json.loads((OUT/'circuits.json').read_bytes()),verification=json.loads((OUT/'verification.json').read_bytes()),rev=rev['id'],trials=json.loads((OUT/'trials.json').read_bytes()),
        clearance=json.loads((OUT/'clearance.json').read_bytes()),route=[target(n/20)[:2] for n in range(601)],
        leads=[{k:v for k,v in l.items() if k!='path'} for l in json.loads((OUT/'leads.json').read_bytes())])
def app():
    data=catalog()
    sealed=json.loads((OUT/'release.json').read_bytes())
    def stamp(p):
        stat=p.stat()
        return stat.st_size,stat.st_mtime_ns
    inputs={ROOT/k:stamp(ROOT/k) for k in sealed['files']}
    inputs[OUT/'release.json']=stamp(OUT/'release.json')
    def current():
        return all(p.exists() and stamp(p)==s for p,s in inputs.items())
    async def ws(req):
        socket=web.WebSocketResponse(heartbeat=10)
        await socket.prepare(req)
        plant=Plant(data['budget']['grams'])
        state='stop'
        drive=(0,0,0)
        last=tick=time.monotonic()
        while not socket.closed:
            if not current():
                await socket.close(code=1012,message=b'Restart after rebuild')
                break
            left=max(.001,tick-time.monotonic())
            try:
                msg=await socket.receive(timeout=left)
                if msg.type!=web.WSMsgType.TEXT:break
                d=json.loads(msg.data)
                if d.get('reset'):plant=Plant(data['budget']['grams'],d.get('soc',.9))
                state=d['state']
                drive=d.get('drive',[0]*3)
                if len(drive)!=3 or any(not math.isfinite(v) or abs(v)>2.2 for v in drive):break
                last=time.monotonic()
            except asyncio.TimeoutError:pass
            now=time.monotonic()
            if now<tick:continue
            if state=='manual' and now-last>.35:state='stop'
            if state!='pause':
                for _ in range(2):plant.step(state,drive)
            tick=max(tick+.04,now)
            await socket.send_json(dict(**plant.sample(),state=state,rev=data['rev']))
        return socket
    @web.middleware
    async def headers(req,handler):
        if not current():raise web.HTTPServiceUnavailable(text='E1 files changed. Verify, seal and restart the studio.')
        res=await handler(req)
        if not res.prepared:
            res.headers['Cache-Control']='no-store'
            if req.path.endswith('.js'):res.content_type='text/javascript'
        return res
    a=web.Application(middlewares=[headers])
    a.router.add_get('/drive',ws)
    async def info(req):return web.json_response(data)
    a.router.add_get('/api',info)
    def serve(url,path):
        if not path.is_file():raise FileNotFoundError(path)
        async def send(req):return web.FileResponse(path)
        a.router.add_get(url,send)
    serve('/',ROOT/'web/index.html')
    three=ROOT.parent/'Simulation/node_modules/three'
    for name in ['three.module.min.js','three.core.min.js']:
        serve('/'+name,three/'build'/name)
    for f in ('controls/OrbitControls','environments/RoomEnvironment','utils/BufferGeometryUtils'):
        serve('/'+f.split('/')[1]+'.js',three/'examples/jsm'/(f+'.js'))
    for p in (ROOT/'web').iterdir():
        if p.is_file():serve('/'+p.name,p)
    for folder in [CAD,OUT]:
        for f in folder.iterdir():
            if f.is_file():serve('/'+folder.name+'/'+f.name,f)
    return a
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--port',type=int,default=8791)
    web.run_app(app(),host='127.0.0.1',port=args.parse_args().port)
