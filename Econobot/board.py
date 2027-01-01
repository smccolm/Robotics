from geometry import *
Z=CONFIG['boardZ']
TOP=Z+1.6
SX=-21.57
PX=TOP+11.98
S1=(27.23,-16.38)
servo_y=[S1[1]+2.54*j for j in range(4)]+[1.91+2.54*j for j in range(4)]
def sig(i,j):return (SX+2.54*([0,2,8,10][i]+j),11.6)
def rail(i,gnd):return (SX+2.54*(i+(9 if gnd else 0)),15.3)
def term(i,j):return (-17.78+(2*i+j)*5.08,-26.75,TOP+4.2)
CARD=dict(group='control',node='card')
PICO=dict(group='control',node='pico')
components=[]
def record(ref,kind,p,board='5329',basis='photo'):
    components.append(dict(ref=ref,package=kind,board=board,position=list(p),basis=basis))
def mark(text,x,y,z,w,mat='ivory',angle=0,node='card',group='control',R=None):
    import os
    os.environ['MPLCONFIGDIR']=str(CACHE)
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    import shapely
    key='ink'+str(w)+text
    if key not in meshes:
        outlines=TextPath((0,0),text,size=1,prop=FontProperties(family='DejaVu Sans',weight='bold'))
        polys=[shapely.Polygon(p).buffer(0) for p in outlines.to_polygons()]
        triangles=shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.symmetric_difference_all(polys)))
        v=shapely.get_coordinates(shapely.orient_polygons(triangles)).reshape(-1,4,2)[:,:3]
        v=(v-(v.min((0,1))+v.max((0,1)))/2)*w/np.ptp(v[:,:,0])
        pack(key,np.concatenate([v,np.zeros((*v.shape[:2],1))],axis=2))
    put(text,key,mat,(x,y,z),rot('z',angle) if R is None else R,group,node)
def trace(pts,z,width,opts):
    from shapely.geometry import LineString
    import shapely
    p=LineString(pts).buffer(width/2,quad_segs=3)
    t=shapely.get_parts(shapely.constrained_delaunay_triangles(p))
    v=shapely.get_coordinates(shapely.orient_polygons(t)).reshape(-1,4,2)[:,:3]
    k='copper'+str(len(meshes))
    pack(k,np.concatenate([v,np.full((*v.shape[:2],1),z)],axis=2))
    put('Masked route',k,'trace',**opts)
def passive(ref,x,y,length=1.55,angle=0,kind='MLCC',pico=False):
    a=rot('z',angle);z=PX+.022 if pico else TOP+.022
    u=a[:,0]; opts=PICO if pico else CARD
    record(ref,kind,(x,y,z),'Pico WH' if pico else '5329')
    w=length*.51;h=length*(.39 if kind=='MLCC' else .23)
    mat={'R':'case','MLCC':'ceramic','LED':'white','inductor':'dark','diode':'black'}[kind]
    o=np.array((x,y,z+.05+h/2))
    box(ref,mat,o,(length*.72,w,h),.075*length,a,**opts)
    for side in [-1,1]:
        box(ref+' termination','zinc',o+side*.43*length*u,(length*.145,w+.028,h+.014),.037*length,a,**opts)
        box(ref+' wetting','steel',o+side*.48*length*u-[0,0,h*.37],(length*.34,w+.11,h*.30+.09),.046*length,a,**opts)
    if kind=='LED':box(ref+' lens','led',o+[0,0,h*.5],(length*.37,w*.84,h*.32),.07,a,**opts)
def pkg(ref,x,y,w,l,h,n,pitch,label,angle=0,pico=False,quad=False):
    a=rot('z',angle);z=PX+.025 if pico else TOP+.025
    opts=PICO if pico else CARD
    record(ref,('QFN ' if quad else 'IC ')+str(n*(4 if quad else 2)),(x,y,z),'Pico WH' if pico else '5329')
    o=np.array([x,y,z])
    box(ref,'black',o+[0,0,h/2+.10],(w,l,h),min(.13,.11*h),a,**opts)
    cyl(ref+' pin 1','dark',o+a@[-.38*w,-.33*l,h+.105],min(.18,w*.067),.01,**opts)
    if label:mark(label,x,y,z+h+.112,min(w*.69,len(label)*.53),mat='zinc',angle=angle,node=opts['node'])
    for j in range(4 if quad and w==l else 2):
        b=a@rot('z',j*(90 if quad else 180))
        for i in range(n):
            p=o+b@[(i-(n-1)/2)*pitch,l/2,0]
            if quad:
                box(ref+' land','zinc',p+b@[0,.04,.076],(pitch*.51,.36,.13),.026,b,**opts)
            else:
                # A three-leg formed lead with a solder toe.
                for y1,z1,dy,dz in [(.18,h*.43,.44,.13),(.392,h*.24,.146,h*.44),(.61,.096,.52,.15)]:
                    box(ref+' lead','steel',p+b@[0,y1,z1],(pitch*.48,dy,dz),.041,b,**opts)
                box(ref+' solder','zinc',p+b@[0,.68,.047],(pitch*.63,.72,.095),.044,b,**opts)
def connector(x,y,z,top=False):
    # Two separate contact tunnels, open inspection slots, visible crimp barrels.
    sign=1 if top else -1
    r=rot('z',0) if top else rot('x',180)
    o=np.array([x,y,z])
    def shell():
        h=block(0,0,6.85,5.03,2.46,13.7,.22)
        for u in [-1.27,1.27]:
            h=h.cut(block(u,0,6.83,1.46,1.38,14,.24),
                    block(u,-.95,7,1.27,1.15,3.12,.09))
        return h
    put('M20 socket',shape('M20pair',shell),'black',o,r,**CARD)
    for i,u in enumerate((-1.27,1.27)):

        # Spring cage runs around the mated square post.
        cage=lambda:block(0,0,0,1.36,1.27,7,.18).cut(block(0,0,0,.83,.83,8,.12))
        put('M20 cage',shape('cage',cage),'gold',o+r@[u,0,3.68],r,**CARD)
        cyl('Crimp','zinc',o+r@[u,0,9.23],.594,4.11,r,.41,.055,**CARD)
        cyl('Crimp conductor','copper',o+r@[u,0,10.42],.175,6.56,r,**CARD)
def pcb():
    pads=[(SX+j*2.54,y) for j in range(14) for y in (11.6,15.3,19)]
    pins=[(S1[0]+i*2.54,y) for i in (-1,0,1) for y in servo_y]
    vin=[(-29.30+i*2.54,-8.3) for i in range(3)]
    rows=[(sig(i,0),sig(i,1)) for i in range(4)]
    rows.extend((rail(i,j),rail(i+1,j)) for j in (False,True) for i in (0,2))
    rows.append(((SX+4*2.54,11.6),(SX+5*2.54,11.6)))
    legs=[(-6.85+(j-9.5)*2.54,y) for y in [6.41,24.19] for j in range(20)]
    thru=[(term(i,j)[0],-22.2) for i in range(4) for j in range(2)]+[(-27.9,y) for y in [-18.35,-13.27]]
    vias=[(-19+i*1.45,2.64) for i in range(16)]+[(i,-17.83) for i in [-17,-12,-1,3,10,14]]
    board=soften(block(0,0,Z+.8,64.5,53.5,1.6,1.3),.09)
    holes=[]
    for coords,r in [(MOUNTS,1.65),(pads+pins+legs+vin,.51),(thru,.69),(vias,.18)]:
        holes.extend(hole(x,y,Z-1,r,4) for x,y in coords)
    board=board.cut(*holes)
    pack('5329',tri(board))
    put('5329 · carrier','5329','mask',**CARD)
    for x,y in pads+legs+pins+vin+thru+vias:
        via=(x,y) in vias
        outer,inner=(.32,.18) if via else (1.18,.69) if (x,y) in thru else (.89,.51)
        for z in (Z-.016,TOP+.016):
            cyl('Annulus','trace' if via else 'zinc',(x,y,z),outer,.032,bore=inner,**CARD)
        cyl('Plating','copper',(x,y,Z+.8),inner,1.6,bore=inner-.033,**CARD)
        if (x,y) in legs+pins+thru+vin:
            if (x,y) not in pins+vin:
                box('Terminal post','zinc',(x,y,Z+.27),(.65,.65,3.7),.045,**CARD)
            cyl('Fillet','steel',(x,y,Z-.39),outer*.94,.784,bevel=.25,**CARD)
    for x,y in MOUNTS:
        for z in [TOP+.012,Z-.012]:cyl('Mount land','FR4',(x,y,z),2.51,.024,bore=1.65,**CARD)
    for pair in rows:
        for x,y in pair:
            box('Header','black',(x,y,Z-1.27),(2.52,2.52,2.54),.16,**CARD)
            box('Tin contact','zinc',(x,y,Z-2.665),(.64,.64,11.43),.06,**CARD)
            cyl('Solder','steel',(x,y,TOP+.32),.87,.64,bevel=.26,**CARD)
        connector(pair[0][0]+1.27,pair[0][1],Z-2.54)
    for x,y in pins+vin:
        box('Pin moulding','black',(x,y,TOP+1.27),(2.535,2.535,2.54),.22,**CARD)
        box('Servo post','gold',(x,y,TOP+2.56),(.64,.64,11.2),.075,**CARD)
    connector(S1[0]+1.27,S1[1],TOP+2.54,True)
    for i in range(8):terminal(term(i//2,i%2)[0],-22.88,0,CARD)
    for y in [-18.35,-13.27]:terminal(-28.36,y,-90,CARD)
    for i in range(4):record('M'+str(i+1),'5.08 mm 2P',(term(i,0)[0]+2.54,-22.88,TOP))
    record('VIN','5.08 mm 2P',(-28.36,-15.81,TOP))
    record('S1–8','2 × 3 by 4 servo headers',(S1[0],S1[1],TOP))
    box('Switch','black',(-24.58,-23.97,TOP+2.34),(7.74,5.38,4.68),.34,**CARD)
    box('Switch cover','steel',(-24.58,-23.97,TOP+4.67),(7.54,5.26,.31),.095,**CARD)
    for x in [-27.31,-21.85]:
        cyl('Rivet','dark',(x,-22.3,TOP+4.89),.48,.14,bevel=.04,**CARD)
    box('Isolate','orange',(-26.2,-27.9,TOP+2.5),(3.05,3.4,2.81),.24,**CARD)
    for j in range(4):box('Knurl','case',(-27.1+j*.6,-29.56,TOP+2.5),(.245,.3,2.5),.095,**CARD)
    record('SW1','slide',(-24.58,-23.6,TOP))
    populate()
    pico()

def populate():
    for i,x in enumerate([-9.7,5.4]):
        pkg('Bridge '+str(i+1),x,-12.76,5,4.38,1.3,8,.65,'H%d'%(i+1))
        for j,(dx,y,a) in enumerate([(-1.7,-8.42,90),(-1.64,-4.91,0),(.95,-6.38,90),(1.77,-8.62,0),(2,-3.8,0)]):
            passive('C'+str(1+j+5*i),x+dx,y,1.6 if j!=2 else 2.2,a)
        for j in range(6):
            x0=x+(j-2.5)*.65
            trace([(x0,-15.6),(x0,-16.35),(x0+(j-2.5)*.59,-17.2),(x0+(j-2.5)*.59,-18.9)],TOP+.009,.18,CARD)
        for j in range(3):
            y=1.2-j*.49
            trace([(x-1+j,-10),(x-1+j,y-2),(x+j+1,y),(19+j*.5,y)],TOP+.009,.16,CARD)
    for j,(x,y) in enumerate([(-17.92,-15.1),(-17.92,-10.49),(-2.45,-15.04),(-2.45,-10.72),(-20.42,-5.2)]):
        pkg('Q'+str(j+1),x,y,2.77,1.43,.89,1,1,'',0)
        for dx in (-.95,.95):box('Tab','zinc',(x+dx,y-1.1,TOP+.16),(.46,.77,.28),.06,**CARD)
    passive('Power LED',-28.68,.81,1.87,0,'LED')
    for i,(x,y) in enumerate([(-23.79,-1.04),(-24.5,-4.76),(-20.23,-1.55),(-13.64,-14.48),
         (-13.94,-6.5),(-12.22,-1.56),(-8.87,-1.72),(-6.52,-2),(.93,-14.74),
         (2.52,-1.5),(7.33,-1.54),(10.25,-11.93),(10.5,-5.01),(21.2,7)]):
        passive('R'+str(i+1),x,y,1.32,0,'R' if i%3 else 'MLCC')
    for j in range(2):
        for k in range(3):box('Address strap','zinc',(13.1+j*1.72,-16.15+1.6*k,TOP+.049),(1.1,1.11,.087),.037,**CARD)
    for j in range(14):
        y=(j-6.5)*.65
        trace([(21.48,y),(22.0,y),(23.26,y*1.94)],TOP+.014,.17,CARD)
    pkg('PWM',18.19,0,9.72,4.51,1.12,14,.65,'PCA9685',90)
    for y in (6.41,24.19):
        def socket():
            s=block(0,0,4.25,50.92,2.53,8.5,.22)
            return s.cut(*(block((j-9.5)*2.54,0,5.11,1.07,1.07,8.1,.1) for j in range(20)))
        put('Pico receptacle',shape('female20',socket),'black',(-6.85,y,TOP),**CARD)
        for j in range(20):
            x=-6.85+(j-9.5)*2.54
            for sign in (-1,1):box('Socket spring','gold',(x+.436*sign,y,TOP+4.8),(.16,.85,7.1),.064,**CARD)
            box('Male insulator','case',(x,y,TOP+9.75),(2.54,2.51,2.5),.23,**PICO)
            box('Header post','gold',(x,y,TOP+7.52),(.64,.64,10.29),.055,**PICO)
            cyl('Solder cone','steel',(x,y,PX+.257),.81,.509,bevel=.216,**PICO)
            cyl('Header shoulder','gold',(x,y,PX+.033),.918,.064,bore=.46,**PICO)
    for j,n in enumerate((37,36,35,34,32,31,30,29,27,26,25,24,22,21)):
        mark(str(n),SX+2.54*j,20.94,TOP+.055,1.21,angle=90)
    for j,y in enumerate(servo_y):
        mark(str(j+1),23.06,y,TOP+.046,.67)
    for x,y,t in [(-24,15.3,'+V'),(14.45,15.3,'0V'),(-27,15.3,'USB'),(24.9,-19.47,'SIG'),
                  (27.25,-19.47,'V'),(29.75,-19.47,'GND'),(-30,-20.3,'ON')]:
        mark(t,x,y,TOP+.051,min(len(t)*.92,2.13),angle=90)
    mark('Kitronik',24.1,17.25,TOP+.046,8.43,angle=90)
    mark('Pico Robotics Board',-.3,3.95,TOP+.054,23.9)
    mark('Kitronik',0,-8.3,Z-.044,29,R=rot('x',180))
    mark('Pico Robotics Board   5329',0,-.9,Z-.044,30,R=rot('x',180))

def pico():
    # Perimeter, mounting holes, USB, LED and BOOTSEL from the Pico W AP214.
    # Replace the solid envelopes for ICs and magnetics with populated packages.
    if not (CACHE/'pico.npz').exists():
        np.savez(CACHE/'pico.npz',**{str(i):tri(o) for i,o in enumerate(supplier('wifi').Solids())})
    for k,v in np.load(CACHE/'pico.npz').items():
        i=int(k)
        if i in (15,16,17,23):continue
        mat={0:'pico',1:'mask',2:'pico',3:'zinc',4:'white',5:'zinc',6:'led',7:'white',
             8:'zinc',9:'black',18:'steel',19:'steel',20:'steel',21:'steel',22:'ivory'}.get(i,'gold')
        pack('pi'+k,v)
        put('SC0919 · '+k,'pi'+k,mat,(18.65,4.8,PX),rot('z',90),**PICO)
    for name in ['USB Micro-B','ACT LED','BOOTSEL']:
        idx={'USB Micro-B':8,'ACT LED':4,'BOOTSEL':22}[name]
        pos=(np.array(meshes['pi'+str(idx)][2])+meshes['pi'+str(idx)][3])/2
        record(name,'factory',np.array([18.65,4.8,PX])+rot('z',90)@pos,'Pico WH','STEP')
    # WH top-side positions digitised from the populated 51 x 21 mm reference.
    # Pixel X points towards the USB socket. The assembled board faces -X.
    def xy(u,v):return 18.65-(u-115)*51/734,4.8+(v-223)*21/302
    def ink(t,u,v,w,ang=180,level=.047,mat='ivory'):
        mark(t,*xy(u,v),PX+level,w,mat,ang,'pico')
    for j in range(20):
        for sign in (-1,1):
            x=-6.85+(j-9.5)*2.54
            y=15.3+8.89*sign
            box('Pin tick','white',(x,y-sign*1.23,PX+.046),(.63,.14,.033),.015,**PICO)
    for j in range(12):
        u=470+j*6.6
        for sign in (1,-1):
            v=374+sign*50
            x1=441+j*11
            trace([xy(u,v),xy(u,v+sign*(5+min(j,11-j)*2)),xy(x1,374+sign*102)],PX+.025,.145,PICO)
    for i in range(6):
        trace([xy(553,325+7*i),xy(560+i*6.4,325+7*i),xy(598+6*i,282+6*i),xy(720,282+6*i)],PX+.025,.135,PICO)
        trace([xy(392,350+i*7),xy(424,350+i*7),xy(457,324+i*7)],PX+.026,.12,PICO)
    for j in range(8):
        for dx in (-1,1):
            x,y=xy(307+dx*84,290+j*23)
            cyl('RF stitch','gold',(x,y,PX+.038),.155,.022,bore=.083,**PICO)
    pkg('RP2040',*xy(505,373),7,7,.93,14,.4,'RP2040',90,True,True)
    pkg('QSPI',*xy(608,325),3.01,1.98,.73,4,.58,'',90,True,True)
    pkg('DC/DC',*xy(693,406),3.95,3.02,.95,5,.65,'B25',90,True,True)
    for ref,px,py,w,l,h,metal in [('RF shield',306,373,10.4,12.1,1.72,'steel'),
                                ('Crystal',413,306,2.4,3.1,.91,'zinc')]:
        x,y=xy(px,py)
        record(ref,'can',(x,y,PX),'Pico WH')
        box(ref+' seam',metal,(x,y,PX+.205),(w+.16,l+.16,.34),.125,**PICO)
        box(ref,metal,(x,y,PX+.024+h/2),(w,l,h),.22,**PICO)
    ink('AE120',412,306,1.96,90,.945,'case')
    ink('RP2-B2   22/05',532,373,4.18,90,1.07,'zinc')
    # 3-pin SH debug connector on the WH variant.
    x,y=xy(406,411)
    record('DEBUG','SH-3',(x,y,PX),'Pico WH')
    jack=lambda:block(0,0,1.45,3.29,5.75,2.88,.21).cut(block(0,0,2.22,2.34,4.58,2.88,.13))
    put('SWD receptacle',shape('SWD3',jack),'white',(x,y,PX+.025),**PICO)
    for j in (-1,0,1):
        box('SWD pin','gold',(x,y+j,PX+1.64),(.26,.24,1.68),.055,**PICO)
        box('SWD tab','zinc',(x-2.05,y+j,PX+.24),(.82,.37,.41),.085,**PICO)
    supplements=[(128,355,.82,90),(128,393,.82,90),(172,354,.82,90),(172,392,.82,90),
       (554,306,1.21,90),(572,308,.83,90),(578,365,.89,0),(579,383,.96,0),
       (580,404,1.02,0),(579,418,1.02,0),(613,402,2.5,90),(639,402,2.5,90),
       (744,401,2.57,90),(581,445,1.29,0),(641,450,1.64,90),(654,376,.78,90),
       (623,440,.83,0),(436,375,.61,0),(398,339,.66,0),(417,339,.63,0),
       (438,350,.75,0),(435,358,.73,0),(431,468,.78,0),(558,435,.75,90),
       (754,329,.61,90),(725,434,.69,0),(736,323,.64,90),(629,337,.74,90)]
    for i,(u,v,w,a) in enumerate(supplements):
        passive('WH-%02d'%i,*xy(u,v),w,a,'R' if i in (5,7,14,15,16,21,22,23,24,25,26,27) else 'MLCC',True)
    passive('L1',*xy(694,459),2.95,0,'inductor',True)
    passive('D1',*xy(755,460),3.35,0,'diode',True)
    pkg('Q1',*xy(594,466),1.54,.83,.57,1,.6,'',90,True)
    for t,u,v,w in [('Raspberry Pi Pico WH  ©2022',449,269,23.73),('BOOTSEL',672,282,4.7),
                      ('LED',758,291,1.6),('DEBUG',441,448,3.04),('FCC ID 2ABCB-PICOW',217,373,10.7),('USB',761,377,2.41)]:
        ink(t,u,v,w,90 if t in ['DEBUG','LED','USB'] or t.startswith('FCC') else 180)

def terminal(x,y,angle,opts):
    R=rot('z',angle)
    def pos(dx,dy,dz):return np.array([x,y,TOP])+R@np.array([dx,dy,dz])
    def body():
        return cq.Workplane().box(5.05,7.72,9.5).edges().fillet(.24).val().cut(
          hole(0,0,2.80,1.97,3),block(0,-2.84,-.55,3.43,3.62,3.48))
    put('Screw terminal',shape('terminal',body),'black',pos(0,0,4.75),R,**opts)
    def cap():
        return soften(hole(0,0,0,1.79,1.33),.15).cut(block(0,0,1.24,.64,4,.91,.06))
    put('Clamp screw',shape('slotted',cap),'zinc',pos(0,0,7.55),R@rot('z',30),**opts)
    box('Clamp','brass',pos(0,-2.51,3.64),(3.18,1.76,.64),.1,R,**opts)
    box('Pressure plate','zinc',pos(0,-2.51,4.74),(3.18,1.76,.57),.095,R,**opts)
    for k in [-1,1]:
        box('Terminal liner','brass',pos(k*1.48,-2.73,4.08),(.19,2.06,1.23),.055,R,**opts)

def legends():
    for j in range(4):
        mark('M'+str(1+j),-15.24+10.16*j,-17.36,TOP+.063,2.96)
    for j,n in enumerate((1,2,4,5,6,7,9,10,14,15,16,17,19,20)):
        mark(str(n),SX+2.54*j,9.38,TOP+.05,1.02,angle=90)
    mark('E 2',-52,0,17.05,7,'steel',node='fixed',group='frame')
