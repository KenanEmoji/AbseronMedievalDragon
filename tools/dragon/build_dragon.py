"""Sculpts the adult dragon from signed-distance shapes, skins it and writes public/models/dragon.glb.
Metres, +Y up, +Z forward, +X = the dragon's left."""
import numpy as np, json, struct, sys, os
from numba import njit, prange
from skimage import measure

OUT = os.path.join(os.path.dirname(__file__), '../../public/models/dragon.glb')
rng = np.random.default_rng(7)
V = lambda *a: np.array(a, float)

# ---------------------------------------------------------------- skeleton (rest pose: wings spread)
bones = {}   # name -> (parent, pos)
order = []
def bone(n, p, pos): bones[n] = (p, V(*pos)); order.append(n)
bone('root', None, (0, 0, 0))
bone('hips', 'root', (0, 0.0, -1.4))
bone('chest', 'root', (0, 0.15, 0.6))
NECK = [(0,.75,2.9),(0,1.12,3.95),(0,1.5,4.95),(0,1.86,5.9),(0,2.16,6.8),(0,2.38,7.65),(0,2.5,8.4)]
p = 'chest'
for i, q in enumerate(NECK): bone(f'neck{i}', p, q); p = f'neck{i}'
bone('head', p, (0, 2.55, 9.05)); bone('jaw', 'head', (0, 2.28, 9.28))
TAIL = [(0,.0,-3.3),(0,-.02,-4.6),(0,-.02,-5.9),(0,0,-7.2),(0,.03,-8.5),(0,.06,-9.8),(0,.1,-11.1),(0,.14,-12.4),(0,.18,-13.7),(0,.22,-15.0)]
p = 'hips'
for i, q in enumerate(TAIL): bone(f'tail{i}', p, q); p = f'tail{i}'
WING = dict(sh=(.95,1.0,2.0), el=(4.5,1.35,.35), wr=(8.9,1.45,2.75),
  f0=[(8.9,1.45,2.75),(13.4,1.4,2.2),(18.2,1.15,-.9)],
  f1=[(8.8,1.42,2.6),(12.7,1.3,-1.0),(15.3,1.0,-5.4)],
  f2=[(8.7,1.4,2.5),(10.7,1.2,-2.4),(11.3,.9,-7.4)],
  f3=[(8.6,1.38,2.45),(8.1,1.15,-2.4),(6.9,.85,-7.0)])
LEG = dict(hip=(.95,-.35,-1.9), knee=(1.5,-1.75,-.75), ank=(1.55,-3.15,-2.35), ball=(1.55,-4.0,-1.75), toe=(1.6,-4.12,-.7))
for s, m in (('L', 1), ('R', -1)):
    M = lambda q: (q[0]*m, q[1], q[2])
    bone('arm'+s, 'chest', M(WING['sh'])); bone('fore'+s, 'arm'+s, M(WING['el'])); bone('hand'+s, 'fore'+s, M(WING['wr']))
    for f in range(4):
        a, b, c = WING[f'f{f}']
        bone(f'f{f}a{s}', 'hand'+s, M(a)); bone(f'f{f}b{s}', f'f{f}a{s}', M(b))
    bone('thigh'+s, 'hips', M(LEG['hip'])); bone('shin'+s, 'thigh'+s, M(LEG['knee']))
    bone('foot'+s, 'shin'+s, M(LEG['ank'])); bone('toes'+s, 'foot'+s, M(LEG['ball']))
BI = {n: i for i, n in enumerate(order)}

# ---------------------------------------------------------------- SDF primitives: round cones (ax ay az ra bx by bz rb  sx sy  group k)
P = []
def cone(a, ra, b, rb, sx=1, sy=1, g=0, k=.3): P.append([*a, ra, *b, rb, sx, sy, g, k])
def path(pts, g=0, k=.3, sx=1, sy=1):
    for (a, ra), (b, rb) in zip(pts, pts[1:]): cone(a, ra, b, rb, sx, sy, g, k)
# torso: deep keel chest, tucked waist
path([((0,-.12,-3.3),.78),((0,-.12,-2.2),.98),((0,-.08,-.9),1.05),((0,-.08,.5),1.32),((0,.05,1.7),1.36),((0,.42,2.7),1.04)], 0, .45, .92, 1.08)
cone((0,-.75,.2),.5,(0,-.55,2.2),.5, .8, 1.1, 0, .6)            # keel
for x in (.62,): 
    cone((x*.85,-.42,1.6),.6,(x,-.42,-.2),.42,1,1,0,.7)       # pectoral
    cone((x*1.05,.62,1.7),.55,(x*.8,.55,-.4),.32,1,1,0,.35)      # back muscle (lat)
    cone((x*.7,.5,-1.2),.35,(x*.7,.35,-2.8),.35,1,1,0,.35)       # lumbar
for i in range(6):                                              # ribs
    z=1.0-i*.42; cone((.95,.35,z),.13,(1.02,-.5,z-.28),.09,1,1,0,.16)
# neck and tail
nr=[.98,.80,.70,.62,.56,.52,.5]
path([(q,r) for q,r in zip([(0,.5,2.6)]+NECK, [1.02]+nr)]+[((0,2.55,8.95),.52)],1,.12,.86,1.06)
for i in range(6):                                              # neck tendons
    a,b=NECK[i],NECK[i+1]; r=nr[i]
    cone((r*.5,a[1]+r*.45,a[2]),.2*r+.05,(nr[i+1]*.5,b[1]+nr[i+1]*.45,b[2]),.2*nr[i+1]+.05,1,1,1,.15)
tr=[.72,.62,.53,.45,.38,.315,.26,.21,.165,.125,.06]
path([((0,-.1,-2.6),.82)]+[(q,r) for q,r in zip(TAIL+[(0,.26,-16.6)],tr)],2,.06,.92,1.05)
# legs
L=LEG
cone((.72,-.2,-1.95),.82,(1.3,-1.1,-1.15),.6,1,1,3,.4); cone((1.25,-1.0,-1.2),.58,L['knee'],.34,1,1,3,.3)
cone(L['knee'],.35,(1.54,-2.35,-1.5),.33,1,1,3,.2); cone((1.54,-2.2,-1.6),.36,L['ank'],.2,1,1,3,.2)
cone(L['ank'],.23,L['ball'],.24,1,1,3,.18)
TOES=[]
for ang,l,sid in ((-.42,1.05,0),(0.02,1.25,1),(.46,1.05,2)):
    b=np.array(L['ball']); d=V(np.sin(ang),0,np.cos(ang)); m=b+d*l*.55+V(0,.02,0); e=b+d*l+V(0,-.2,0)
    cone(b,.2,m,.17,1,1,3,.12); cone(m,.175,e,.12,1,1,3,.06); TOES.append((e,d))
b=np.array(L['ball']); bk=b+V(0,.08,-.62); cone(L['ank'],.16,bk,.11,1,1,3,.12); TOES.append((bk,V(0,-.35,-1)))
# wing arm
W=WING
cone((.7,.75,1.75),.66,W['sh'],.62,1,1,4,.4); cone(W['sh'],.6,(2.8,1.25,1.15),.4,1,1,4,.3); cone((2.6,1.28,1.2),.42,W['el'],.27,1,1,4,.2)
cone((1.6,1.0,1.9),.36,(3.6,1.3,.75),.16,1,1,4,.2)
cone(W['el'],.3,(6.2,1.45,1.3),.3,1,1,4,.2); cone((6.0,1.45,1.2),.3,W['wr'],.19,1,1,4,.2); cone(W['wr'],.25,(9.15,1.45,2.8),.2,1,1,4,.12)
# head: skull, tapering snout, brows, cheeks
H=[]
def hc(a,ra,b,rb,k=.12,sx=1,sy=1): cone(a,ra,b,rb,sx,sy,5,k)
hc((0,2.62,8.95),.5,(0,2.68,9.55),.46,.2,1.02,.95)
hc((0,2.66,9.5),.42,(0,2.52,10.5),.27,.2,1.05,.78)
hc((0,2.52,10.45),.265,(0,2.40,11.2),.17,.1,1.12,.66)
hc((0,2.40,11.15),.17,(0,2.33,11.46),.1,.08,1.15,.8); hc((0,2.55,11.2),.05,(0,2.4,11.52),.035,.08)
hc((.14,2.55,11.0),.07,(.12,2.47,11.34),.055,.06); hc((.22,2.62,10.2),.05,(.17,2.55,11.0),.045,.08)               # nostril rim
hc((.3,3.02,9.15),.13,(.40,2.885,9.92),.105,.05); hc((.4,2.62,9.75),.05,(.33,2.6,10.12),.04,.06)               # brow
hc((.40,2.885,9.92),.1,(.22,2.70,10.45),.06,.06)
hc((0,2.95,9.75),.13,(0,2.64,10.9),.07,.2); hc((0,3.0,9.2),.2,(0,2.95,9.75),.14,.2)                    # nasal ridge
hc((.42,2.5,9.15),.2,(.36,2.42,9.9),.1,.07); hc((.44,2.62,9.0),.12,(.46,2.5,9.55),.05,.05)                     # cheek
hc((.28,2.36,9.8),.09,(.16,2.28,11.2),.055,.09)                # lip line
# jaw is its own mesh, group 6
def jc(a,ra,b,rb,k=.1,sx=1,sy=1): cone(a,ra,b,rb,sx,sy,6,k)
jc((.36,2.3,9.2),.17,(.26,2.1,9.9),.13); jc((.26,2.1,9.9),.13,(.12,2.1,11.05),.09); jc((.12,2.1,11.05),.09,(0,2.12,11.25),.1)
jc((0,2.12,9.5),.2,(0,2.06,10.6),.13,.15,1.3,.6); jc((0,2.06,10.6),.13,(0,2.1,11.2),.1,.12,1.2,.6)
P=np.array(P,float)

@njit(fastmath=True)
def rcone(px,py,pz,a):
    # distance to a round cone, elliptical in x/y about its axis
    sx,sy=a[8],a[9]; bx=a[4]-a[0]; by=a[5]-a[1]; bz=a[6]-a[2]
    qx=px-a[0]; qy=py-a[1]; qz=pz-a[2]; l=bx*bx+by*by+bz*bz
    t=(qx*bx+qy*by+qz*bz)/l; t=min(1.,max(0.,t))
    dx=(qx-bx*t)/sx; dy=(qy-by*t)/sy; dz=qz-bz*t
    return (np.sqrt(dx*dx+dy*dy+dz*dz)-(a[3]+(a[7]-a[3])*t))*min(sx,sy)
@njit(fastmath=True)
def smin(a,b,k):
    h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*h*k/6.
@njit(fastmath=True)
def sdf(x,y,z,P,jaw):
    x=abs(x); g=np.full(7,9.)
    for i in range(P.shape[0]):
        gi=int(P[i,10])
        if (gi==6)!=jaw: continue
        d=rcone(x,y,z,P[i]); g[gi]=smin(g[gi],d,P[i,11]*2.) if g[gi]<8.9 else d
        if P[i,0]>.01 and x<1.2:       # mirrored twin so the midline stays smooth
            d2=rcone(-x,y,z,P[i]); g[gi]=smin(g[gi],d2,P[i,11]*2.)
    if jaw: return g[6]
    d=smin(g[0],g[1],.7); d=smin(d,g[2],.6); d=smin(d,g[3],.75); d=smin(d,g[4],.8); d=smin(d,g[5],.35)
    # eye socket, nostril, mouth roof
    ex=x-.36; ey=y-2.72; ez=z-9.93; s=np.sqrt(ex*ex+ey*ey*1.6+ez*ez*.6)-.105; d=-smin(-d,s,.1)
    ex=x-.17; ey=y-2.5; ez=z-11.33; s=np.sqrt(ex*ex+ey*ey+ez*ez)-.05; d=-smin(-d,s,.05)
    m=max(max((x/1.0-(.27-.1*(z-9.7)/1.6)),abs(y-2.22)-.13),max(9.35-z,z-11.32)); d=-smin(-d,m,.08)
    return d
@njit(parallel=True,fastmath=True)
def grid(xs,ys,zs,P,jaw):
    o=np.empty((xs.size,ys.size,zs.size),np.float32)
    for i in prange(xs.size):
        for j in range(ys.size):
            for k in range(zs.size): o[i,j,k]=sdf(xs[i],ys[j],zs[k],P,jaw)
    return o
@njit(parallel=True)
def grads(p,P,jaw):
    n=np.empty_like(p); e=.012
    for i in prange(p.shape[0]):
        x,y,z=p[i]
        a=sdf(x+e,y,z,P,jaw)-sdf(x-e,y,z,P,jaw); b=sdf(x,y+e,z,P,jaw)-sdf(x,y-e,z,P,jaw); c=sdf(x,y,z+e,P,jaw)-sdf(x,y,z-e,P,jaw)
        l=np.sqrt(a*a+b*b+c*c)+1e-9; n[i,0]=a/l;n[i,1]=b/l;n[i,2]=c/l
    return n
@njit(parallel=True)
def ao(p,n,P):
    o=np.empty(p.shape[0])
    for i in prange(p.shape[0]):
        s=0.;w=0.
        for h in (.06,.14,.3,.6,1.1):
            d=sdf(p[i,0]+n[i,0]*h,p[i,1]+n[i,1]*h,p[i,2]+n[i,2]*h,P,False); s+=(max(0.,h-d))/h/ (1+h); w+=1/(1+h)
        o[i]=max(0.,1-1.25*s/w)
    return o

def mesh(lo,hi,h,jaw):
    xs=np.arange(lo[0],hi[0],h);ys=np.arange(lo[1],hi[1],h);zs=np.arange(lo[2],hi[2],h)
    f=grid(xs,ys,zs,P,jaw); v,t,_,_=measure.marching_cubes(f,0,spacing=(h,h,h)); return v+np.array(lo),t[:,::-1]
def decimate(v,t,target):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m=bpy.data.meshes.new('m'); m.from_pydata(v.tolist(),[],t.tolist()); o=bpy.data.objects.new('m',m); bpy.context.collection.objects.link(o)
    d=o.modifiers.new('d','DECIMATE'); d.ratio=target/len(t); d.use_symmetry=False
    tri=o.modifiers.new('t','TRIANGULATE'); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vv=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',vv); tt=np.empty(len(e.polygons)*3,int); e.polygons.foreach_get('vertices',tt)
    return vv.reshape(-1,3),tt.reshape(-1,3)

print('sculpt'); 
v1,t1=mesh((-10,-4.6,-17.2),(10,3.4,8.9),.075,False)
v2,t2=mesh((-1.2,1.7,8.5),(1.2,3.4,11.8),.022,False)
# split at z=8.8: keep body triangles below and head triangles above, small overlap hides the joint
t1=t1[(v1[t1][:,:,2].max(1)<8.87)]; t2=t2[(v2[t2][:,:,2].min(1)>8.6)]
v3,t3=mesh((-.8,1.6,8.8),(.8,2.7,11.6),.022,True)
def clean(v,t):
    u,i=np.unique(t,return_inverse=True); return v[u],i.reshape(-1,3)
v1,t1=clean(v1,t1); v2,t2=clean(v2,t2)
print(len(t1),len(t2),len(t3))
v1,t1=decimate(v1,t1,46000); v2,t2=decimate(v2,t2,15000); v3,t3=decimate(v3,t3,5000)

# ---------------------------------------------------------------- per-limb UVs so scales run along the body
CH=[]  # chain: points, radii, bones, scales-around
CH.append(('spine',[(0,.1,-16.6)][:0]+[np.array(q) for q in ([(0,.26,-16.6)]+TAIL[::-1]+[(0,-.1,-2.0),(0,-.05,-.6),(0,0,.8),(0,.3,2.1)]+NECK+[(0,2.55,9.05),(0,2.5,10.4),(0,2.36,11.5)])],
   [.06]+tr[:-1][::-1]+[.95,1.05,1.3,1.25]+nr+[.5,.36,.2],56))
for m in (1,-1):
    q=lambda a:np.array([a[0]*m,a[1],a[2]])
    CH.append(('leg',[q(L['hip']),q(L['knee']),q(L['ank']),q(L['ball']),q((1.6,-4.1,-.4))],[.8,.36,.24,.24,.2],26))
    CH.append(('arm',[q(W['sh']),q((2.8,1.25,1.15)),q(W['el']),q(W['wr'])],[.6,.42,.3,.22],24))
def project(pts,ch):
    # soft blend over the segments, unclamped along each axis, so scales never smear at the joints
    _,c,r,n=ch; acc=0; SC=[];SS=[];AX=[];AY=[]
    for i in range(len(c)-1):
        d=c[i+1]-c[i]; l=np.linalg.norm(d); dn=d/l; t=((pts-c[i])@dn)/l; tc=np.clip(t,-.2 if i==0 else 0,1.2 if i==len(c)-2 else 1); tu=np.clip(t,-1.2,2.2)
        off=pts-(c[i]+np.outer(tc*l,dn)); perp=pts-(c[i]+np.outer(t*l,dn)); dist=np.linalg.norm(off,axis=1); rad=r[i]+(r[i+1]-r[i])*np.clip(tc,0,1)
        ds=l/((r[i]+r[i+1])/2)*n/(2*np.pi); up=np.array([0,1.,0]) if abs(dn[1])<=.8 else np.array([0,0,1.])
        sx=np.cross(up,dn); sx/=np.linalg.norm(sx); sy=np.cross(dn,sx); k=np.linalg.norm(perp,axis=1)+1e-6
        SC.append(dist/np.maximum(rad,.05)); SS.append(acc+tu*ds); AX.append(perp@sx/k); AY.append(perp@sy/k); acc+=ds
    SC,SS,AX,AY=map(np.array,(SC,SS,AX,AY)); m=SC.min(0); w=np.exp(-(SC-m)*9); w/=w.sum(0)
    return m,np.arctan2((w*AX).sum(0),(w*AY).sum(0))/(2*np.pi)*n,(w*SS).sum(0),m
EDGE=[]
def uvsplit(v,t,only=None):
    pr=[project(v,c) for c in CH]; sc=np.stack([p[0] for p in pr]); 
    if only is not None: owner=np.zeros(len(v),int)
    else:
        sc[0]*=.92; owner=sc.argmin(0)
    to=np.array([np.bincount(owner[a],minlength=len(CH)).argmax() for a in t])
    key={};nv=[];uv=[];nt=[];ch=[]
    for a,o in zip(t,to):
        n=CH[o][3]; us=[pr[o][1][i] for i in a]; m=max(us)
        row=[]
        for i,u in zip(a,us):
            w=1 if m-u>n/2 else 0; k=(i,o,w)
            if k not in key: key[k]=len(nv); nv.append(i); uv.append((u+w*n,pr[o][2][i])); ch.append(o)
            row.append(key[k])
        nt.append(row)
    # how close a vertex is to another limb's scale direction: the shader blends the seam there
    if only is None: q=np.sort(sc,0); EDGE.append(np.clip(1-(q[1]-q[0])/.55,0,1)[np.array(nv)])
    else: EDGE.append(np.zeros(len(nv)))
    return np.array(nv),np.array(uv),np.array(nt),np.array(ch)

# ---------------------------------------------------------------- skin weights: distance to bone segments, limb aware
SEG=[]
def seg(n,a,b,rad,limb): SEG.append((BI[n],np.array(a,float),np.array(b,float),rad,limb))
seg('hips',(0,0,-3.2),(0,0,-1.2),1.,0); seg('root',(0,0,-1.2),(0,0,.4),1.1,0); seg('chest',(0,0,.4),(0,.5,2.7),1.3,0)
for i in range(7): seg(f'neck{i}',NECK[i],NECK[i+1] if i<6 else (0,2.55,9.0),nr[i],0)
seg('head',(0,2.55,9.0),(0,2.4,11.4),.5,0)
for i in range(10): seg(f'tail{i}',TAIL[i],TAIL[i+1] if i<9 else (0,.26,-16.6),tr[i],0)
for s,m,l in(('L',1,1),('R',-1,2)):
    q=lambda a:(a[0]*m,a[1],a[2])
    seg('thigh'+s,q((1.1,-.6,-1.7)),q(L['knee']),.5,l); seg('shin'+s,q(L['knee']),q(L['ank']),.3,l); seg('foot'+s,q(L['ank']),q(L['ball']),.24,l); seg('toes'+s,q(L['ball']),q((1.6,-4.1,-.4)),.3,l)
    seg('arm'+s,q((1.3,1.05,1.85)),q(W['el']),.45,l+2); seg('fore'+s,q(W['el']),q(W['wr']),.3,l+2); seg('hand'+s,q(W['wr']),q((9.4,1.45,2.8)),.25,l+2)
def weights(v):
    D=[]
    for b,a,c,r,l in SEG:
        d=c-a; t=np.clip(((v-a)@d)/(d@d),0,1); D.append(np.maximum(np.linalg.norm(v-(a+np.outer(t,d)),axis=1)-r*.75,.02)/ (r**.35))
    D=np.array(D).T; w=1/D**3.2
    side=np.array([0 if l==0 else (1 if l in(1,3) else -1) for *_,l in SEG]); w[(v[:,0:1]*side[None])<-.05]=0
    ix=np.argsort(-w,axis=1)[:,:4]; ww=np.take_along_axis(w,ix,1); ww/=ww.sum(1,keepdims=True)
    return np.array([s[0] for s in SEG])[ix],ww

parts={'skin':[], 'horn':[], 'mouth':[], 'eye':[], 'wing':[], 'saddle':[]}
def add(part,v,n,uv,t,j,w,c): parts[part].append((v,n,uv,t,j,w,c))
for (v,t,jaw) in((v1,t1,0),(v2,t2,0),(v3,t3,1)):
    n=grads(v,P,bool(jaw)); a=ao(v,n,P) if not jaw else np.ones(len(v))*.85
    if jaw: j=np.tile([BI['jaw'],0,0,0],(len(v),1)); w=np.tile([1.,0,0,0],(len(v),1))
    else: j,w=weights(v)
    iv,uv,nt,ch=uvsplit(v,t,0 if (jaw or v is v2) else None)
    vv=v[iv];nn=n[iv]
    # colour: r = AO, g = belly mask, b = mouth interior, a = head/fine scale mask
    belly=np.where(ch==0,np.clip((-nn[:,1]-.15)*1.6,0,1),0.)
    inner=np.zeros(len(vv)); hz=(vv[:,2]>9.3)*np.clip((11.22-vv[:,2])*8,0,1)
    if jaw: inner=np.clip((nn[:,1]-.35)*3,0,1)*(np.abs(vv[:,0])<.3-.1*(vv[:,2]-9.7)/1.6)*hz
    else: inner=((np.abs(vv[:,0])<.3-.1*(vv[:,2]-9.7)/1.6)&(vv[:,1]<2.37)&(vv[:,1]>2.05))*hz*np.clip((-nn[:,1]+.1)*3,0,1)
    fine=np.clip((vv[:,2]-8.2)/1.0,0,1)
    add('skin',vv,nn,uv,nt,j[iv],w[iv],np.stack([a[iv],belly,inner,fine],1))

# ---------------------------------------------------------------- swept horns, claws, spikes, finger bones
def tube(pts,rad,sides=8,flat=1.,up=V(0,1,0),cap=True):
    pts=np.array(pts,float); n=len(pts); T=np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); vs=[];ns=[];uv=[]
    L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    for i in range(n):
        s=np.cross(up,T[i]); 
        if np.linalg.norm(s)<1e-3: s=np.array([1.,0,0])
        s/=np.linalg.norm(s); q=np.cross(T[i],s)
        for k in range(sides+1):
            a=2*np.pi*k/sides; d=s*np.cos(a)*flat+q*np.sin(a); nn=s*np.cos(a)/max(flat,.2)+q*np.sin(a); vs.append(pts[i]+d*rad[i]); ns.append(nn/np.linalg.norm(nn)); uv.append((k/sides*2,L_[i]*1.2))
    t=[]
    for i in range(n-1):
        for k in range(sides):
            a=i*(sides+1)+k; b=a+sides+1; t+=[(a,a+1,b),(a+1,b+1,b)]
    return np.array(vs),np.array(ns),np.array(uv),np.array(t)
def bez(a,b,c,d,n=9): 
    t=np.linspace(0,1,n)[:,None]; a,b,c,d=map(lambda q:np.array(q,float),(a,b,c,d)); return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
def rigid(part,geo,bn,col=(1,0,0,0),wf=None):
    v,n,uv,t=geo; j=np.tile([BI[bn],0,0,0],(len(v),1)); w=np.tile([1.,0,0,0],(len(v),1))
    if wf is not None: j,w=wf(v)
    add(part,v,n,uv,t,j,w,np.tile(np.array(col,float),(len(v),1)))
def horn(a,b,c,d,r0,bn,n=10,sides=8,flat=1.,part='horn'):
    k=np.linspace(0,1,n); rigid(part,tube(bez(a,b,c,d,n),r0*(1-k)**.8*(1+.05*np.sin(k*40))+.004,sides,flat),bn,(1,0,0,0))
for m in(1,-1):
    q=lambda x,y,z:(x*m,y,z)
    horn(q(.27,2.95,9.15),q(.42,3.25,8.8),q(.62,3.62,8.0),q(.56,3.72,7.0),.155,'head',14,10)          # main horns
    horn(q(.4,2.8,9.05),q(.62,2.95,8.7),q(.85,3.05,8.2),q(.92,3.12,7.7),.1,'head')
    horn(q(.44,2.6,9.0),q(.7,2.62,8.75),q(.9,2.6,8.4),q(1.0,2.62,8.05),.08,'head')
    horn(q(.42,2.4,9.05),q(.62,2.32,8.85),q(.78,2.22,8.6),q(.84,2.18,8.3),.07,'head')
    horn(q(.33,2.95,9.75),q(.4,3.05,9.62),q(.45,3.12,9.45),q(.46,3.16,9.25),.05,'head',7,6)              # brow spikes
    horn(q(.35,2.9,9.95),q(.41,2.97,9.86),q(.44,3.02,9.74),q(.45,3.05,9.6),.036,'head',7,6)
    horn(q(.4,2.22,9.4),q(.52,2.1,9.25),q(.6,2.02,9.05),q(.62,1.98,8.8),.055,'jaw',7,6)
    horn(q(.34,2.1,9.75),q(.42,1.98,9.66),q(.48,1.9,9.5),q(.5,1.86,9.3),.042,'jaw',7,6)
    horn(q(.06,2.02,11.0),q(.08,1.92,10.96),q(.08,1.86,10.86),q(.08,1.84,10.72),.035,'jaw',6,6)
    # teeth, upper and lower, uneven
    for i in range(13):
        z=11.28-i*.125; x=.12+.17*min(1,(11.35-z)/1.3)**.7; ln=(.17 if i in(1,2,5) else .1)*(1+.25*rng.random())
        horn(q(x,2.29,z),q(x+.01,2.24,z),q(x+.01,2.24-ln*.5,z-.01),q(x-.005,2.26-ln,z-.05),.026 if ln<.14 else .036,'head',5,6,part='mouth')
    for i in range(11):
        z=11.12-i*.13; x=.09+.17*min(1,(11.25-z)/1.3)**.7; ln=(.16 if i in(0,3) else .09)*(1+.25*rng.random())
        horn(q(x,2.17,z),q(x+.01,2.2,z),q(x+.012,2.2+ln*.5,z-.01),q(x,2.19+ln,z-.05),.024 if ln<.13 else .034,'jaw',5,6,part='mouth')
    s='L' if m>0 else 'R'
    for e,d in TOES:
        d=d*V(1,1,1); a=e-d*.05; horn(q(*a),q(*(e+d*.2+V(0,.06,0))),q(*(e+d*.38+V(0,-.04,0))),q(*(e+d*.46+V(0,-.26,0))),.1,'toes'+s if d[2]>0 else 'foot'+s,8,8)
    horn(q(9.0,1.5,2.9),q(9.1,1.75,3.35),q(9.15,1.6,3.75),q(9.12,1.15,3.85),.13,'hand'+s,9,8)             # thumb claw
    horn(q(8.75,1.5,2.9),q(8.7,1.6,3.2),q(8.62,1.5,3.42),q(8.6,1.25,3.5),.08,'hand'+s,8,8)
    horn(q(4.5,1.45,.2),q(4.55,1.6,-.1),q(4.6,1.6,-.4),q(4.65,1.5,-.75),.09,'fore'+s,8,8)               # elbow spur
    # wing fingers
    for f in range(4):
        a,b,c=[np.array(q(*x)) for x in W[f'f{f}']]; tt=np.linspace(0,1,9)
        pts=[a+(b-a)*k for k in tt]+[b+(c-b)*k+V(0,-.0,0)-V(0,.12,0)*k*k for k in tt[1:]]; r0=[.17,.14,.13,.12][f]
        rad=[r0*(1-.35*k)+(.05*r0/.15 if k in(0.,1.) else 0) for k in tt]+[r0*.65*(1-.88*k) for k in tt[1:]]
        ja,jb=BI[f'f{f}a{s}'],BI[f'f{f}b{s}']; ax=(b-a)/np.linalg.norm(b-a); la=np.linalg.norm(b-a)
        def wf(v,ja=ja,jb=jb,a=a,ax=ax,la=la):
            k=np.clip(((v-a)@ax-la)/.5+.5,0,1); return np.tile([ja,jb,0,0],(len(v),1)),np.stack([1-k,k,0*k,0*k],1)
        g=tube(pts,rad,8); g=(g[0],g[1],g[2]*[12/2,3.5],g[3]); rigid('skin',g,f'f{f}a{s}',(.95,0,0,.6),wf)
# dorsal spines: neck, back (gap for the rider), tail
def dorsal(z,y,h,bn,lean=.75,r=None):
    r=r or h*.22; rigid('horn',tube(bez((0,y-.1,z+.12*h),(0,y+h*.5,z-.1*h),(0,y+h*.85,z-lean*h*.6),(0,y+h,z-lean*h),7),r*(1-np.linspace(0,1,7))**.75+.004,8,.45,up=V(0,0,1)),bn)
def surf(z):
    ys=np.arange(4.,-1,-.02)
    for y in ys:
        if sdf(0.,y,z,P,False)<0: return y
    return 0
for z in np.arange(8.35,3.1,-.42):
    i=int(np.argmin([abs(z-(NECK[k][2]+.45)) for k in range(7)])); dorsal(z,surf(z),.34+.3*np.sin((8.6-z)/5.5*np.pi)+.06*rng.random(),f'neck{i}')
for z in (-.02,-.5,-1.05,-1.6,-2.15,-2.7): dorsal(z,surf(z),.5+.08*rng.random(),'root' if z>-1.2 else 'hips')
for z in np.arange(-3.25,-15.9,-.46):
    i=int(np.argmin([abs(z-(TAIL[k][2]-.65)) for k in range(10)])); dorsal(z,surf(z),.56*(1-(-z-3)/14.5)+.12,f'tail{i}')
for m in(1,-1):   # tail blade
    horn((.02*m,.24,-15.7),(.3*m,.26,-16.1),(.55*m,.27,-16.7),(.45*m,.28,-17.5),.12,'tail9',9,8,.6)
horn((0,.25,-16.2),(0,.27,-16.8),(0,.28,-17.4),(0,.3,-18.2),.11,'tail9',8,8)
# eyes and tongue
def ball(c,r,bn,part):
    u,vv=np.meshgrid(np.linspace(0,2*np.pi,17),np.linspace(0,np.pi,11)); n=np.stack([np.sin(vv)*np.cos(u),np.cos(vv),np.sin(vv)*np.sin(u)],-1).reshape(-1,3)
    t=[]
    for i in range(10):
        for k in range(16): a=i*17+k; t+=[(a,a+1,a+17),(a+1,a+18,a+17)]
    rigid(part,(np.array(c)+n*r,n,np.stack([u,vv],-1).reshape(-1,2),np.array(t)),bn,(1,0,0,0))
for m in(1,-1): ball((.315*m,2.715,9.95),.07,'head','eye')
rigid('mouth',tube(bez((0,2.1,9.5),(0,2.18,10.0),(0,2.2,10.5),(0,2.17,10.95),9),.1*np.array([1,1,1,.95,.9,.8,.65,.45,.05]),10,1.5),'jaw',(1,1,0,0))

# ---------------------------------------------------------------- saddle: leather laid over the real back, girths, seat, pommel and foot rests
SEATZ=1.12; YS=surf(SEATZ); print('seat',YS)
Q=[]; q_=lambda a,ra,b,rb,sx=1,sy=1:Q.append([*a,ra,*b,rb,sx,sy,0,.03])
q_((0,YS+.12,.82),.17,(0,YS+.12,1.46),.15,1.0,1.0); q_((0,YS+.30,.86),.15,(0,YS+.27,1.34),.12,1.12,.62); q_((-.15,YS+.36,.76),.038,(.15,YS+.36,.76),.038); q_((0,YS+.24,.80),.12,(0,YS+.36,.77),.05,1.6,.6)
q_((0,YS+.22,1.50),.12,(0,YS+.44,1.60),.05); q_((-.16,YS+.60,1.615),.021,(.16,YS+.60,1.615),.021); 
for m_ in(1,-1): q_((m_*.05,YS+.40,1.60),.022,(m_*.10,YS+.60,1.615),.02); q_((m_*.20,YS+.12,1.22),.03,(m_*.40,YS-.02,1.27),.026); q_((m_*.33,YS-.005,1.25),.03,(m_*.53,YS-.03,1.27),.028)
Q=np.array(Q,float)
@njit(parallel=True,fastmath=True)
def sgrid(xs,ys,zs,P,Q,ys0):
    o=np.empty((xs.size,ys.size,zs.size),np.float32)
    for i in prange(xs.size):
        for j in range(ys.size):
            for k in range(zs.size):
                x,y,z=xs[i],ys[j],zs[k]; d=sdf(x,y,z,P,False); s=9.
                for n in range(Q.shape[0]): s=smin(s,rcone(x,y,z,Q[n]),.05) if s<8.9 else rcone(x,y,z,Q[n])
                lim=max(abs(z-1.12)-(.62-.10*abs(x)),.55-y); b=max(max(-.03-d,d-.045),lim)                          # blanket
                hem=max(max(-.03-d,d-.070),max(abs(lim+.045)-.028,lim)); g=max(max(-.03-d,d-.035),min(abs(z-.74),abs(z-1.52))-.055)   # stitched hem, girths
                o[i,j,k]=min(min(s,b),min(hem,g))
    return o
h_=.022; lo_=np.array([-1.75,-1.75,.3]); f_=sgrid(np.arange(lo_[0],1.75,h_),np.arange(lo_[1],YS+.8,h_),np.arange(lo_[2],1.95,h_),P,Q,YS); v,t,_,_=measure.marching_cubes(f_,0,spacing=(h_,)*3); v=v+lo_; v,t=decimate(v,t,14000)
n=np.zeros_like(v); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
for c_ in range(3): np.add.at(n,t[:,c_],fn)
n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; dS=np.array([sdf(*p,P,False) for p in v])
if np.mean([sdf(*(p+q*.02),P,False)-sdf(*(p-q*.02),P,False) for p,q in zip(v[::50],n[::50])])<0: n=-n
j,w=weights(v); ch_=BI['chest']; rigid_=(dS>.09); j[rigid_]=[ch_,0,0,0]; w[rigid_]=[1,0,0,0]
add('saddle',v,n,np.stack([np.arctan2(v[:,0],v[:,1]+.2)*1.5,v[:,2]],1),t,j,w,np.stack([np.clip(.45+dS*3,.35,1),rigid_*1.,np.clip(dS*8,0,1),0*dS],1))

# ---------------------------------------------------------------- wing membrane
def polyline(pts,n):
    pts=np.array(pts,float); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; s=np.linspace(0,L_[-1],n)
    return np.stack([np.interp(s,L_,pts[:,k]) for k in range(3)],1),s/L_[-1]
def boneweights(names,joints,k):  # weight row for a point at fraction k on a two-bone line
    return names,k
NV=22
def fingerline(f,m):
    a,b,c=[np.array((x[0]*m,x[1],x[2])) for x in W[f'f{f}']]; la,lb=np.linalg.norm(b-a),np.linalg.norm(c-b); s=np.linspace(0,1,NV)*(la+lb)
    p=np.array([a+(b-a)*x/la if x<la else b+(c-b)*(x-la)/lb-V(0,.12,0)*((x-la)/lb)**2 for x in s]); k=np.clip((s-la)/.5+.5,0,1); sd='L' if m>0 else 'R'
    w=np.zeros((NV,len(order))); w[:,BI[f'f{f}a{sd}']]=1-k; w[:,BI[f'f{f}b{sd}']]=k; return p,w
def patch(PA,WA,PB,WB,scallop,sag,m,nu=14,vfree=True,uoff=0):
    vs=[];ws=[];uv=[];bl=[]
    for iu,u in enumerate(np.linspace(0,1,nu)):
        cut=1-scallop*(4*u*(1-u))**.8 if vfree else 1
        kk=np.linspace(0,1,NV)*cut*(NV-1); i0=np.minimum(kk.astype(int),NV-2); f=(kk-i0)[:,None]
        a=PA[i0]*(1-f)+PA[i0+1]*f; b=PB[i0]*(1-f)+PB[i0+1]*f; wa=WA[i0]*(1-f)+WA[i0+1]*f; wb=WB[i0]*(1-f)+WB[i0+1]*f
        vv=np.linspace(0,1,NV); b_=4*u*(1-u)*np.sin(np.pi*np.clip(vv*.85+.08,0,1)); q=a*(1-u)+b*u; q[:,1]+=sag*b_
        vs.append(q); ws.append(wa*(1-u)+wb*u); uv.append(np.stack([np.full(NV,u+uoff),kk/(NV-1)],1)); bl.append(np.stack([np.ones(NV),b_,np.minimum(np.abs(u-.5)*2,1)*np.ones(NV),vv],1))
    v=np.concatenate(vs);w=np.concatenate(ws);uv=np.concatenate(uv);bl=np.concatenate(bl);t=[]
    for i in range(nu-1):
        for k in range(NV-1):
            a=i*NV+k;b=a+NV; t+=[(a,b,a+1),(a+1,b,b+1)]
    t=np.array(t)
    if m<0: t=t[:,::-1]
    n=np.zeros_like(v); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    for c in range(3): np.add.at(n,t[:,c],fn)
    n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    if n[:,1].mean()<0: n=-n; t=t[:,::-1]
    ix=np.argsort(-w,axis=1)[:,:4]; ww=np.take_along_axis(w,ix,1); ww/=ww.sum(1,keepdims=True)
    add('wing',v,n,uv,t,ix,ww,bl)
def wline(pts,names,m,n=NV):
    p,s=polyline([(x[0]*m,x[1],x[2]) for x in pts],n); w=np.zeros((n,len(order))); kn=np.linspace(0,1,len(names))
    # interpolate the weights by arc length between the named knots
    q=np.array(pts,float); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; L_/=L_[-1]
    for i in range(n):
        j=min(np.searchsorted(L_,s[i],side='right')-1,len(names)-2); k=(s[i]-L_[j])/(L_[j+1]-L_[j]); w[i,BI[names[j]]]+=1-k; w[i,BI[names[j+1]]]+=k
    return p,w
for m,s in((1,'L'),(-1,'R')):
    F=[fingerline(f,m) for f in range(4)]
    patch(*F[0],*F[1],.20,.14,m,uoff=0); patch(*F[1],*F[2],.20,.16,m,uoff=1); patch(*F[2],*F[3],.17,.16,m,uoff=2)
    # finger 3 -> arm and flank: lines leave the arm and run back to the trailing edge
    A=F[3]
    lines=[A]
    arm=[(8.6,1.38,2.45),(6.6,1.42,1.3),(4.5,1.33,.3),(2.9,1.15,.9),(1.35,.75,.9)]
    an=[('hand'+s,),('fore'+s,),('fore'+s,),('arm'+s,),('chest',)]
    end=[(6.9,.73,-7.0),(5.35,.7,-5.5),(3.9,.6,-4.7),(2.4,.45,-4.1),(.72,.15,-3.9)]; en=[f'f3b{s}',f'f3b{s}','hips','hips','hips']
    for i in range(1,5):
        a,b=arm[i],end[i]; md=((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2); nm=an[i][0]
        w_=np.zeros((NV,len(order))); p_,_=polyline([(x[0]*m,x[1],x[2]) for x in(a,b)],NV); k=np.linspace(0,1,NV)
        w_[:,BI[nm]]+=(1-k)**1.0
        if i==1: w_[:,BI[f'f3b{s}']]+=k*.55; w_[:,BI[f'f3a{s}']]+=k*.1; w_[:,BI['hips']]+=k*.35
        elif i==2: w_[:,BI[f'f3b{s}']]+=k*.22; w_[:,BI['hips']]+=k*.78
        else: w_[:,BI['hips']]+=k
        lines.append((p_,w_))
    for i in range(4): patch(*lines[i],*lines[i+1],.05,.12,m,8,uoff=3+i*.5)
    # leading-edge web between shoulder, elbow and wrist
    f=wline([(1.05,1.25,2.5),(4.9,1.5,2.35),(8.8,1.5,2.95)],['chest','arm'+s,'hand'+s],m); g=wline([(1.1,1.2,2.2),(4.5,1.45,.55),(8.75,1.48,2.7)],['arm'+s,'fore'+s,'hand'+s],m)
    patch(*f,*g,0,.05,m,8,False,uoff=5)

# ---------------------------------------------------------------- GLB
buf=bytearray(); views=[];acc=[]
def push(a,ct,ty,target=None,mm=False):
    while len(buf)%4: buf.append(0)
    o=len(buf); buf.extend(a.tobytes()); v=dict(buffer=0,byteOffset=o,byteLength=a.nbytes); 
    if target: v['target']=target
    views.append(v); d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
    if mm: d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(d); return len(acc)-1
nodes=[]; 
for n in order:
    p,q=bones[n]; nodes.append(dict(name=n,translation=(q-(bones[p][1] if p else 0)).tolist(),children=[BI[c] for c in order if bones[c][0]==n]))
    if not nodes[-1]['children']: del nodes[-1]['children']
ib=np.tile(np.eye(4,dtype=np.float32),(len(order),1,1)); 
for i,n in enumerate(order): ib[i,3,:3]=-bones[n][1]
meshes=[];mats=[]; tot=0
for part,lst in parts.items():
    o=0;cat=[[] for _ in range(7)]
    for v,n,uv,t,j,w,c in lst:
        cat[0].append(v);cat[1].append(n);cat[2].append(uv);cat[3].append(np.asarray(t)+o);cat[4].append(j);cat[5].append(w);cat[6].append(c);o+=len(v)
    v,n,uv,t,j,w,c=[np.concatenate(x) for x in cat]; fl=((np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])*n[t].mean(1)).sum(1)<0); print(part,'flipped',fl.mean()); t[fl]=t[fl][:,::-1]; tot+=len(t); print(part,len(v),len(t)); assert len(v)<2**32 and np.isfinite(v).all() and np.isfinite(n).all()
    edge=np.zeros(len(v))
    if part=='skin': e_=np.concatenate(EDGE); edge[:len(e_)]=e_
    a=dict(_EDGE=push(edge.astype('<f4'),5126,'SCALAR',34962),POSITION=push(v.astype('<f4'),5126,'VEC3',34962,True),NORMAL=push(n.astype('<f4'),5126,'VEC3',34962),TEXCOORD_0=push(uv.astype('<f4'),5126,'VEC2',34962),
      JOINTS_0=push(j.astype('<u2'),5123,'VEC4',34962),WEIGHTS_0=push(w.astype('<f4'),5126,'VEC4',34962),COLOR_0=push(c.astype('<f4'),5126,'VEC4',34962))
    ix=push(t.reshape(-1).astype('<u4'),5125,'SCALAR',34963); mats.append(dict(name=part,doubleSided=part=='wing')); meshes.append(dict(name=part,primitives=[dict(attributes=a,indices=ix,material=len(mats)-1)]))
ibm=push(ib.reshape(-1,16),5126,'MAT4'); sc=[0]
for i,m in enumerate(meshes): nodes.append(dict(name='mesh_'+m['name'],mesh=i,skin=0)); sc.append(len(nodes)-1)
g=dict(asset=dict(version='2.0',generator='build_dragon.py'),scene=0,scenes=[dict(nodes=sc)],nodes=nodes,meshes=meshes,materials=mats,skins=[dict(joints=list(range(len(order))),inverseBindMatrices=ibm,skeleton=0)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))])
js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); buf+=b'\0'*(-len(buf)%4)
os.makedirs(os.path.dirname(OUT),exist_ok=True)
open(OUT,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
print('seat_y',YS); print('tris',tot,'bones',len(order),os.path.getsize(OUT)//1024,'KB')
