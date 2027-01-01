"""Fixed-step four-contact planar dynamics, with independent rotors and signed encoders."""
from math import cos,sin,pi,tanh,sqrt
from design import *
from firmware.control import Regulator,clamp
from budget import budget

# Quintic starts and stops on the square, a midpoint rotation and a closed curved return.
def target(t):
    t=t%30
    def ramp(v):
        v=min(1.,max(0.,v));return v**3*(10-15*v+6*v*v)
    if t<5:return .57*ramp(t/5),0.,0.,'Straight'
    if t<10:return .57,.45*ramp((t-5)/5),0.,'Strafe'
    if t<17:return .57,.45,ramp((t-10)/7)*2*pi,'Pivot'
    u=ramp((t-17)/13)
    return .57*(1-u)**2*(1+2*u)-.28*3*u*u*(1-u),.45*(1-u**3)+.19*3*u*(1-u)**2,2*pi,'Curve'

class Plant:
    def __init__(self,mass,charge=1,scale=1.,mu=None):
        self.c=c=CONFIG
        self.m=mass/1000
        self.iz=self.m*.0062
        self.ctrl=Regulator(c)
        self.x=self.y=self.yaw=self.f=self.s=self.r=self.t=self.energy=self.distance=0.
        self.w=[0.]*4;self.rot=[0.]*4;self.th=[0.]*4;self.ic=[0.]*4
        self.old=[0]*4;self.counts=[0]*4
        self.soc=charge;self.volts=c['rail'];self.amps=0;self.phase='Ready'
        self.u=[0.]*4;self.scale=scale;self.trail=[];self.temp=[22.]*4
        self.mu=mu or c['friction'];self.lock=False;self.peak=0.;self.bad=0
        self.vectors=[(-a*b,-b) for _,a,b in STATIONS]
    def reference(self):
        x,y,b,self.phase=target(self.t)
        u,v,z,_=target(self.t+.02)
        dx=clamp((u-x)*50+4*(x-self.x),.24)
        dy=clamp((v-y)*50+4*(y-self.y),.24)
        dr=clamp(((z-b+pi)%(2*pi)-pi)*50+4*((b-self.yaw+pi)%(2*pi)-pi),2.1)
        return (dx*cos(self.yaw)+dy*sin(self.yaw),dy*cos(self.yaw)-dx*sin(self.yaw),dr)
    def step(self,mode='course',cmd=(0.,0.,0.)):
        if mode=='course':cmd=self.reference()
        else:self.phase=mode.title()
        ticks=[round(a*self.ctrl.ticks) for a in self.rot]
        self.counts=[x-y for x,y in zip(ticks,self.old)];self.old=ticks
        self.u=self.ctrl.update(cmd,self.counts,self.volts)
        if mode=='stop':self.ctrl.duty=self.u=[0.]*4
        for _ in range(10):self.integrate(.002)
        if round(self.t*50)%4==0:
            self.trail.append((self.x,self.y))
            self.trail=self.trail[-380:]
    def integrate(self,dt):
        c=self.c
        R=c['vref']/c['stallA']
        ke=(c['vref']-R*c['idleA'])*60/(2*pi*c['rpm'])
        kt=c['stallNm']/(c['stallA']-c['idleA'])
        k=self.ctrl.k;r=self.ctrl.radius
        traction=self.mu*self.m*9.80665/(4*sqrt(2))
        openV=c['rail']  # the bank regulates until cutoff
        current=(c['logicW']+(c['cameraPeakW'] if self.t%1.0<.08 else c['cameraW']))/max(self.volts,3.4)
        fx=fy=mz=0.
        for i,(lat,turn) in enumerate(self.vectors):
            w=self.w[i];u=self.u[i]
            amp=(u*self.volts-ke*w*(1+(i-1.5)*.012))/(R+c['bridgeR']) if u else 0.
            current+=max(0,u*amp)
            self.ic[i]=amp
            self.temp[i]+=(amp**2*R-(self.temp[i]-22)/32)*dt/6.5
            mtr=kt*(amp-c['idleA']*tanh(w/.65))
            slip=r*w-self.f-lat*self.s-turn*k*self.r
            force=traction*tanh(13*slip/traction)
            # journal and rolling losses oppose wheel motion
            torque=mtr-r*(force+self.m*9.81*c['rolling']*.25*tanh(w/.42))
            self.w[i]=0 if self.lock else w+torque/.000093*dt
            self.rot[i]+=self.w[i]*dt
            old=self.th[i]
            self.th[i]=self.rot[i]+clamp(old-self.rot[i],c['lashDeg']*pi/360)
            # Approximate loss of traction through play on reversal.
            if self.th[i]==old and abs(self.w[i])>.1:force=0
            fx+=force;fy+=lat*force;mz+=turn*k*force
        self.amps=current
        self.volts=openV-current*c['leadR']*self.scale
        if current>c['portLimit']:self.ctrl.fault='5 V port overload'
        self.soc=max(0.,self.soc-openV*current*dt/(3600*c['ratedWh']*c['usable']))
        if self.soc==0:self.ctrl.fault='Depleted'
        self.peak=max(self.peak,openV*current)
        self.energy+=openV*current*dt/3600
        f,s=self.f,self.s
        self.f+=(fx/self.m+self.r*s-.08*f)*dt
        self.s+=(fy/self.m-self.r*f-.4*s)*dt
        self.r+=(mz/self.iz-.35*self.r)*dt
        self.yaw+=self.r*dt
        self.x+=(cos(self.yaw)*self.f-sin(self.yaw)*self.s)*dt
        self.y+=(sin(self.yaw)*self.f+cos(self.yaw)*self.s)*dt
        self.distance+=dt*sqrt(self.f**2+self.s**2)
        self.t+=dt
    def sample(self):
        return dict(t=self.t,pose=[self.x,self.y,self.yaw],phase=self.phase,v=[self.f,self.s,self.r],
            angles=self.th,rpm=[w*30/pi for w in self.w],ticks=self.counts,current=self.ic,duty=self.u,
            amps=self.amps,volts=self.volts,power=self.c['rail']*self.amps,wh=self.energy,peak=self.peak,
            soc=self.soc,dist=self.distance,temperature=self.temp,fault=self.ctrl.fault)

def study(b):
    runs=[]
    for name,fn,options in [
        ('Drive loop',None,{}),('Forward',(.19,0,0),{}),('Strafe',(0,.19,0),{}),
        ('Pivot',(0,0,1.4),{}),('Idle',(0,0,0),{}),('Smooth floor',None,dict(mu=.27)),
        ('Reduced charge',None,dict(charge=.28,scale=2)),('Locked shafts',(.20,0,0),{})]:
        p=Plant(b['grams'],**options)
        p.lock=name=='Locked shafts'
        low=6;maxA=err=0;odometry=0
        for i in range(1500):
            p.step('course' if fn is None else 'manual',fn)
            low=min(low,p.volts);maxA=max(maxA,p.amps)
            odometry+=sum(p.counts)/p.ctrl.ticks*p.ctrl.radius/4
            if fn is None:
                x,y,*_=target(p.t)
                err=max(err,1000*sqrt((p.x-x)**2+(p.y-y)**2))
            if p.ctrl.fault:break
        runs.append(dict(name=name,seconds=round(p.t,3),meanW=p.energy*3600/p.t,peakW=p.peak,
           peakA=maxA,lowV=low,fault=p.ctrl.fault,metres=p.distance,peakError=err,
           encoderForward=odometry,minutes=None if p.ctrl.fault else options.get('charge',1)*CONFIG['ratedWh']*CONFIG['usable']/(p.energy*3600/p.t)*60))
    return runs
if __name__=='__main__':
    runs=study(budget())
    for r in runs:print(r['name'],*[round(r[k],3) for k in ['seconds','meanW','peakW','peakA','metres','peakError']],r['fault'])
    save(OUT/'trials.json',runs)
