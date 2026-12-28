"""Bakes every tileable material: albedo (AO multiplied in, alpha = cut-out or height) and normal.xy + roughness."""
import numpy as np, cv2, os
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/tex'); os.makedirs(D,exist_ok=True)
N=1024; R=np.random.default_rng(11); yy,xx=np.mgrid[0:N,0:N].astype(np.float32); X=xx/N; Y=yy/N
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def fbm(beta=2.,lo=1,hi=512,ax=1.,ay=1.,seed=None):
    r=np.random.default_rng(seed if seed is not None else R.integers(1<<30)); fx=np.fft.fftfreq(N)*N; k=np.sqrt((fx[None]*ax)**2+(fx[:,None]*ay)**2); a=np.where((k>=lo)&(k<=hi),1/np.maximum(k,1e-6)**(beta/2+.5),0)
    f=np.fft.ifft2(np.fft.fft2(r.standard_normal((N,N)))*a).real; f-=f.mean(); return (f/f.std()).astype(np.float32)
def warp(a,dx,dy): return cv2.remap(np.pad(a,((8,8),(8,8))+((0,0),)*(a.ndim-2),'wrap').astype(np.float32),((xx+dx)%N+8).astype(np.float32),((yy+dy)%N+8).astype(np.float32),cv2.INTER_LINEAR)
def worley(n,jit=1,ax=1,seed=0):
    r=np.random.default_rng(seed); m=int(round(np.sqrt(n))); g=np.stack(np.meshgrid(np.arange(m),np.arange(m)),-1).reshape(-1,2)
    p=((g+.5+(r.random((m*m,2))-.5)*jit)/m)%1; t=cKDTree(p,boxsize=1); d,i=t.query(np.stack([X.ravel(),Y.ravel()],1)%1,k=2); return d[:,0].reshape(N,N)*m,d[:,1].reshape(N,N)*m,i[:,0].reshape(N,N),r.random((m*m,4))
def blur(a,s): return gaussian_filter(a,s,mode='wrap')
def col(*stops):  # value 0..1 -> sRGB 0..255 gradient
    ks=[s[0] for s in stops]; cs=np.array([[int(s[1][i:i+2],16) for i in(0,2,4)] for s in stops],float); return lambda v: np.stack([np.interp(v,ks,cs[:,c]) for c in range(3)],-1)
def out(name,rgb,h,rough,depth=3.,alpha=None,ao=.5,size=None,q=78):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*N/1024*depth*8; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*N/1024*depth*8
    l=np.sqrt(gx*gx+gy*gy+1); occ=np.clip(1+ao*3*(h-blur(h,10)),.35,1.12)*np.clip(1+ao*3*(h-blur(h,3)),.55,1.1)
    rgb=np.clip(rgb*occ[...,None],0,255); a=np.clip(alpha if alpha is not None else h,0,1)*255
    im=np.dstack([rgb[...,::-1],a]).astype(np.uint8); nm=np.dstack([np.clip(rough,0,1)*255,(gy/l*.5+.5)*255,(-gx/l*.5+.5)*255]).astype(np.uint8)
    if size: im=cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA); nm=cv2.resize(nm,(size,size),interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{D}/{name}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q]); cv2.imwrite(f'{D}/{name}_n.webp',nm,[cv2.IMWRITE_WEBP_QUALITY,72]); 
    prev.append((name,cv2.resize(im[...,:3],(256,256),interpolation=cv2.INTER_AREA)))
prev=[]
def blocks(rows,cols,gap,seed,jit=.25,edge=None):
    r=np.random.default_rng(seed); id_=np.zeros((N,N),int); d=np.zeros((N,N),np.float32); hs=1+jit*(r.random(rows)-.5); hs=np.r_[0,np.cumsum(hs)]/hs.sum(); wx=fbm(2.2,2,40)*2.2; wy=fbm(2.2,2,40)*1.8
    U=((xx+wx)/N)%1; V=((yy+wy)/N)%1; row=np.clip(np.searchsorted(hs,V,side='right')-1,0,rows-1); nid=0
    for i in range(rows):
        ws=1+jit*2.4*(r.random(cols)-.5); cs=np.r_[0,np.cumsum(ws)]/ws.sum(); off=(i%2)*.5/cols+r.random()*.2/cols; m=row==i; u=(U[m]+off)%1; c=np.clip(np.searchsorted(cs,u,side='right')-1,0,cols-1)
        d[m]=np.minimum(np.minimum(u-cs[c],cs[c+1]-u),np.minimum(V[m]-hs[i],hs[i+1]-V[m]))*N; id_[m]=nid+c; nid+=cols
    return id_,d,r.random((nid,5))
# 0 limestone ashlar -------------------------------------------------------------------
i,d,v=blocks(8,5,0,3); g=fbm(1.6,4); f=fbm(1.,30); chip=fbm(1.8,8,120); e=sm(1.5,9+3*0,d+chip*1.6); pits=sm(1.5,2.6,fbm(.8,40,220))
h=e*(.62+.16*v[i,0]+.05*g+.03*f)-.16*pits*e; stain=sm(.2,1.8,fbm(2.4,1,30,1.,.35))
c=col((0,'8d7a5a'),(.5,'bfa97f'),(1,'dccba4'))(np.clip(.45+.3*(v[i,1]-.5)+.1*g+.05*f,0,1)); c=c*(1-.28*stain[...,None])*np.where(e[...,None]>.5,1,.72); c=c*(1-.35*pits[...,None]*e[...,None]); out('limestone',c,h,.82+.08*f*.3,2.4)
# 1 rubble wall
a,b,i,v=worley(150,.85,1,5); e=sm(.03,.2,(b-a)+.02*fbm(1.5,20)); g=fbm(1.7,6); h=e*(.55+.25*v[i,0]+.07*g)*(1-.25*a); c=col((0,'6f6450'),(.5,'a3926f'),(1,'cbb993'))(np.clip(v[i,1]*.8+.1+.09*g,0,1)); m=col((0,'8a7b5e'),(1,'a89672'))(np.clip(.5+.25*g,0,1)); out('rubble',c*e[...,None]+m*(1-e[...,None])*.85,h+.08*(1-e),.88+0*g,2.6)
# 2 lime plaster with wear showing straw and stone
g=fbm(2.2,2); f=fbm(1.2,30); cr=np.abs(fbm(2.,3,60)); crack=1-sm(0,.035,cr); peel=sm(1.15,1.35,fbm(2.1,2,60)); h=.6+.05*g+.02*f-.25*crack*sm(.3,1.,fbm(2,1,8))-.22*peel
c=col((0,'b7a380'),(.5,'d8c7a4'),(1,'eee2c8'))(np.clip(.55+.2*g+.04*f,0,1)); c=c*(1-peel[...,None])+col((0,'8f7d5d'),(1,'b7a27a'))(np.clip(.5+.3*fbm(1.5,10),0,1))*peel[...,None]; c*=(1-.3*crack[...,None]*sm(.3,1.,fbm(2,1,8,seed=4))[...,None]); out('plaster',c,h,.9+0*g,1.8)
# 3 planks (grain runs along V)
def wood(planks,seed,dark,mid,light,gapw=3):
    r=np.random.default_rng(seed); u=X*planks; k=u.astype(int)%planks; fr=u-np.floor(u); v=r.random((planks,4)); gr=fbm(1.7,3,512,1.,14.,seed=seed); gr=gr[(yy+v[k,2]*N).astype(int)%N,xx.astype(int)]; ring=np.sin((fr*9+gr*1.1+v[k,3]*9)*3.)*.5+.5
    ed=np.minimum(fr,1-fr)*N/planks; e=sm(.5,gapw+2,ed); h=e*(.6+.12*v[k,0]+.05*gr+.06*ring); c=col((0,dark),(.5,mid),(1,light))(np.clip(.35+.35*(v[k,1]-.5)+.13*gr+.18*ring,0,1)); 
    nail=np.minimum(((Y*2)%1-.06)**2,((Y*2)%1-.94)**2)*(N/2)**2+(np.abs(fr-.5)*N/planks-N/planks*.25)**2; nn=np.exp(-nail/12); return c*(.45+.55*e[...,None])*(1-.6*nn[...,None]),h+.1*nn,gr
c,h,g=wood(8,21,'3a2a1b','6b4f34','977653'); out('planks',c,h,.78+.05*g*.5,2.2)
# 4 timber beam
c,h,g=wood(2,33,'2f2116','573f29','7d5f41',2); out('beam',c,h,.8+.03*g,2.)
# 5 clay barrel tiles, 6 dark slate-like tiles
def tiles(nx,ny,cols,seed,round_=True):
    r=np.random.default_rng(seed); wy=fbm(2,2,20)*2; V=((yy+wy)/N)%1*ny; j=V.astype(int)%ny; fv=V-np.floor(V); U=X*nx+(0 if round_ else .5*(j%2)); i=np.floor(U).astype(int)%nx; fu=U-np.floor(U); v=r.random((nx*ny,4))[j*nx+i]
    prof=np.sqrt(np.clip(1-((fu-.5)*2.05)**2,0,1)) if round_ else sm(0,.05,np.minimum(fu,1-fu)); lip=sm(0,.07,1-fv+.05*v[...,2]-.03); g=fbm(1.6,6)
    h=(.25+.5*prof if round_ else .55*prof+.1)*(.55+.45*fv)*lip+.04*g+.08*v[...,0]; c=col(*cols)(np.clip(v[...,1]*.85+.08+.08*g,0,1)); moss=sm(1.1,1.7,fbm(2,3,80))[...,None]; sh=(.5+.5*sm(0,.16,fv))*(.6+.4*prof if round_ else .85); c=c*sh[...,None]; return c*(1-.5*moss)+np.array([118,116,72])*.5*moss,h,g
c,h,g=tiles(12,10,((0,'6d3423'),(.5,'a2543a'),(1,'c97b55')),8); out('rooftile',c,h,.8+0*g,2.6)
c,h,g=tiles(9,14,((0,'2c2f36'),(.5,'474c55'),(1,'6a6e74')),9,False); out('slate',c,h,.6+.04*g,2.)
# 7 thatch / reed
g=fbm(1.1,3,512,1.,20.); g2=fbm(1.3,3,400,1.,9.); st=((Y*5+.03*g2)%1); h=.35+.11*g+.06*g2+.25*st; c=col((0,'5d4a2a'),(.5,'a58a52'),(1,'d8c083'))(np.clip(.45+.17*g+.08*g2,0,1))*(.55+.45*sm(0,.2,st))[...,None]; out('thatch',c,h,.93+0*g,2.4)
# 8 woven cloth (neutral, tinted by vertex colour)
w=np.sin(X*2*np.pi*128)*np.sin(Y*2*np.pi*128); g=fbm(2.2,2,60,1.,3.); h=.5+.12*w+.12*g; c=np.repeat((205+14*w+16*g)[...,None],3,2); out('cloth',c,h,.92+0*g,1.2,ao=.3)
# 9 iron
g=fbm(1.8,3); ham=worley(400,.9,1,3)[0]; rust=sm(.5,1.5,fbm(2,3)); h=.5+.12*ham+.02*g; c=col((0,'25272a'),(1,'55585c'))(np.clip(.5+.16*g,0,1))*(1-rust[...,None])+col((0,'4a2c1a'),(1,'5f4330'))(np.clip(.5+.2*g,0,1))*rust[...,None]; out('iron',c,h,.45+.35*rust,1.6)
# 10 bark
g=fbm(1.5,3,512,1.,4.); a,b,i,v=worley(256,.9,1,8); r_=warp(np.abs(fbm(1.7,4,200,1.,5.)),g*4,g*3); h=np.clip(.25+.35*sm(0,1.1,r_)+.06*g,0,1); c=col((0,'2b241c'),(.5,'6a5b49'),(1,'9a8a74'))(np.clip(h*1.25-.05,0,1)); out('bark',c,h,.92+0*g,3.2)
# 11-13 leaf cards: clusters drawn as many small leaves with alpha
def leaves(seed,n,L,W,cols,layout='blob',twig='4a3b28'):
    r=np.random.default_rng(seed); S=2; im=np.zeros((N*S//1,N*S//1,4),np.float32); hh=np.zeros(im.shape[:2],np.float32); M=N*S; cr=col(*cols); tw=np.array([int(twig[i:i+2],16) for i in(0,2,4)])
    br=[]
    if layout=='blob':
        for k in range(26):
            a=r.random()*2*np.pi; p=np.array([.5,.5])*M; q=p+np.array([np.cos(a),np.sin(a)])*M*(.25+.2*r.random()); br.append((p,q))
    elif layout=='needle':
        for k in range(30):
            a=-np.pi/2+(r.random()-.5)*2.6; p=np.array([.5,.93])*M; q=p+np.array([np.cos(a)*.9,np.sin(a)])*M*(.35+.45*r.random()); br.append((p,q))
    else:
        for k in range(16):
            x=(.12+.76*(k+.5)/16)*M; p=np.array([x*.5+.25*M,.99*M]); q=np.array([x+(r.random()-.5)*.1*M,(.1+.45*r.random())*M]); br.append((p,q))
    for p,q in br:
        t=np.linspace(0,1,10)[:,None]; c=p*(1-t)+q*t+np.sin(t*3)*r.normal(0,.012*M,2); pts=(c).astype(np.int32); cv2.polylines(im,[pts],False,(*[float(x) for x in tw],255.),int(M*.0035)+1,cv2.LINE_AA)
    for k in range(n):
        p,q=br[r.integers(len(br))]; t=r.random()**.6; c=p*(1-t)+q*t+r.normal(0,.022*M,2); dirn=np.arctan2(*(q-p)[::-1])+r.normal(0,.8 if layout!='needle' else .55); l=L*M*(.65+.7*r.random()); w=W*M*(.7+.6*r.random()); z=k/n
        d=np.array([np.cos(dirn),np.sin(dirn)]); nrm=np.array([-d[1],d[0]]); tt=np.linspace(0,1,7); pr=np.sin(np.pi*tt**.8); poly=np.r_[[c+d*l*a+nrm*w*b for a,b in zip(tt,pr)],[c+d*l*a-nrm*w*b for a,b in zip(tt[::-1],pr[::-1])]].astype(np.int32)
        cc=cr(np.clip(.15+.7*z*r.random()+.2*r.random(),0,1)); cv2.fillPoly(im,[poly],(*[float(x) for x in cc],255.),cv2.LINE_AA); cv2.fillPoly(hh,[poly],.3+.7*z); 
        half=np.r_[[c+d*l*a for a in tt],[c+d*l*a-nrm*w*b for a,b in zip(tt[::-1],pr[::-1])]].astype(np.int32); cv2.fillPoly(im,[half],(*[float(x)*.84 for x in cc],255.),cv2.LINE_AA)
    a=im[...,3:]/255; rgb=im[...,:3]; bg=cv2.GaussianBlur(rgb,(0,0),24)/np.maximum(cv2.GaussianBlur(a[...,0],(0,0),24),.02)[...,None]; rgb=rgb*(a>.5)+bg*(a<=.5)
    rs=lambda z:cv2.resize(z,(N,N),interpolation=cv2.INTER_AREA); return rs(rgb),rs(hh),rs(im[...,3])/255
c,h,a=leaves(1,2600,.035,.0065,((0,'3b4a26'),(.5,'6f7f4a'),(1,'a9b27f'))); out('olive',c,h,.75+0*h,1.4,a,.35)
c,h,a=leaves(2,5200,.05,.0022,((0,'1d2f16'),(.5,'36502a'),(1,'5b7540')),'needle'); out('pine',c,h,.8+0*h,1.4,a,.35)
c,h,a=leaves(3,1900,.05,.0125,((0,'2f4a1c'),(.5,'587a30'),(1,'93a950'))); out('leaf',c,h,.65+0*h,1.4,a,.35)
c,h,a=leaves(4,900,.09,.004,((0,'5d5a2c'),(.5,'9a8d4c'),(1,'d3c078')),'grass','8a7a45'); out('grass',c,h,.9+0*h,1.,a,.3)
# terrain -----------------------------------------------------------------------------
def straw(n,L,seed,cols,base):
    r=np.random.default_rng(seed); im=base.astype(np.float32).copy(); h=np.zeros((N,N),np.float32)
    cr=col(*cols)
    for k in range(n):
        p=r.random(2)*N; a=r.random()*np.pi*2; l=L*(.5+r.random()); q=p+l*np.array([np.cos(a),np.sin(a)]); m=(p+q)/2+r.normal(0,l*.12,2); cc=cr(r.random()); 
        for ox in(-N,0,N):
            for oy in(-N,0,N):
                pts=np.array([p,m,q])+(ox,oy)
                if (pts.max(0)<0).any() or (pts.min(0)>N).any(): continue
                cv2.polylines(im,[pts.astype(np.int32)],False,[float(x) for x in cc],1+int(r.random()<.3),cv2.LINE_AA); cv2.polylines(h,[pts.astype(np.int32)],False,.4+.6*k/n,1,cv2.LINE_AA)
    return im,h
g=fbm(1.9,2); f=fbm(1.,20); soil=col((0,'6b5637'),(.5,'947b52'),(1,'bba277'))(np.clip(.5+.17*g+.06*f,0,1)); im,hh=straw(9000,34,1,((0,'8b7540'),(.5,'b9a162'),(1,'dfca8d')),soil); out('dry',im,.35+.07*g+.03*f+.22*hh,.95+0*g,2.)
soil=col((0,'3f3a1f'),(.5,'5d5730'),(1,'7b7443'))(np.clip(.5+.17*g+.06*f,0,1)); im,hh=straw(15000,26,2,((0,'46561f'),(.5,'6d7b34'),(1,'a2a655')),soil); out('green',im,.35+.07*g+.03*f+.25*hh,.93+0*g,2.)
a,b,i,v=worley(49,.9,1,2); g=fbm(2.,2); f=fbm(1.3,14); st=warp(fbm(1.7,2,300,5.,1.),g*10,g*10); cr=sm(0,.07,np.abs(fbm(2.1,2,60))); h=np.clip(.45+.12*st+.1*g+.05*f,0,1)*(.55+.45*cr); c=col((0,'5e5140'),(.4,'94825f'),(.75,'bfae87'),(1,'ddd0ad'))(np.clip(.45+.17*st+.1*g+.05*f,0,1))*(.6+.4*cr[...,None]); out('cliff',c,h,.88+0*g,4.)
g=fbm(2.,2); f=fbm(.6,60); rp=np.sin((Y*22+.35*g+X*3)*2*np.pi)*.5+.5; h=.4+.14*rp+.04*g+.02*f; c=col((0,'b39a6c'),(.5,'d3bd8e'),(1,'ead9b2'))(np.clip(.45+.12*rp+.1*g+.06*f,0,1)); sh=sm(2.4,3.,fbm(.9,30,200)); c=c*(1-sh[...,None])+np.array([238,228,205])*sh[...,None]; out('sand',c,h+.1*sh,.93+0*g,1.3)
g=fbm(2.,2); f=fbm(1.1,20); a,b,i,v=worley(900,1,1,4); pb=sm(.62,.8,v[i,0])*sm(.45,.2,a); h=.4+.08*g+.04*f+.3*pb; c=col((0,'7c6443'),(.5,'a68a60'),(1,'c9b086'))(np.clip(.5+.16*g+.07*f,0,1)); c=c*(1-pb[...,None])+col((0,'8a7d66'),(1,'c8bb9d'))(v[i,1])*pb[...,None]; out('dirt',c,h,.94+0*g,2.2)
a,b,i,v=worley(196,.7,1,6); e=sm(.05,.26,(b-a)); g=fbm(1.6,8); h=e*(.6+.2*v[i,0]+.05*g)*(1-.3*a*a); c=col((0,'6e6454'),(.5,'9a8d74'),(1,'c0b293'))(np.clip(v[i,1]*.8+.1+.07*g,0,1)); out('cobble',c*(.45+.55*e[...,None])*np.array([1,.97,.92]),h,.8-.1*e,2.8)
a,b,i,v=worley(64,.9,1,9); e=sm(.0,.07,(b-a)+.015*fbm(1.5,20)); g=fbm(1.8,4); h=e*(.6+.05*g)+.0; c=col((0,'b9a98c'),(.5,'d9cdb4'),(1,'f3ecdb'))(np.clip(.5+.2*g+.2*(v[i,0]-.5),0,1)); out('salt',c*(.5+.5*e[...,None]),h,.75+0*g,1.6)
# dragon scales: overlapping, keeled, each a little different (16 x 16 per tile, V runs to the head) and wing skin
def scales(nx,ny,seed):
    r=np.random.default_rng(seed); H=np.full((N,N),-1.,np.float32); ID=np.zeros((N,N),int); val=r.random((nx*ny,5)); LX=np.zeros((N,N),np.float32); LY=LX.copy(); wx=fbm(2,2,20)*3; wy=fbm(2,2,20)*3; U=((xx+wx)/N%1)*nx; V=((yy+wy)/N%1)*ny
    for dj in(-1,0,1):
        j=np.floor(V).astype(int)+dj; off=.5*(j%2); 
        for di in(-1,0,1):
            i=np.floor(U-off).astype(int)+di; k=(j%ny)*nx+(i%nx); w=val[k]; x=(U-off-i-.5)+.12*(w[...,0]-.5); y=(V-j-.5); s=.92+.22*w[...,1]; x/=s*.62; y/=s*.98
            rr=np.sqrt(x*x+np.where(y>0,y*y*1.1,y*y*.8))+.12*np.abs(x)*np.maximum(y,0); inside=rr<1; hgt=np.sqrt(np.clip(1-rr**2.6,0,1))*.55+.42*y+.16*np.exp(-(x/.16)**2)*(1-rr)+.1*w[...,2]
            m=inside&(hgt>H); H[m]=hgt[m]; ID[m]=k[m]; LX[m]=x[m]; LY[m]=y[m]
    return H,val[ID],LX,LY
H,v,lx,ly=scales(16,16,5); g=fbm(1.6,8); f=fbm(1.,60,seed=2); rad=np.sin((np.arctan2(lx,ly+1.4))*60)*.02; h=np.clip(.35+.5*H+.02*f+rad,0,1); c=np.clip(128+70*(v[...,3]-.5)+16*g+7*f+60*sm(.4,.95,ly),0,255); out('scale',np.repeat(c[...,None],3,2),h,.46+.12*(v[...,4]-.5)+.05*g-.1*sm(.3,1,ly),3.4,ao=.9)
g=fbm(2.,2); vn=np.minimum(np.abs(fbm(2.1,2,40,1.,2.2,seed=8)),np.abs(fbm(1.9,5,90,1.,1.6,seed=9))*1.6); ve=1-sm(.0,.16,vn); f=fbm(1.2,30,400,1.,.4); wr=fbm(1.5,8,200,.5,3.); h=.4+.32*ve+.04*f+.05*wr; c=np.clip(150+20*g+9*f-58*ve,0,255); out('membrane',np.repeat(c[...,None],3,2),h,.6+.04*f,2.2,ao=.4)
# general purpose tileable noise: four octave bands
n=np.dstack([np.clip(.5+.17*fbm(2.2,b,b*64),0,1)*255 for b in(2,4,8,16)]).astype(np.uint8); cv2.imwrite(f'{D}/noise.png',cv2.resize(n,(512,512),interpolation=cv2.INTER_AREA))
rows=[np.hstack([p[1] for p in prev[k:k+8]]+[np.zeros((256,256*(8-len(prev[k:k+8])),3),np.uint8)]) for k in range(0,len(prev),8)]; cv2.imwrite('/tmp/tex.jpg',np.vstack(rows)); print([p[0] for p in prev])
