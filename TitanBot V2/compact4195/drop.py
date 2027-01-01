"""20 cm vertical drop, current Compact wheel. Units N, mm, ms, g, MPa.

Unilateral rigid plane. Each of three neighbouring rollers has two independently
flexible STEP sectors. Project the solid equations onto load-dependent Ritz
vectors, then integrate ALL coordinates together. See Drop.md for limitations.
"""
import csv
import json
import os
from functools import lru_cache
from types import SimpleNamespace

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import cadquery as cq
import numpy as np
from scipy.linalg import block_diag, eigh
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from skfem import Basis, ElementVector, ElementTetP1, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity

from .post import FAB as WHEEL, SEAT, TOP, HEAD, HOLE
from compact_post_fea import sector
from deck import FAB, ROOT
from mounted_fea import read
from . import viewer_release as release

HEIGHT = 200.
G = .00980665
SPEED = np.sqrt(2*G*HEIGHT)
E, NU, RHO = 110000., .34, .00443
TREAD = 890*.00689475729/.10  # 95A compression secant in MPa
YIELD = 980.
CRITICAL = 14.
PENALTY = 500000.  # numerical enforcement, N/mm^3
STOP = 500.  # steep tangent after 75% local tread compression
R, OFFSET = 30., 24.8
TILT = np.deg2rad(24.38)
AXIS = np.array([np.cos(TILT), np.sin(TILT), 1.])/np.sqrt(2)
OUT = release.HERE/"checks"


def masses():
    from .vehicle import StudioBench
    model = StudioBench(compact=True).r.m
    robot,wheel = [float(model.body_subtreemass[model.body(name).id])*1000 for name in ("chassis","FR")]
    return robot,wheel


@lru_cache(None)
def profile():
    """Sample the actual O05 surface generator and core land."""
    solid = cq.importers.importStep(str(FAB/"O05.step")).val()
    outer, land = sorted(solid.Faces(), key=lambda f:-f.Area())[:2]
    meridian = max(outer.Edges(), key=lambda e:e.BoundingBox().zlen)
    p = np.array([meridian.positionAt(t).toTuple() for t in np.linspace(0,1,301)])
    p = p[np.argsort(p[:,2])]
    r = np.hypot(*p[:,:2].T)
    core = np.hypot(*land.Vertices()[0].toTuple()[:2])
    assert np.allclose([core,r.max(),p[0,2],p[-1,2]],[3.1,5.2,-13.8,13.8])
    return p[:,2],r,core


def sector_mesh(half, pitch):
    name = f"impact-{half}-{pitch}"
    path = ROOT/".cache"/(name+".step")
    src = WHEEL/("Rim-"+half+"-FR-RL.step")
    part = sector(src,half,SEAT)
    cq.exporters.export(part,str(path))
    def focus(field):
        import gmsh
        gmsh.option.setNumber("Mesh.MeshSizeMin",min(.42*.34,pitch))
        box = field.add("Box")
        for key,value in dict(XMin=-2.4,XMax=2.4,YMin=22.8,YMax=26.8,
                              ZMin=9,ZMax=13,VIn=pitch,VOut=.34,Thickness=1.5).items():
            field.setNumber(box,key,value)
        field.setAsBackgroundMesh(box)
    return read(name,.34,"../.cache",focus)


def rigid(x):
    """Small displacement of points x given 3 translations and 3 rotations."""
    spin = np.cross(np.eye(3),x[:,None,:]).transpose(0,2,1)
    return np.concatenate((np.broadcast_to(np.eye(3),spin.shape),spin),axis=2)


class Post:
    """3D displacement tetrahedra, consistent load resultants, lumped inertia."""
    def __init__(self,half,pitch):
        self.half = half
        m,volume = sector_mesh(half,pitch)
        self.m = m
        b = self.b = Basis(m,ElementVector(ElementTetP1()),intorder=1)
        self.vol = b.dx[:,0] if b.dx.shape[1]==1 else b.dx.sum(axis=1)
        assert abs(self.vol.sum()/volume-1)<.012
        self.mass = np.bincount(m.t.ravel(),np.tile(self.vol*RHO/4,4))
        self.lam,self.mu = lame_parameters(E,NU)
        self.K = asm(linear_elasticity(self.lam,self.mu),b).tocsr()
        self.fixed = abs(m.p[1]-17.65)<1.e-5
        self.free = np.repeat(~self.fixed,3)
        assert self.fixed.sum()>30 and np.array_equal(b.nodal_dofs.T.ravel(),np.arange(b.N))
        self.centres = m.p[:,m.t].mean(axis=1).T
        self.web = (np.hypot(*self.centres[:,:2].T)>18.40)&(self.centres[:,1]<24.4)
        self.boss = self.centres[:,1]>=24.4
        ids = m.boundary_facets()
        faces = m.facets[:,ids].T.copy()
        a,p,q = m.p.T[faces].transpose(1,0,2)
        self.mid = (a+p+q)/3
        normal = np.cross(p-a,q-a)/2
        inside = self.centres[m.f2t[0,ids]]
        flip = np.sum(normal*(inside-a),axis=1)>0
        faces[flip] = faces[flip,::-1]
        normal[flip] *= -1
        self.normal = normal
        self.faces = faces
        self.skin,self.indices = np.unique(faces,return_inverse=True)
        centre = np.array([-np.sin(TILT),np.cos(TILT),0])*OFFSET
        axial = AXIS@m.p
        radii = np.linalg.norm(m.p-centre[:,None]-AXIS[:,None]*axial,axis=0)
        radius = 1.325 if half=="Outer" else 1.02
        self.bore = np.all(abs(radii[faces]-radius)<1e-5,axis=1)
        self.lever = np.mean([axial[faces[self.bore]].min(),axial[faces[self.bore]].max()])
        assert self.bore.sum()>20 and 14.8<self.lever<15.5
        self.balance = 0.
        self.cache = {}
        self.tie = None
        if half=="Outer":
            # Rigid tapped engagement. Enforce common displacement and rotation
            # of its nodes with a sparse kinematic transformation, never fix them.
            nodes = np.unique(faces[self.bore])
            self.origin = centre+AXIS*self.lever
            B = rigid(m.p.T[nodes]-self.origin).reshape(-1,6)
            self.dofs = b.nodal_dofs[:,nodes].T.ravel()
            self.motion = np.linalg.pinv(B)
            free = self.free.copy()
            free[self.dofs] = False
            idx = np.flatnonzero(free)
            rows = np.r_[idx,np.repeat(self.dofs,6)]
            cols = np.r_[np.arange(len(idx)),len(idx)+np.tile(np.arange(6),len(self.dofs))]
            self.tie = coo_matrix((np.r_[np.ones(len(idx)),B.ravel()],(rows,cols)),
                                  shape=(b.N,len(idx)+6)).tocsr()
            stiffness = self.tie.T@self.K@self.tie
            # Opposed contact actions on the wall and the rigid head. Use
            # the O03 edge round at the top of the socket head.
            wall = np.all(abs(radii[faces]-HOLE)<1e-5,axis=1)
            area = self.nodal(wall*np.linalg.norm(normal,axis=1))
            self.wall = np.flatnonzero((area>0)&(axial<=TOP+1.e-6))
            self.wall_area = area[self.wall]
            x = m.p.T[self.wall]-self.origin
            self.er = (x-np.outer(x@AXIS,AXIS))/HOLE
            self.wall_motion = rigid(x)
            arc = np.clip(axial[self.wall]-TOP+.085,0,.085)
            self.head_gap = HOLE-HEAD+.085-np.sqrt(np.maximum(0,.085**2-arc**2))
            assert len(self.wall)>20
        else:
            stiffness = self.K[self.free][:,self.free]
        self.factor = splu(stiffness.tocsc())

    def solve(self,F):
        u = np.zeros_like(F)
        if self.tie is None:
            u[self.free] = self.factor.solve(F[self.free])
        else:
            u = self.tie@self.factor.solve(self.tie.T@F)
        residual = self.K@u-F
        balance = residual.reshape(-1,3,F.shape[1])[self.fixed].sum(axis=0)
        self.balance = max(self.balance,abs(balance+F.reshape(-1,3,F.shape[1]).sum(axis=0)).max(),
                           abs(residual[self.free] if self.tie is None else self.tie.T@residual).max())
        assert self.balance<1e-7
        return u

    def nodal(self,weight):
        return np.bincount(self.faces.ravel(),np.repeat(weight/3,3),minlength=len(self.mass))

    def reduce(self,angle,order):
        if (angle,order) in self.cache:
            return self.cache[angle,order]
        theta = np.deg2rad(angle)-TILT
        n = np.array([np.sin(theta),np.cos(theta),0])
        # Projected half-cylinder bearing pressure. Smear the resolved axial
        # component at the same section as the transverse pin reaction.
        bore = self.nodal(self.bore*np.maximum(0,self.normal@n))
        bore /= bore.sum()
        gap = R-self.m.p.T@n
        # Only exterior skin, never the recess, cut surfaces or bore.
        outer = np.hypot(*self.mid[:,:2].T)>28.45
        area = self.nodal(outer*np.maximum(self.normal@n,0))
        crown = (area>0)&(gap<4.8)
        loads = [bore]
        if crown.any():
            near = gap[crown].min()
            for width in (.22,.78):
                load = area*np.maximum(near+width-gap,0)
                loads.append(load/load.sum())
        F = np.stack([np.outer(row,n).ravel() for row in loads],axis=1)
        if self.tie is not None:
            # Relative radial contact gradient and its reaction on the bore.
            vectors = []
            for direction in (n,-n):
                weight = self.wall_area*np.maximum(self.er@direction,0)**3
                f = -self.er*(weight/weight.sum())[:,None]
                load = np.zeros_like(self.m.p.T)
                load[self.wall] = f
                reaction = -np.einsum("nji,nj->i",self.wall_motion,f)
                load.ravel()[self.dofs] += self.motion.T@reaction
                vectors.append(load.ravel())
            F = np.column_stack([F,*vectors])
        mass = np.repeat(self.mass,3)
        # K-orthonormal block inverse iteration, including all static modes.
        U = np.empty((len(mass),0))
        if order==0:
            # A single pin mode per sector for the orientation sweep.
            # Only valid if every direct and head contact stays inactive.
            F = F[:,:1]
        for i in range(max(1,order)):
            v = self.solve(F)
            v -= U@(U.T@(self.K@v))
            w,P = eigh(v.T@(self.K@v))
            keep = w>w.max()*1.e-10
            v = v@(P[:,keep]/np.sqrt(w[keep]))
            U = np.column_stack((U,v))
            F = mass[:,None]*v
            F /= np.linalg.norm(F,axis=0)
        K = U.T@(self.K@U)
        M = U.T@(mass[:,None]*U)
        vertical = np.einsum("ijk,j->ik",U.reshape(-1,3,len(K)),n)
        result = SimpleNamespace(U=U,M=M,K=K,base=self.mass@vertical,pin=bore@vertical,
            floor=vertical[crown],gap=gap[crown],area=area[crown],n=n,origin=self.m.p@bore)
        if self.tie is not None:
            twist = self.motion@U[self.dofs]
            relative = self.wall_motion@twist-U.reshape(-1,3,len(K))[self.wall]
            result.close = np.einsum("ij,ijk->ik",self.er,relative)
            result.twist = twist
            # Conservative plane check on a sharp-edged enclosing cylinder.
            tangent = n-AXIS*(n@AXIS)
            limit = TOP if n@AXIS>0 else SEAT
            high = AXIS*(limit-self.lever)+HEAD*tangent/np.linalg.norm(tangent)
            result.steel_gap = R-n@(high+self.origin)
            result.steel = n@rigid(high[None,:])[0]@twist
        if order:
            self.cache[angle,order] = result
        return result

    def stress(self,U):
        # Cauchy stress in Voigt order xx,yy,zz,xy,yz,zx. No averaging.
        cols = []
        for u in U.T:
            g = self.b.interpolate(u).grad[:,:,:,0]
            sigma = self.mu*(g+g.swapaxes(0,1))
            sigma += self.lam*np.eye(3)[:,:,None]*np.einsum("iik->k",g)
            cols.append(sigma[[0,1,2,0,1,2],[0,1,2,1,2,0]].T)
        return np.stack(cols,axis=2)


def foundation(phi,outer,inner,grid):
    """Normal columns on the visible polyurethane envelope. Integrate in an
    orthogonal projection to the floor, retaining each strip's lever arm."""
    s,r,core = profile()
    # b = axial component of floor normal. a = perpendicular component.
    b = np.sin(np.deg2rad(phi))/np.sqrt(2)
    a = np.sqrt(1-b*b)
    z = s[0]+(s[-1]-s[0])*(np.arange(2*grid)+.5)/(2*grid)
    rad = np.interp(z,s,r)
    dr = np.gradient(rad,z)
    x = (np.arange(grid)+.5)*2/grid-1
    u = np.sqrt(1-x*x)[:,None]*rad
    gap = R-OFFSET*np.cos(np.deg2rad(phi))-b*z-a*u
    lever = (z-b*u/a+inner)/(outer+inner)
    area = np.maximum(0,a-b*rad*dr/u)*(2*rad/grid)*(z[1]-z[0])
    keep = (gap<4.8)&(area>0)
    # Nominal thickness normal to the core. Fixed land neglects the soft keys.
    return gap[keep],area[keep],lever[keep],np.broadcast_to(rad-core,gap.shape)[keep]


def system(posts,phase,mass,wheel,mount=300.,modulus=TREAD,penalty=PENALTY,order=2,grid=24,
           damping=0.,stop=STOP):
    """Common vertical body, three independent pairs of rim sectors.
    Virtual work maps floor forces to the compliant pin supports."""
    outer,inner = posts
    angles = [phase,phase-40,phase+40]
    sectors = [p.reduce(angle if p is outer else -angle,order) for angle in angles for p in posts]
    M = block_diag(mass,*[p.M for p in sectors])
    K = block_diag(0.,*[p.K for p in sectors])
    M[0,1:] = M[1:,0] = np.concatenate([p.base for p in sectors])
    slots = []
    start = 1
    for p in sectors:
        slots.append(slice(start,start+len(p.M)))
        start += len(p.M)
    # compliance at the two bearing reaction centres for a supported axle
    spans=outer.lever+inner.lever
    ax=np.array([inner.lever-12.65,inner.lever+12.65])
    x=np.minimum(ax[:,None],ax)
    b=spans-np.maximum(ax[:,None],ax)
    EI=200000*np.pi*1.992**4/64
    flex=x*b*(spans**2-x*x-b*b)/(6*spans*EI)
    M=block_diag(M,np.zeros((6,6)))
    K=block_diag(K,*[np.linalg.inv(flex) for i in range(3)])

    matrices,gaps,stiffness,tags,arm = [],[],[],[],[]
    def add(A,g,k,tag,weight=0.):
        matrices.append(A)
        gaps.append(g)
        stiffness.append(k)
        tags.extend([tag]*len(g))
        arm.append(np.broadcast_to(weight,len(g)))

    for j,phi in enumerate(angles):
        i = 2*j
        for h in (i,i+1):
            p = sectors[h]
            A = np.zeros((len(p.gap),len(M)))
            A[:,0] = 1
            A[:,slots[h]] = p.floor
            add(A,p.gap,penalty*p.area,h)
            if h==i:
                contact = np.zeros((len(p.close),len(M)))
                contact[:,slots[h]] = p.close
                add(contact,outer.head_gap,penalty*outer.wall_area,12+j)
        g,area,w,t = foundation(phi,outer.lever,inner.lever,grid)
        A = np.zeros((len(g),len(M)))
        A[:,0] = 1
        A[:,slots[i]] = np.outer(w,sectors[i].pin)
        A[:,slots[i+1]] = np.outer(1-w,sectors[i+1].pin)
        u=(w*spans-inner.lever+12.65)/25.3
        A[:,start+2*j]=1-u
        A[:,start+2*j+1]=u
        add(A,g,modulus*area/t,6+j,w)
        add(A,g+.75*t,stop*area,9+j,w)
    gap = np.concatenate(gaps)
    A = np.vstack(matrices)
    travel = np.eye(len(M))[0]
    D = np.zeros_like(K)
    if mount:
        M[0,0] = wheel
        M = block_diag(M,mass-wheel)
        K = block_diag(K,0.)
        K[0,0] = K[-1,-1] = mount
        K[0,-1] = K[-1,0] = -mount
        D = np.zeros_like(K)
        damp = 2*damping*np.sqrt(mount*wheel*(mass-wheel)/mass)
        D[0,0] = D[-1,-1] = damp
        D[0,-1] = D[-1,0] = -damp
        travel = np.r_[travel,1.]
        A = np.column_stack((A,np.zeros(len(A))))
    datum = gap[np.array(tags)<12].min()
    gap[np.array(tags)<12] -= datum
    return SimpleNamespace(A=A,gap=gap,k=np.concatenate(stiffness),travel=travel,D=D,
        sectors=sectors,slots=slots,datum=datum,tags=np.array(tags),arm=np.concatenate(arm),M=M,K=K,post=sectors[0],slot=slots[0],
        compliance=float(sectors[0].pin@np.linalg.solve(sectors[0].K,sectors[0].pin)))


def discrete_force(start,end,k):
    """Secant of the unilateral spring potential and its end derivative.
    Exact work over a step even when a contact opens or closes."""
    active = (start>0)|(end>0)
    x,y,h = start[active],end[active],.5*k[active]
    slope = h.copy()
    force = h*(x+y)
    new = x<=0
    off = y<=0
    if new.any():
        a = y[new]/(y[new]-x[new])
        force[new] = h[new]*y[new]*a
        slope[new] *= a*(2-a)
    if off.any():
        a = x[off]/(x[off]-y[off])
        force[off] = h[off]*x[off]*a
        slope[off] *= a*a
    return active,force,slope


def transient(sys,dt):
    """Implicit midpoint with discrete-gradient contact forces.
    t=0 at first contact, after analytic ballistic flight. No artificial
    mass scaling. Check work balance and linear momentum through lift-off.
    """
    M,K,A,gap,k = sys.M,sys.K,sys.A,sys.gap,sys.k
    q = np.zeros(len(M))
    v = sys.travel*SPEED
    weight = G*M@sys.travel
    H = (2/dt)*M
    B = (H+sys.D)/dt+.5*K
    dissipated = 0.
    mass = float(sys.travel@M@sys.travel)
    energy = mass*G*HEIGHT
    trace = [[0.,0.,SPEED]+[0.]*12]
    coords = [q[sys.slot].copy()]
    selector = np.stack([sys.tags==0,sys.tags<6,(sys.tags>=9)&(sys.tags<12),
                         sys.arm*np.isin(sys.tags,[6,9]),sys.tags<12,sys.tags==12])
    old = -gap
    impulse = err = 0.
    external = sys.tags<12
    crown = sys.tags<6
    wall = ~external
    floor_gap = wall_gap = np.inf
    all_q = [q.copy()]
    for step in range(1,int(8/dt)+1):
        rhs = H@v-K@q+weight
        dq = dt*v
        for iteration in range(35):
            compression = old+A@dq
            active,mean,slope = discrete_force(old,compression,k)
            C = A[active]
            residual = rhs-B@dq-C.T@mean
            if abs(residual).max()<1e-7:
                break
            dq += np.linalg.solve(B+(C.T*slope)@C,residual)
        else:
            raise ArithmeticError("Contact iteration did not converge")
        v = 2*dq/dt-v
        old = compression
        impulse += dt*mean[external[active]].sum()
        dissipated += dq@sys.D@dq/dt
        q += dq
        all_q.append(q.copy())
        floor_gap = min(floor_gap,-compression[crown].max(initial=-np.inf))
        wall_gap = min(wall_gap,-compression[wall].max(initial=-np.inf))
        force = k*compression.clip(min=0)
        direct,all_posts,stop,pin,total,head = selector@force
        balance = .5*(v@M@v+q@K@q+compression@force)-weight@q+dissipated
        momentum = sys.travel@M@v-mass*(SPEED+G*step*dt)
        err = max(err,abs(momentum+impulse)/(mass*SPEED))
        trace.append([step*dt,q[0],v[0],total,pin,direct,all_posts,stop,
                      balance/energy-1,momentum,compression[sys.tags<6].max().clip(min=0),
                      -sys.post.pin@q[sys.slot],q[-1] if sys.travel[-1] else q[0],head,
                      compression[sys.tags==12].max(initial=0.)])
        coords.append(q[sys.slot].copy())
        if q[0]<0 and total==0 and v[0]<0 and (not sys.travel[-1] or v[-1]<0):
            break
    else:
        raise ArithmeticError("No rebound")
    history = np.array(trace)
    assert err<1e-6 and np.max(abs(history[:,8]))<.003,(err,history[:,8].min(),history[:,8].max())
    assert history[:,1].max()<4.7
    return SimpleNamespace(t=history,q=np.array(coords),all_q=np.asarray(all_q),
                           floor_gap=floor_gap,wall_gap=wall_gap,impulse_error=err)


def equivalent(s):
    """Six orthogonal components whose Euclidean norm is von Mises."""
    d = s.copy()
    d[:,:3] -= s[:,:3].mean(axis=1,keepdims=True)
    d[:,:3] *= np.sqrt(1.5)
    d[:,3:] *= np.sqrt(3)
    return d


def peaks(stress,q,post):
    """Exact element maxima at every integration step without saving an
    elements x times x 6 tensor. Form the small modal quadratic forms."""
    D = equivalent(stress)
    i,j = np.triu_indices(q.shape[1])
    products = ((1+(i!=j))*q[:,i]*q[:,j]).T
    forms = (D.transpose(0,2,1)@D)[:,i,j]
    result = []
    for mask in (post.web,post.boss):
        selected = np.ascontiguousarray(forms[mask])
        columns = [np.max(selected@batch,axis=0) for batch in
                   np.array_split(products,1+len(q)//100,axis=1)]
        result.append(np.sqrt(np.maximum(0,np.concatenate(columns))))
    return np.array(result).T


def percentile(field,vol):
    ix = np.argsort(field)
    return field[ix[np.searchsorted(vol[ix].cumsum(),.99*vol.sum())]]


def snapshot(stress,q,p):
    s = stress@q
    vm = np.linalg.norm(equivalent(s),axis=1)
    principal = np.linalg.eigvalsh(s[:,[[0,3,5],[3,1,4],[5,4,2]]])[:,2]
    result = {}
    for name,mask in (("web",p.web),("boss",p.boss)):
        for label,values in (("vm",vm),("tension",principal)):
            result[name+"_"+label+"_peak_MPa"] = values[mask].max()
            result[name+"_"+label+"_p99_MPa"] = percentile(values[mask],p.vol[mask])
    return result


def write_modes(stream,p,U,stress):
    # Store only the boundary DOFs plus volume-averaged deviatoric stress
    # components. Browser reconstruction uses the actual modal coordinates.
    nodes = p.m.t.ravel()
    weight = np.bincount(nodes,np.tile(p.vol,4))[p.skin]
    data = np.zeros((U.shape[1],len(p.skin),9),dtype="<f4")
    data[:,:,:3] = U.T.reshape(U.shape[1],-1,3)[:,p.skin]
    for k,d in enumerate(equivalent(stress).transpose(2,1,0)):
        for j,field in enumerate(d):
            data[k,:,3+j] = np.bincount(nodes,np.tile(field*p.vol,4))[p.skin]/weight
    offset = stream.tell()//4
    stream.write(data.tobytes())
    return offset


def export_volume(post,displacement,stress):
    """Peak frame in sector coordinates. Preserve unsmoothed cell tensors."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    grid = vtk.vtkUnstructuredGrid()
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(post.m.p.T,deep=True))
    grid.SetPoints(points)
    cells = vtk.vtkCellArray()
    conn = post.m.t.T.astype(np.int64)
    a,b,c,d = post.m.p.T[conn].transpose(1,0,2)
    flip = (np.cross(b-a,c-a)*(d-a)).sum(axis=1)<0
    conn[flip] = conn[flip][:,[0,1,3,2]]
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,conn.size+1,4,dtype=np.int64),deep=True),
                  numpy_to_vtkIdTypeArray(conn.ravel(),deep=True))
    grid.SetCells(vtk.VTK_TETRA,cells)
    def add(dest,key,v):
        array = numpy_to_vtk(v.astype(np.float32),deep=True)
        array.SetName(key)
        dest.AddArray(array)
    add(grid.GetPointData(),"displacement_mm",displacement.reshape(-1,3))
    tensor = stress[:,[[0,3,5],[3,1,4],[5,4,2]]]
    add(grid.GetCellData(),"stress_MPa",tensor.reshape(-1,9))
    add(grid.GetCellData(),"von_Mises_MPa",np.linalg.norm(equivalent(stress),axis=1))
    add(grid.GetCellData(),"principal_max_MPa",np.linalg.eigvalsh(tensor)[:,2])
    add(grid.GetCellData(),"region_1_web_2_boss",post.web.astype(int)+2*post.boss)
    writer = vtk.vtkXMLUnstructuredGridWriter()
    writer.SetFileName(str(OUT/"drop-peak.vtu"))
    writer.SetInputData(grid)
    writer.SetDataModeToBinary()
    if not writer.Write():
        raise OSError("Could not write impact volume")


def simulate(posts,phase,mass,wheel,dt=.002,stream=None,writer=None,**settings):
    p = posts[0]
    sys = system(posts,phase,mass,wheel,**settings)
    run = transient(sys,dt)
    t,q = run.t,run.q
    U = sys.post.U
    stress = p.stress(U)
    envelope = peaks(stress,q,p)
    web,boss = envelope.argmax(axis=0)
    inner = posts[1]
    blind = peaks(inner.stress(sys.sectors[1].U),run.all_q[:,sys.slots[1]],inner)
    direct = np.flatnonzero(t[:,5]>.001)
    summary = dict(phase_deg=phase,dt_ms=dt,tets=len(p.vol),duration_ms=t[-1,0],
        inner_web_MPa=blind[:,0].max(),inner_boss_MPa=blind[:,1].max(),
        wheel_N=t[:,3].max(),pin_N=t[:,4].max(),direct_N=t[:,5].max(),
        floor_mm=run.floor_gap,wall_mm=run.wall_gap,gap_mm=R-(p.m.p.T@sys.post.n).max()-sys.datum,hit_ms=t[direct[0],0] if len(direct) else None,
        peak_ms=t[web,0],boss_max_MPa=envelope[boss,1],boss_ms=t[boss,0],
        station_mm=t[:,12].max(),wheel_mm=t[:,1].max(),bore_mm=t[:,11].max(),
        penetration_mm=t[:,10].max(),energy_error=abs(t[:,8]).max(),
        impulse_error=run.impulse_error,linear_residual_N=p.balance,
        **snapshot(stress,q[web],p))
    critical = snapshot(stress,q[boss],p) if boss!=web else summary
    summary["boss_tension_p99_at_boss_peak_MPa"] = critical["boss_tension_p99_MPa"]
    summary["stop_N"] = t[:,7].max()
    summary["direct_at_peak_N"] = t[boss,5]
    summary["pin_at_peak_N"] = t[boss,4]
    summary["wall_N"] = t[:,13].max()
    summary["wall_penalty_mm"] = t[:,14].max()
    summary["steel_gap_mm"] = (sys.post.steel_gap-sys.datum-t[:,1]-q@sys.post.steel).min()
    touching = np.flatnonzero(t[:,13]>.001)
    summary["wall_ms"] = t[touching[0],0] if len(touching) else None
    assert np.isclose(summary["web_vm_peak_MPa"],envelope[web,0])
    if writer is None:
        return summary
    if phase==CRITICAL:
        export_volume(p,U@q[boss],stress@q[boss])
    for row,(w,b) in zip(t,envelope):
        writer.writerow([phase,*np.round(row,9),round(w,5),round(b,5)])
    idx = np.unique(np.r_[np.arange(0,len(t),max(1,round(.02/dt))),web,boss,len(t)-1,
                            t[:,3:6].argmax(axis=0),direct[:1],touching[:1],t[:,13].argmax()])
    frames = np.column_stack((t[idx][:,[0,1,3,4,5,11]],envelope[idx],t[idx,13],q[idx]))
    return dict(summary=summary,offset=write_modes(stream,p,U,stress),modes=U.shape[1],
        peak=int(np.searchsorted(idx,boss)),normal=sys.post.n.tolist(),origin=sys.post.origin.tolist(),
        frames=frames.round(9).tolist())



def sweep_case(posts,phase,mass,wheel,dt=.002,**params):
    """All six independent bore reactions, both hands by reflection."""
    sys = system(posts,phase,mass/4,wheel,order=0,**params)
    run = transient(sys,dt)
    t = run.t
    vm = np.zeros((6,2))
    steel = np.inf
    for j,(p,r,dof) in enumerate(zip(posts*3,sys.sectors,sys.slots)):
        q = run.all_q[:,dof]
        if j%2==0:
            steel = min(steel,(r.steel_gap-sys.datum-t[:,1]-q@r.steel).min())
        demand = np.linalg.norm(equivalent(p.stress(r.U)[:,:,0]),axis=1)*abs(q).max()
        vm[j] = [demand[p.web].max(),demand[p.boss].max()]
    names = ["outer","inner","previous_outer","previous_inner","next_outer","next_inner"]
    peaks = {name+"_"+region+"_MPa":vm[j,k] for j,name in enumerate(names)
             for k,region in enumerate(("web","boss"))}
    return dict(phase_deg=phase,wheel_N=t[:,3].max(),pin_N=t[:,4].max(),
        outer_MPa=vm[::2].max(),inner_MPa=vm[1::2].max(),peak_MPa=vm.max(),
        floor_mm=run.floor_gap,wall_mm=run.wall_gap,steel_mm=steel,
        energy_error=abs(t[:,8]).max(),impulse_error=run.impulse_error,
        convergence_N=max(p.balance for p in posts),**peaks)


def sweep(pitch=.145,path=OUT/"post-sweep.csv",phases=None):
    mass,wheel = masses()
    posts = [Post(s,pitch) for s in ("Outer","Inner")]
    rows = []
    with path.open("w",newline="") as stream:
        for phase in (np.arange(-20.,20.01,.25) if phases is None else phases):
            result = sweep_case(posts,phase,mass,wheel)
            if not rows:
                writer = csv.DictWriter(stream,fieldnames=result,lineterminator="\n")
                writer.writeheader()
            writer.writerow(result)
            stream.flush()
            rows.append(result)
            print(phase,*[round(result[k],4) for k in ("outer_MPa","inner_MPa","floor_mm")],flush=True)
    return rows


def run_mesh(pitch,display=False):
    """Full contact Ritz basis, including pocket and lip load shapes."""
    from contextlib import ExitStack
    print("Meshing",pitch,flush=True)
    mass,wheel = masses()
    posts = [Post(s,pitch) for s in ("Outer","Inner")]
    p = posts[0]
    cases = []
    stem = ROOT/".cache"/f"study-{pitch}.csv"
    with ExitStack() as stack:
        review = stack.enter_context(stem.open("w",newline=""))
        if display:
            stream = stack.enter_context((release.FAB/"drop.bin").open("wb"))
            f = stack.enter_context((OUT/"drop-history.csv").open("w",newline=""))
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow("phase_deg ms wheel_mm velocity_m_s wheel_N pin_N direct_N all_posts_N stop_N energy_error momentum_change_N_ms penalty_mm pin_mm chassis_mm wall_N wall_penalty_mm web_vm_MPa boss_vm_MPa".split())
        report = None
        for phase in (CRITICAL,-CRITICAL,24,0,20):
            if not display and phase in (0,20):
                continue
            trials = [("baseline" if display else "mesh",{})]
            if display and phase in (CRITICAL,-CRITICAL,24):
                trials += [("step",dict(dt=.0005)),("quadrature",dict(grid=36)),
                           ("ground",dict(penalty=2*PENALTY)),("modes",dict(order=3))]
            for label,options in trials:
                save = label=="baseline"
                dt = options.pop("dt",.001)
                print(pitch,label,phase,flush=True)
                result = simulate(posts,phase,mass/4,wheel,dt,
                    stream if save else None,writer if save else None,**options)
                if save:
                    cases.append(result)
                    result = result["summary"]
                row = dict(test=label,pitch_mm=pitch,inner_tets=len(posts[1].vol),
                    station_N_mm=300.,tread_MPa=TREAD,order=options.get("order",2),
                    penalty_N_mm3=options.get("penalty",PENALTY),grid=options.get("grid",24),**result)
                if report is None:
                    report = csv.DictWriter(review,fieldnames=row,lineterminator="\n")
                    report.writeheader()
                report.writerow(row)
                review.flush()
                print("  boss / web / blind / energy",*[round(result[k],6) for k in
                    ("boss_max_MPa","web_vm_peak_MPa","inner_boss_MPa","energy_error")],flush=True)
            for post in posts:
                post.cache.clear()
        if display:
            data = dict(mass_g=mass,wheel_g=wheel,speed=SPEED,energy_J=mass*G*HEIGHT/1000,
                height_mm=HEIGHT,flight_ms=SPEED/G,E_MPa=E,nu=NU,rho_g_mm3=RHO,
                points=p.m.p.T[p.skin].round(6).ravel().tolist(),faces=p.indices.ravel().tolist(),
                cases=cases)
            (ROOT/".cache"/"drop-replay.json").write_text(json.dumps(data,allow_nan=False,separators=(",",":")))

def sensitivity():
    """Screen uncertain tread and mount inputs. Keep these out of the mesh error."""
    mass,wheel = masses()
    posts = [Post(s,.34) for s in ("Outer","Inner")]
    with (OUT/"post-sensitivity.csv").open("w",newline="") as f:
        writer = None
        for phase in (0,14,-14,24,-12.5):
            for mount,tread in ((300,TREAD),(300,.8*TREAD),(300,1.2*TREAD),(240,TREAD),(360,TREAD)):
                sys = system(posts,phase,mass/4,wheel,order=1,mount=mount,modulus=tread)
                run = transient(sys,.002)
                # No rigid link from the floor into these beam coordinates.
                # The reactions at the two bearing stations are K_b q_b.
                beam = slice(-7,-1)
                bearing = -(run.all_q[:,beam]@sys.K[beam,beam]).reshape(-1,3,2)
                angles = np.radians([phase,phase-40,phase+40])
                radial = np.sqrt(1-.5*np.sin(angles)**2)
                a,b = posts[0].lever,posts[1].lever
                outer = bearing@np.array([b-12.65,b+12.65])/(a+b)
                inner = bearing.sum(axis=2)-outer
                moment = np.maximum(abs(outer)*(a-12.65),abs(inner)*(b-12.65))*radial
                row = dict(phase_deg=phase,mount_N_mm=mount,tread_MPa=tread,
                           floor_gap_mm=run.floor_gap,wall_gap_mm=run.wall_gap,
                           direct_N=run.t[:,6].max(),reaction_N=run.t[:,3].max(),
                           radial_bearing_N=(abs(bearing)*radial[None,:,None]).max(),
                           elastic_pin_bending_MPa=32*moment.max()/(np.pi*1.992**3),
                           energy_error=abs(run.t[:,8]).max(),impulse_error=run.impulse_error)
                if writer is None:
                    writer = csv.DictWriter(f,fieldnames=row,lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                f.flush()
                print(phase,mount,tread,row["floor_gap_mm"],row["radial_bearing_N"],flush=True)
            for post in posts:
                post.cache.clear()

PITCHES = (.21,.17,.145,.125)
METRICS = ("wheel_N","web_vm_peak_MPa","boss_max_MPa","boss_tension_p99_at_boss_peak_MPa",
           "inner_web_MPa","inner_boss_MPa")


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def certify(rows,angles):
    """Numerical checks for the post model only. Never rate the complete wheel."""
    def drift(a,b,keys):
        return max(abs(float(a[k])/float(b[k])-1) for k in keys)

    baseline = {float(r["phase_deg"]):r for r in rows if r["test"]=="baseline"}
    assert set(baseline)=={0,14,-14,20,24}
    changes = {}
    for phase in (14.,-14.,24.):
        b = baseline[phase]
        subset = [r for r in rows if float(r["phase_deg"])==phase]
        assert sorted(float(r["pitch_mm"]) for r in subset if r["test"]=="mesh")==[.125,.17,.21]
        for label in ("mesh","step","modes","quadrature","ground"):
            [fine] = [r for r in subset if r["test"]==label and float(r["pitch_mm"])<=.145]
            change = drift(fine,b,METRICS)
            assert change<.05,(phase,label,change)
            changes[label] = max(changes.get(label,0.),change)
    assert [float(r["phase_deg"]) for r in angles]==list(np.arange(-20.,20.01,.25))
    envelope = ("outer_MPa","inner_MPa","wheel_N")
    def maxima(rr):
        return {k:max(float(r[k]) for r in rr) for k in envelope}
    changes["rotation"] = drift(maxima(angles),maxima(angles[::2]),envelope)
    assert changes["rotation"]<.05 and drift(angles[0],angles[-1],envelope)<1e-4
    for r in rows+angles:
        assert float(r["energy_error"])<1e-4 and float(r["impulse_error"])<1e-6
        assert float(r.get("linear_residual_N",r.get("convergence_N")))<1e-7
        assert min(float(r[k]) for k in ("floor_mm","wall_mm"))>0
        assert float(r.get("steel_gap_mm",r.get("steel_mm")))>0
    # Compare both loaded ends from the rapid sweep against full dynamics.
    for deg,key,metric in ((14,"outer_boss_MPa","boss_max_MPa"),(-14,"inner_boss_MPa","inner_boss_MPa")):
        r = angles[int((20+deg)*4)]
        assert abs(float(r[key])/float(baseline[deg][metric])-1)<.05
    highest = max(max(float(r[k]) for k in ("boss_max_MPa","web_vm_peak_MPa","inner_web_MPa","inner_boss_MPa"))
                  for r in rows)
    worst = max(angles,key=lambda r:float(r["peak_MPa"]))
    limit = max(highest,float(worst["peak_MPa"]))
    # Require an extra full 5% on the maximum including all mesh variants.
    assert limit*1.05<YIELD
    return dict(peak_MPa=limit,reference_MPa=YIELD,factor=YIELD/limit,change=changes,
                count=len(angles),worst_deg=float(worst["phase_deg"]),sweep=maxima(angles),
                minimum_floor_mm=min(float(r["floor_mm"]) for r in angles),
                minimum_head_mm=min(float(r["steel_mm"]) for r in angles))


def publish():
    data = json.loads((ROOT/".cache"/"drop-replay.json").read_bytes())
    assert np.allclose(masses(),[data["mass_g"],data["wheel_g"]])
    rows = [r for pitch in PITCHES for r in read_rows(ROOT/".cache"/f"study-{pitch}.csv")]
    sweep_path = OUT/"post-sweep.csv"
    data["review"] = certify(rows,read_rows(sweep_path))
    review = OUT/"drop-review.csv"
    with review.open("w",newline="") as f:
        report = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        report.writeheader()
        report.writerows(rows)
    files = [release.FAB/"drop.bin",OUT/"drop-history.csv",review,OUT/"drop-peak.vtu",
             sweep_path,OUT/"post-sensitivity.csv"]
    data.update(inputs=release.drop_inputs(),files={path.name:release.digest(path) for path in files})
    (release.FAB/"drop.json").write_text(json.dumps(data,allow_nan=False,separators=(",",":"))+"\n",
                                         encoding="utf8",newline="\n")
    print(data["review"])


def analyse():
    for pitch in PITCHES:
        run_mesh(pitch,display=pitch==.145)
    sweep()
    sensitivity()
    publish()


if __name__=="__main__":
    analyse()
