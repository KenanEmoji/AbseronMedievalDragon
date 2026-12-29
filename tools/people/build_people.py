"""Sculpts the rider and the townsfolk from signed-distance shapes -> public/models/people.glb
Metres, +Y up, +Z forward, +X = left hand. Vertex colour (1,1,1) = first cloth tint, (1,0,1) = second cloth tint."""
import numpy as np, json, struct, os, sys
from numba import njit, prange
from skimage import measure
import bpy
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/models/people.glb'); V=lambda *a:np.array(a,float)
hexc=lambda h:tuple((int(h[i:i+2],16)/255)**2.2 for i in(0,2,4)); SK=hexc('c08e6a'); T1=(1,1,1); T2=(1,0,1); LEATHER=hexc('4a3020'); DARK=hexc('2a1c14'); STEEL=hexc('656a72'); HAIR=hexc('1f1611'); LINEN=hexc('c9b894'); GOLD=hexc('a8823c')
class S:
    def __init__(s): s.p=[];s.c=[];s.l=[]
    # round cone a->b; sx widens x, sz widens z; layer: shapes of one layer blend, later layers are laid over earlier
    def cone(s,a,ra,b,rb,col,k=.02,sx=1,sz=1,limb=(0,0,0,0,0),lay=0,fold=0,ymin=-9): s.p.append([*a,ra,*b,rb,sx,sz,k,lay,fold,ymin]); s.c.append(col); s.l.append(limb)
@njit(fastmath=True)
def prim(x,y,z,a):
    ux=a[4]-a[0];uy=a[5]-a[1];uz=a[6]-a[2]; qx=x-a[0];qy=y-a[1];qz=z-a[2]; t=(qx*ux+qy*uy+qz*uz)/(ux*ux+uy*uy+uz*uz+1e-12); t=min(1.,max(0.,t))
    dx=(qx-ux*t)/a[8];dy=qy-uy*t;dz=(qz-uz*t)/a[9]; r=a[3]+(a[7]-a[3])*t
    if a[12]>0: r+=a[12]*t*np.sin(np.arctan2(dx,dz)*9.+t*2.)+a[12]*.5*t*np.sin(np.arctan2(dx,dz)*17.+1.3)
    return max((np.sqrt(dx*dx+dy*dy+dz*dz)-r)*min(min(a[8],a[9]),1.),a[13]-y)
@njit(fastmath=True)
def smin(a,b,k):
    h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*h*k/6.
@njit(fastmath=True)
def field(x,y,z,P):
    g=np.full(8,9.)
    for i in range(P.shape[0]):
        l=int(P[i,11]); d=prim(x,y,z,P[i]); g[l]=smin(g[l],d,P[i,10]*2+1e-4) if g[l]<8.9 else d
    d=9.
    for i in range(7): d=min(d,g[i]) if d>8.9 or g[i]>8.9 else smin(d,g[i],.006)
    if g[7]<8.9: d=-smin(-d,g[7],.008)       # layer 7 carves
    return d
@njit(parallel=True,fastmath=True)
def grid(X,Y,Z,P):
    o=np.empty((X.size,Y.size,Z.size),np.float32)
    for i in prange(X.size):
        for j in range(Y.size):
            for k in range(Z.size): o[i,j,k]=field(X[i],Y[j],Z[k],P)
    return o
def decimate(v,t,n):
    if len(t)<=n: return v,t
    bpy.ops.wm.read_factory_settings(use_empty=True); m=bpy.data.meshes.new('m'); m.from_pydata(v.tolist(),[],t.tolist()); o=bpy.data.objects.new('m',m); bpy.context.collection.objects.link(o)
    d=o.modifiers.new('d','DECIMATE'); d.ratio=n/len(t); o.modifiers.new('t','TRIANGULATE'); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); vv=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',vv); tt=np.empty(len(e.polygons)*3,int); e.polygons.foreach_get('vertices',tt); return vv.reshape(-1,3),tt.reshape(-1,3)
def mesh(s,h,n):
    P=np.array(s.p,float); r=np.maximum(P[:,3],P[:,7])*np.maximum(P[:,8],P[:,9]).clip(1)+P[:,12]*2+3*h; pos=P[:,11]<7; lo=np.minimum(P[:,0:3],P[:,4:7])[pos].min(0)-r[pos].max(); hi=np.maximum(P[:,0:3],P[:,4:7])[pos].max(0)+r[pos].max()
    A=[np.arange(lo[i],hi[i],h) for i in range(3)]; f=grid(*A,P); v,t,_,_=measure.marching_cubes(f,0,spacing=(h,)*3); v=v+lo; v,t=decimate(v,t,n)
    # slide vertices onto the seams between materials so cloth, skin and metal meet along clean lines
    pal,pi=np.unique(np.array(s.c),axis=0,return_inverse=True); pi=pi.ravel(); sel=P[:,11]<7
    def cd(q): 
        d=np.array([prim(*q,a)-a[11]*.0015 if a[11]<7 else 9 for a in P]); return np.array([d[(pi==k)&sel].min() if ((pi==k)&sel).any() else 9 for k in range(len(pal))])
    for _ in range(2 if h<.013 else 0):
        cv=np.array([cd(q) for q in v]); own=cv.argmin(1); E=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); el=np.linalg.norm(v[E[:,0]]-v[E[:,1]],axis=1); ln=np.zeros(len(v)); cn=np.zeros(len(v)); np.add.at(ln,E[:,0],el); np.add.at(cn,E[:,0],1); ln/=np.maximum(cn,1); other={}
        for a,b in E:
            if own[a]!=own[b]: other.setdefault(a,own[b]); other.setdefault(b,own[a])
        for i,k in other.items():
            f=lambda q:(lambda c:c[k]-c[own[i]])(cd(q)); g=f(v[i]); ee=h*.4; G=np.array([f(v[i]+V(*d)*ee)-f(v[i]-V(*d)*ee) for d in((1,0,0),(0,1,0),(0,0,1))])/(2*ee); gg=G@G
            if gg<.04: continue
            st=-g*G/gg; l=np.linalg.norm(st)
            if l<ln[i]*.62:
                q=v[i]+st; F=np.array([field(*(q+V(*d)*ee),P)-field(*(q-V(*d)*ee),P) for d in((1,0,0),(0,1,0),(0,0,1))])/(2*ee); v[i]=q-field(*q,P)*F/max(F@F,.3)
    tc=np.array([cd(v[a].mean(0)).argmin() for a in t])
    e=h*.5; N=np.stack([np.array([field(*(p+V(*d)*e),P)-field(*(p-V(*d)*e),P) for p in v]) for d in((1,0,0),(0,1,0),(0,0,1))],1); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    fl=(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])*N[t].mean(1)).sum(1)<0; t[fl]=t[fl][:,::-1]
    C=np.empty((len(v),3)); L=np.zeros((len(v),4)); ao=np.ones(len(v))
    for i,p in enumerate(v):
        d=np.array([prim(*p,a) if a[11]<7 else 9 for a in P]); d=d-P[:,11]*.0015; j=int(d.argmin()); C[i]=s.c[j]; id_,w0,w1,py,pz=s.l[j][:5]; px=s.l[j][5] if len(s.l[j])>5 else 0
        a=P[j]; u=a[4:7]-a[0:3]; tt=np.clip(((p-a[0:3])@u)/(u@u+1e-12),0,1); L[i]=(id_+np.clip(w0+(w1-w0)*tt,0,.98),py,pz,px)
        o=0
        for hh in(.02,.05,.1): o+=max(0,hh-field(*(p+N[i]*hh),P))/hh
        ao[i]=max(.25,1-o/3*1.15)
    return dict(v=v,n=N,t=t,c=np.c_[C,ao],l=L,tc=pal[tc])
def eyeballs(H,n=10):
    V_=[];N_=[];C_=[];T_=[]
    for m in(1,-1):
        c=V(H[0]+m*.0305,H[1]+.0055,H[2]+.0672); o=len(V_); ax=V(m*.10,-.02,1); ax/=np.linalg.norm(ax); e1=np.cross((0,1,0),ax); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1)
        for i,(th,col) in enumerate(((0,(.004,.003,.003)),(.24,(.004,.003,.003)),(.26,(.07,.035,.014)),(.56,(.10,.055,.022)),(.60,(.02,.014,.01)),(.66,(.60,.56,.50)),(1.1,(.55,.48,.42)),(1.7,(.4,.3,.26)))):
            for k in range(n): a=k/n*2*np.pi; d=ax*np.cos(th)+(e1*np.cos(a)+e2*np.sin(a))*np.sin(th); V_.append(c+d*.0128); N_.append(d); C_.append((*col,1.))
            if i:
                for k in range(n): a=o+(i-1)*n+k; b=o+(i-1)*n+(k+1)%n; T_+=[(a,a+n,b),(b,a+n,b+n)]
    v,nn,t=np.array(V_),np.array(N_),np.array(T_); fl=(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])*nn[t].mean(1)).sum(1)<0; t[fl]=t[fl][:,::-1]; return dict(v=v,n=nn,t=t,c=np.array(C_),l=np.tile([5.98,1.45,0,0],(len(v),1)))
def crisp(m):  # one colour per triangle corner set: cloth, skin and leather meet at clean edges
    v,n,t,c,l=m['v'],m['n'],m['t'],m['c'],m['l']; pal,ix=np.unique(np.round(c[:,:3],5),axis=0,return_inverse=True); ix=ix.ravel(); a=ix[t]; tc=np.where(a[:,1]==a[:,2],a[:,1],a[:,0])
    if 'tc' in m: pal,tc=np.unique(np.round(m['tc'],5),axis=0,return_inverse=True); tc=tc.ravel()
    key=t*len(pal)+tc[:,None]; u,inv=np.unique(key,return_inverse=True); vi=u//len(pal); return dict(v=v[vi],n=n[vi],t=inv.reshape(-1,3),c=np.c_[pal[u%len(pal)],c[vi,3]],l=l[vi])
def merge(ms): 
    ms=[crisp(m) for m in ms]
    o=0;r={k:[] for k in 'vntcl'}
    for m in ms:
        for k in 'vncl': r[k].append(m[k])
        r['t'].append(m['t']+o); o+=len(m['v'])
    return {k:np.concatenate(x) for k,x in r.items()}

def head(s,H,o,limb=(5,.98,.98,1.45,0)):
    """face looks along +Z; H = centre of the skull"""
    q=lambda x,y,z:(H[0]+x,H[1]+y,H[2]+z); c=lambda a,ra,b,rb,col,k=.012,sx=1,sz=1,lay=0:s.cone(q(*a),ra,q(*b),rb,col,k,sx,sz,limb,lay); f=o.get('fem',0)
    c((0,.025,-.022),.082,(0,.03,.012),.079,SK,.02); c((0,-.02,.012),.066,(0,-.066,.038),.044-.004*f,SK,.03); c((0,-.09,.058),.021-.003*f,(0,-.092,.064),.02,SK,.018,1.25)
    for m in(1,-1):
        c((m*.045,-.022,.045),.027,(m*.036,-.045,.05),.022,SK,.018); c((m*.012,.026,.083),.0125,(m*.046,.022,.068),.0105,SK,.01); c((m*.082,0,-.004),.013,(m*.084,-.03,.0),.009,SK,.006,.55,1.4)
        c((m*.030,.007,.0905),.0155,(m*.033,.006,.0905),.0145,SK,.004,lay=7)
        c((m*.017,.0150,.0865),.0062,(m*.044,.0140,.0775),.0062,SK,.004); c((m*.018,-.0045,.0865),.0052,(m*.043,-.0035,.0785),.0050,SK,.004)
        c((m*.017,.0295+.003*f,.0915),.0042-.0014*f,(m*.044,.0275+.003*f,.0795),.0032-.0010*f,HAIR,.003,lay=2)
        c((m*.009,-.030,.099),.0085,(m*.010,-.028,.094),.007,SK,.006)
    c((0,.014,.089),.0085,(0,-.025,.107),.0105,SK,.012); lip=hexc('a8705a'); c((-.018,-.054,.0815),.0052,(.018,-.054,.0815),.0052,lip,.008,1,1.1,1); c((0,-.054,.088),.0055,(0,-.0555,.088),.0055,lip,.012,2.2,1,1); c((-.024,-.0555,.094),.0022,(.024,-.0555,.094),.0022,lip,.002,lay=7)
    hc=o.get('haircol',HAIR); h=o.get('hair')
    if h: 
        c((0,.044,-.034),.089,(0,.052,.002),.080,hc,.02,lay=3)
        for m in(1,-1): c((m*.07,.02,-.02),.030,(m*.066,-.045,-.03),.025,hc,.02,lay=3); c((m*.03,.085,.045),.026,(m*.062,.055,.035),.02,hc,.015,lay=3)
        c((0,-.01,-.075),.045,(0,-.075,-.066),.04,hc,.03,1.5,1,3)
    if o.get('beard'):
        c((0,-.080,.052),.034,(0,-.128,.068),.018,hc,.02,1.15,1,3)
        for m in(1,-1): c((m*.062,-.028,.022),.021,(m*.034,-.082,.05),.024,hc,.02,lay=3); c((m*.004,-.0425,.1),.0065,(m*.027,-.053,.088),.0045,hc,.005,lay=3)
    return q
def torso(s,J,o):
    P,Ch,N=V(*J['pel']),V(*J['chest']),V(*J['neck']); f=o.get('fem',0); top=o.get('top',T1); b=(0,0,0,0,0)
    s.cone(P,.128+.012*f,P+(Ch-P)*.45,.118-.012*f,top,.05,1.2,.88,b); s.cone(P+(Ch-P)*.45,.12-.012*f,Ch,.148-.012*f,top,.06,1.16,.84,b)
    up=(N-Ch)/np.linalg.norm(N-Ch); 
    for sd,m in(('L',1),('R',-1)): Sh=V(*J['sh'+sd]); s.cone(Ch+up*.05+(m*.05,0,0),.095,Sh-(m*.03,.012,0),.066-.008*f,top,.05,1,.9,b); s.cone(Sh-(m*.02,0,0),.058,N+up*.01+(m*.03,0,0),.036,top,.03,1,1,b)
    if f:
        for m in(1,-1): s.cone(Ch+(m*.062,-.01,.082),.055,Ch+(m*.062,-.03,.085),.05,top,.04,1,1,b)
    s.cone(N-up*.02,.056,N+up*.075+(0,0,.012),.05,SK,.012,1,1,(5,.0,.9,N[1],N[2]),0)
def arms(s,J,o,ids=(1,2)):
    top=o.get('sleeve',o.get('top',T1)); g=o.get('glove',SK)
    for sd,m,i in(('L',1,ids[0]),('R',-1,ids[1])):
        a,e,w=V(*J['sh'+sd]),V(*J['el'+sd]),V(*J['wr'+sd]); pv=(a[1],a[2],a[0]); L=lambda x,y:(i,x,y,*pv); wide=o.get('wide',0)
        s.cone(a,.060,e,.046,top,.025,1,1,L(.35,.98)); s.cone(e,.046,w,.034+wide,top,.02,1,1,L(.98,.98),0,.004 if wide else 0)
        if o.get('bracer'): s.cone(e+(w-e)*.35,.047,w,.041,o['bracer'],.008,1,1,L(.98,.98),1)
        d=(w-e)/np.linalg.norm(w-e); hd=V(*J.get('hd'+sd,d)); hd=hd/np.linalg.norm(hd); s.cone(w,.027,w+hd*.055,.034,g,.012,.75,1.1,L(.98,.98)); s.cone(w+hd*.07,.027,w+hd*.13,.016,g,.012,.75,1.25,L(.98,.98)); s.cone(w+hd*.03+(0,0,.03),.014,w+hd*.085+(0,0,.045),.011,g,.008,1,1,L(.98,.98))
def legs(s,J,o,swing=1):
    for sd,m,i in(('L',1,3),('R',-1,4)):
        a,k,f=V(*J['hip'+sd]),V(*J['kn'+sd]),V(*J['an'+sd]); t=V(*J.get('toe'+sd,f+V(m*.012,-.045,.15))); pv=(a[1],a[2],a[0]); L=lambda x,y:(i,x,y,*pv); tr=o.get('trouser',T2); bt=o.get('boot',LEATHER)
        s.cone(a,.088,k,.058,tr,.03,1,1,L(.3,.98)); s.cone(k,.057,k+(f-k)*.4,.056,tr,.02,1,1.05,L(.98,.98)); s.cone(k+(f-k)*.35,.06,f,.045,bt,.012,1,1.08,L(.98,.98),1); s.cone(k+(f-k)*.32,.067,k+(f-k)*.38,.066,bt,.004,1,1,L(.98,.98),1); s.cone(f+(0,-.012,-.025),.042,t,.035,bt,.02,1.05,1,L(.98,.98),1); s.cone(f+(0,-.058,-.03),.03,t+(0,-.02,.0),.026,DARK,.01,1.35,1,L(.98,.98),1)
STAND=dict(pel=(0,.98,0),chest=(0,1.27,.005),neck=(0,1.465,-.008)); 
for sd,m in(('L',1),('R',-1)): STAND.update({'sh'+sd:(m*.185,1.415,-.005),'el'+sd:(m*.235,1.145,-.02),'wr'+sd:(m*.25,.905,.045),'hip'+sd:(m*.088,.93,0),'kn'+sd:(m*.10,.50,.012),'an'+sd:(m*.105,.095,-.02)})
def belt(s,y,r,col=LEATHER,sx=1.2,sz=.9): s.cone((0,y-.012,0),r,(0,y+.012,0),r,col,.004,sx,sz,(0,0,0,0,0),2); s.cone((-.018,y,r*sz+.002),.012,(.018,y,r*sz+.002),.012,GOLD,.003,1,1,(0,0,0,0,0),3)
def skirt(s,y1,r0,r1,col,y0=.98,fold=.012,lay=1,sz=.92): s.cone((0,y0,0),r0,(0,y1-.06,0),r1,col,.03,1.1,sz,(0,0,0,0,0),lay,fold,y1); 
def cut_floor(m,y): m['v'][:,1]=np.maximum(m['v'][:,1],y); return m
def legs_in_skirt(m,y0,y1):  # cloth follows the nearer leg a little
    v,l=m['v'],m['l']; k=(l[:,0]<.5)&(v[:,1]<y0); w=np.clip((y0-v[k,1])/(y0-y1),0,1)*.42*np.clip(np.abs(v[k,0])/.10,0,1); s_=v[k,0]>0; l[k,0]=np.where(s_,3,4)+w; l[k,1]=.93; l[k,2]=0; l[k,3]=np.where(s_,.088,-.088); return m
HD=(0,1.60,.012)
def npc(kind,seed=0):
    b=S(); h=S(); o={}; H=(5,.98,.98,1.45,0)
    if kind=='man': o=dict(beard=1,hair=1,bracer=None); torso(b,STAND,o); arms(b,STAND,o); legs(b,STAND,o); skirt(b,.60,.142,.205,T1); belt(b,1.0,.137); b.cone((.10,.93,.12),.035,(.105,.87,.125),.045,LEATHER,.01,1,.7,(0,0,0,0,0),3); q=head(h,HD,o); h.cone(q(0,.075,-.015),.102,q(0,.125,-.018),.088,DARK,.03,1,1,H,4,.004)       # papaq
    if kind=='man2': o=dict(beard=1,haircol=hexc('6e675c'),wide=.022); torso(b,STAND,o); arms(b,STAND,o); legs(b,STAND,o); skirt(b,.11,.145,.235,T1,fold=.02); b.cone((0,1.0,0),.145,(0,.95,0),.147,T2,.006,1.2,.92,(0,0,0,0,0),2); b.cone((.02,1.36,.115),.02,(.015,.55,.215),.03,T2,.01,1.4,.6,(0,0,0,0,0),2); q=head(h,HD,o); 
    if kind=='man2':
        for i in range(5): a=i*1.25; h.cone(q(np.cos(a)*.07,.062+.012*i,np.sin(a)*.075-.012),.045,q(np.cos(a+1.6)*.068,.070+.012*i,np.sin(a+1.6)*.072-.012),.043,LINEN,.008,1,1,H,4)
        h.cone(q(0,.115,-.015),.066,q(0,.125,-.015),.05,LINEN,.02,1,1,H,4)
    if kind in('woman','woman2'):
        o=dict(fem=1,wide=.012); torso(b,STAND,o); arms(b,STAND,o); legs(b,STAND,o); skirt(b,.10,.128,.255,T1,y0=1.0,fold=.022); belt(b,1.035,.118,T2); q=head(h,HD,o)
        if kind=='woman2': b.cone((0,1.0,.052),.10,(0,.36,.16),.125,LINEN,.02,1.1,.62,(0,0,0,0,0),2,.006,.38); h.cone(q(0,.035,-.03),.095,q(0,.04,.0),.088,LINEN,.02,1,1,H,4); h.cone(q(0,-.02,-.085),.045,q(0,-.09,-.10),.03,LINEN,.03,1.3,1,H,4)
        else:
            h.cone(q(0,.035,-.03),.099,q(0,.046,.0),.09,T2,.02,1,1,H,4)
            for m in(1,-1): h.cone(q(m*.074,.02,-.015),.034,q(m*.062,-.12,-.01),.04,T2,.03,1,1.2,H,4)
            h.cone(q(0,-.05,-.075),.06,q(0,-.26,-.085),.10,T2,.04,1.45,.7,H,4,.006); h.cone(q(-.05,-.135,.035),.034,q(.05,-.135,.035),.034,T2,.03,1,1,H,4)
    if kind=='guard':
        red=hexc('7a241c'); mail=hexc('5c6066'); o=dict(top=mail,sleeve=mail,bracer=LEATHER,glove=LEATHER,trouser=hexc('4a4036'),beard=1); J=dict(STAND); J.update(elR=(-.30,1.17,.03),wrR=(-.29,1.07,.26),hdR=(0,-.2,1),elL=(.27,1.16,.02),wrL=(.25,1.05,.22),hdL=(0,0,1)); torso(b,J,o); arms(b,J,o); legs(b,J,o); skirt(b,.62,.148,.20,mail,fold=.008); b.cone((0,1.30,.0),.158,(0,1.0,0),.140,red,.02,1.14,.90,(0,0,0,0,0),2); skirt(b,.52,.152,.205,red,fold=.012,lay=2,sz=1.0); belt(b,1.0,.152,LEATHER,1.18,.92)
        for m,i in((1,1),(-1,2)): b.cone((m*.19,1.43,-.005),.082,(m*.225,1.37,-.01),.078,STEEL,.01,1,1,(i,.55,.75,1.415,0,m*.185),3)
        R=(2,.98,.98,1.415,0,-.185); b.cone((-.29,.12,.33),.0155,(-.29,2.15,.33),.0135,hexc('6a4c30'),.002,1,1,R,4); b.cone((-.29,2.15,.33),.022,(-.29,2.24,.33),.034,STEEL,.01,.35,1,R,4); b.cone((-.29,2.24,.33),.034,(-.29,2.42,.33),.004,STEEL,.01,.35,1,R,4)
        Lm=(1,.98,.98,1.415,0,.185); b.cone((.33,1.22,.24),.20,(.33,.92,.24),.13,red,.03,.14,1,Lm,5); b.cone((.355,1.10,.24),.05,(.36,1.10,.24),.045,STEEL,.01,.6,1,Lm,6)
        q=head(h,HD,o); h.cone(q(0,.045,-.015),.104,q(0,.085,-.012),.094,STEEL,.02,1,1,H,4,0,HD[1]+.036); [h.cone(q(.101*np.sin(i*np.pi/8),.040,-.013+.107*np.cos(i*np.pi/8)),.0075,q(.101*np.sin((i+1)*np.pi/8),.040,-.013+.107*np.cos((i+1)*np.pi/8)),.0075,GOLD,.003,1,1,H,5) for i in range(16)]; h.cone(q(0,.10,-.012),.078,q(0,.20,-.015),.008,STEEL,.03,1,1,H,4); h.cone(q(0,.04,.106),.009,q(0,-.025,.122),.009,STEEL,.004,1,1,H,5); h.cone(q(0,-.02,-.06),.075,q(0,-.12,-.03),.10,mail,.03,1.2,.9,H,3)
        for m in(1,-1): h.cone(q(m*.078,.0,.0),.03,q(m*.066,-.10,.02),.045,mail,.03,1,1,H,3)
    long=kind in('man2','woman','woman2'); out={}
    for tag,hb,nb,hh,nh in(('',.011,5200,.0055,4200),('_lo',.02,560,.014,240)):
        m=mesh(b,hb,nb); m['v'][:,1]=np.maximum(m['v'][:,1],.012); m=legs_in_skirt(m,.95,.15 if long else .55); out[tag]=merge([m,mesh(h,hh,nh)]+([eyeballs(HD)] if tag=='' else []))
    return out
# ------------------------------------------------------------------ the rider, seated in the dragon's saddle (origin = top of the back under the seat)
def rider():
    o=dict(top=hexc('4f1713'),sleeve=hexc('5a1a15'),bracer=hexc('2a201c'),glove=hexc('33221a'),trouser=hexc('30271f'),boot=hexc('3b281c'),hair=1); pel=V(0,.545,-.02); J=dict(pel=pel,chest=pel+V(0,.27,.095),neck=pel+V(0,.455,.155))
    for sd,m in(('L',1),('R',-1)): J.update({'hip'+sd:pel+V(m*.088,-.03,.02),'kn'+sd:pel+V(m*.275,-.085,.405),'an'+sd:pel+V(m*.395,-.43,.16),'toe'+sd:pel+V(m*.43,-.495,.31),'sh'+sd:pel+V(m*.185,.405,.13),'el'+sd:pel+V(m*.265,.165,.27),'wr'+sd:pel+V(m*.135,.09,.50),'hd'+sd:(-m*.55,-.35,.8)})
    red=hexc('6b1c16'); low=S(); legs(low,J,o); low.cone(pel+V(0,-.005,-.01),.135,pel+V(0,.06,.02),.125,o['trouser'],.04,1.2,.95); 
    for sd,m in(('L',1),('R',-1)): a,k=J['hip'+sd],J['kn'+sd]; low.cone(a+V(m*.015,.03,.0),.088,a+(k-a)*.72+V(m*.01,.02,0),.074,red,.02,1,1,lay=2,fold=.006); low.cone(k+V(0,.03,.03),.044,k+V(m*.006,-.045,.04),.036,STEEL,.01,1,1,lay=3)
    t=S(); torso(t,J,o); arms(t,J,o); ch,nk=J['chest'],J['neck']; t.cone(pel+V(0,.07,.03),.135,pel+V(0,.13,.045),.129,LEATHER,.02,1.2,.92,lay=1); t.cone(pel+V(0,.105,.158),.02,pel+V(0,.115,.16),.02,GOLD,.004,1,.5,lay=3)
    t.cone(ch+V(0,-.10,.0),.138,ch+V(0,.03,.03),.152,hexc('231c1a'),.04,1.15,.88,lay=1); t.cone(ch+V(-.06,.045,.135),.040,ch+V(.06,.045,.135),.040,STEEL,.02,1,.6,lay=2); t.cone(ch+V(0,.04,.14),.034,ch+V(0,-.085,.135),.012,STEEL,.02,1.3,.6,lay=2); t.cone(ch+V(-.10,.13,.09),.018,ch+V(.11,-.13,.105),.02,LEATHER,.006,1,.7,lay=2)
    for m in(1,-1): t.cone(ch+V(m*.095,.10,.075),.017,ch+V(m*.075,-.12,.10),.017,LEATHER,.006,1,.8,lay=2); t.cone(ch+V(m*.088,.02,.122),.012,ch+V(m*.088,.022,.124),.012,GOLD,.003,lay=3)
    for sd,m in(('L',1),('R',-1)):
        s_=J['sh'+sd]
        for i in range(3): t.cone(s_+V(m*(.0+.022*i),.028-.036*i,-.005),.070-.004*i,s_+V(m*(.03+.022*i),.010-.036*i,0),.064-.004*i,(STEEL,hexc('4c5057'),STEEL)[i],.006,1,1,lay=3)
    for i in range(12):
        a=i/12*2*np.pi; a2=a+.55; t.cone(nk+V(np.cos(a)*.098,-.022-.022*np.sin(a)+.008*np.sin(i*2.3),np.sin(a)*.088-.006),.036+.006*np.sin(i*1.7),nk+V(np.cos(a2)*.098,-.024-.022*np.sin(a2),np.sin(a2)*.088-.006),.036,hexc('6a5a4b'),.012,1,1,lay=4,fold=.005)
    h=S(); HH=nk+V(0,.142,.032); head(h,HH,o); h.cone(HH+V(0,-.14,-.03),.052,HH+V(0,-.06,-.01),.05,SK,.012); 
    for i in range(16):
        a=np.pi*(-.05+1.1*i/15); x,z=np.cos(a),-np.sin(a); h.cone(HH+V(x*.045,.105,.012+z*.035),.030,HH+V(x*.083,-.055+.05*abs(x)-.012*np.sin(i*2.1),-.012+z*.075),.020,HAIR if i%2 else hexc('2a1d15'),.010,lay=4,fold=.003)
    h.cone(HH+V(0,.060,-.025),.086,HH+V(0,.066,.010),.076,HAIR,.02,lay=3)
    for i in range(6): a=i*1.05; h.cone(HH+V(.02*np.cos(a),.140,-.012+.02*np.sin(a)),.020,HH+V(.070*np.cos(a),.098,-.012+.068*np.sin(a)),.020,HAIR if i%2 else hexc('2a1d15'),.012,lay=4)
    for i in range(5): h.cone(HH+V(-.03+.017*i,.110,.025),.022,HH+V(-.052+.028*i,.052+.004*(i%2),.085),.010,HAIR,.008,lay=4)
    zero=lambda m:(m.update(l=np.zeros((len(m['v']),4))) or m); return dict(rider_legs=(zero(merge([mesh(low,.0085,9000)])),V(0,0,0)),rider_torso=(zero(merge([mesh(t,.007,15000)])),pel+V(0,.09,.03)),rider_head=(zero(merge([mesh(h,.004,11000),eyeballs(HH)])),nk+V(0,.03,.005)))
buf=bytearray();views=[];acc=[];nodes=[];meshes=[]
def push(a,ct,ty,mm=False,target=34962):
    while len(buf)%4: buf.append(0)
    o=len(buf);buf.extend(a.tobytes());views.append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=target)); d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
    if mm: d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    acc.append(d);return len(acc)-1
def put(name,m,piv=V(0,0,0)):
    a=dict(POSITION=push((m['v']-piv).astype('<f4'),5126,'VEC3',True),NORMAL=push(m['n'].astype('<f4'),5126,'VEC3'),COLOR_0=push(m['c'].astype('<f4'),5126,'VEC4'),_LIMB=push(m['l'].astype('<f4'),5126,'VEC4')); meshes.append(dict(name=name,primitives=[dict(attributes=a,indices=push(m['t'].reshape(-1).astype('<u4'),5125,'SCALAR',target=34963))])); nodes.append(dict(name=name,mesh=len(meshes)-1,translation=piv.tolist())); print(name,len(m['v']),len(m['t']))
for k in ('man','man2','woman','woman2','guard'):
    for tag,m in npc(k).items(): put(k+tag,m)
for k,(m,p) in rider().items(): put(k,m,p)
g=dict(asset=dict(version='2.0',generator='build_people.py'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))]); js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); buf+=b'\0'*(-len(buf)%4)
open(OUT,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf); print(os.path.getsize(OUT)//1024,'KB')
