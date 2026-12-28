import numpy as np, cv2, os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/fx'); os.makedirs(D,exist_ok=True)
for m,name in ((0,'flame'),(1,'fireball'),(2,'smoke')):
    a=np.fromfile(f'/tmp/f{m}.raw',np.uint8).reshape(-1,256,256,3).astype(np.float32)
    if m==0:   # blend the tail into the head so the loop is seamless
        n=len(a)-64
        for i in range(n): k=(i+.5)/n; a[i]=a[i]*k+a[64+i]*(1-k)
        a=a[:64]
        y=np.arange(256)[::-1]/255.; k=np.clip((y-.015)/.13,0,1); a[...,0]*=(k*k*(3-2*k))[None,:,None]
    a=a[:64].astype(np.uint8); at=np.vstack([np.hstack(a[r*8:r*8+8]) for r in range(8)])
    cv2.imwrite(f'{D}/{name}.webp',at[:,:,::-1],[cv2.IMWRITE_WEBP_QUALITY,88]); print(name,os.path.getsize(f'{D}/{name}.webp')//1024,'KB',at.reshape(-1,3).max(0),at.reshape(-1,3).mean(0))
    x=at.astype(np.float32)/255; H=x[...,0:1];s=x[...,1:2];l=x[...,2:3]
    c=np.array([.25,.5,1.])*0+ (1-s)*np.array([.75,.6,.5])*.6 + s*(.12+.6*l); fire=np.concatenate([np.clip(H*.9,0,1)**2.6*1.3,np.clip(H*1.35,0,2)**1.8*.95,np.clip(H*1.8,0,2)**1.05*1.25],-1)*1.6
    cv2.imwrite(f'/tmp/p{m}.jpg',(np.clip(c+fire,0,1)*255)[::1].astype(np.uint8)[:, :])
