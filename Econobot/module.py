"""E2 add-in modules. Supplier case and parametric power-bank interface."""
from board import *
from vtk.util.numpy_support import vtk_to_numpy
import vtk

def power():
    p=dict(group='power',node='tray')
    # The bank leaves parallel to -Y. The USB plug, cradle and wiring stay still.
    def body():
        v=cq.Workplane().box(36.8,77,25).edges('|Y').fillet(10.9).edges('not |Y').fillet(1.3).val().translate((0,-7.5,22.5))
        return v.cut(cq.Workplane(obj=block(0,28,22.5,9.8,11,3.76)).edges('|Y').fillet(1.82).val(),
                     block(0,-7.5,34.88,11.4,24,3.1,1.8))
    put('A1653 • 5K',shape('A1653',body),'dark',**p)
    for y in [-43.7,28.9]:
        ring=cq.Workplane().box(36.82,.26,25.02).edges('|Y').fillet(10.91).val()
        put('End seam',shape('edge',lambda:ring),'black',(0,y,22.5),**p)
    # Folding plug kept stowed while the end socket is in use.
    box('Hinge','black',(0,-7.5,34.1),(11.28,23.9,1.52),.72,**p)
    box('Plug recess','case',(0,-8.1,34.74),(9.71,15.6,.4),.19,**p)
    box('Folded Type C','zinc',(0,-10.7,34.82),(8.35,8,.29),.125,**p)
    for i in range(4):
        cyl('Fuel gauge','led' if i<3 else 'black',(-3.75+2.5*i,-46.02,24.15),.52,.11,Y,bevel=.03,**p)
    mark('ANKER',0,-46.03,19.65,11.2,'zinc',node='tray',group='power',R=rot('x',90))
    mark('ANKER',0,-9,9.96,14,'zinc',node='tray',group='power',R=rot('x',180)@rot('z',90))
    mark('5K   /   5 V   3 A',0,9,9.96,13,'white',node='tray',group='power',R=rot('x',180)@rot('z',90))
    # Mating shell with a real recess. Lead exit is on the fixed side.
    dock=dict(group='power',node='dock')
    tip=cq.Workplane().box(8.32,8.8,2.52).edges('|Y').fillet(1.21).val()
    put('5 V plug',shape('tip',lambda:tip),'steel',(0,28.6,22.5),**dock)
    box('5968 • PD sink','black',(0,43.22,22.5),(13.6,20.44,7.84),1.62,**dock)
    box('Cable boot','wire',(0,55.36,22.5),(6.8,4.2,5.7),1.45,**dock)
    mark('5V',0,42,26.45,6,'white',node='dock',group='power')
    record('USB-C','Adafruit 5968 - retained 5 V sink',(0,42.42,22.5),'Power','fit envelope')
    record('Bank','A1653 5K',(0,-7.5,22.5),'Power','published envelope, proposed port centre')
    def strap(w,d):
        return block(0,0,0,w+2.18,d+2.18,2.5,1.58).cut(block(0,0,0,w,d,3,.57))
    put('Dock band',shape('band1',lambda:strap(20.05,11.54)),'black',(0,44,20.67),rot('x',90),**dock)
    box('Strap lock','black',(7.2,44,28.4),(4.3,4.7,3.1),.48,**dock)
    camera()

def camera():
    # First shell only. Separate case halves and adapters in the same STL are loose views.
    m=vtk.vtkSTLReader();m.SetFileName(str(CACHE/'timer.stl'));m.Update()
    obj=m.GetOutput()
    v=vtk_to_numpy(obj.GetPoints().GetData())[vtk_to_numpy(obj.GetPolys().GetConnectivityArray()).reshape(-1,3)]
    v=v[v[:,0,0]<-70].astype(float)
    assert len(v)==4452
    v+=[91.53148,-70,0]
    assert np.allclose(np.ptp(v,axis=(0,1)),[24,48,13.2])
    body=dict(group='vision',node='cam')
    v=v@np.array([[0,-1,0],[0,0,1],[-1,0,0]])+[64.1,0,102]
    pack('U082-X',v)
    put('M5Stack • TimerCamera-X','U082-X','ivory',**body)
    for r,h,x,mat in [(4.58,1.2,69.6,'black'),(3.86,.7,70.48,'dark'),(3.17,.26,70.89,'black'),(2.62,.12,71.07,'optic'),(1.67,.07,71.15,'glass')]:
        cyl('OV3660',mat,(x,0,112),r,h,X,0,min(.13,h*.33),**body)
    band=block(62.12,0,91.4,18.4,32.24,2.5,1.57).cut(block(62.12,0,91.4,16.18,30.04,3,.53))
    put('Camera band',shape('band2',lambda:band),'black',**body)
    box('Strap lock','black',(55,17,91.4),(5,3.9,4.2),.45,**body)
    cyl('Status','led',(69.88,7,119),.67,.18,X,**body)
    # The supplier shell carries the embossed M5 logo.
    record('CAM','TimerCamera-X / OV3660',(64.1,0,102),'Vision','M5Stack outer STL with reconstructed optics')
    record('HY','HY2.0-4P',(64.1,0,76),'Vision','fit envelope')
    box('HY4 housing','white',(64.1,0,75.04),(5.86,9.7,6.1),.51,**body)
    box('HY4 latch','ivory',(67.3,0,75.1),(1.3,5,4),.26,**body)
    for j in range(4):
        cyl('HY ferrule','zinc',(64.1,j*2-3,72.34),.64,1.2,I,.47,.04,**body)
