import numpy as np,io,os,sys,time
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt
from concurrent.futures import ThreadPoolExecutor
t0=time.time();W,H=4096,5760;PX=W/13.6;O=sys.argv[1];os.makedirs(O,exist_ok=True)
G=lambda a,s:gaussian_filter(a.astype(np.float32),s);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
m=np.load('masc.npz');t=np.load('t.npy');Z=np.load('Z.npy');sd,sm,sl,rio,nieve=m['sd'],m['sm'],m['sl'],m['rio'],m['nieve']
im=lambda a:Image.fromarray(np.round(np.clip(a,0,1)*255).astype('u1'))
med=lambda a,k:a.reshape(H//k,k,W//k,k).mean((1,3))
P=[]
def pon(n,i,q,f='avif',**k): P.append((n,i,q,f,k))
QL,QM=int(sys.argv[2]),int(sys.argv[3])
L=im(t)
for i in range(4): pon(f'luz-{i+1}',L.crop((0,i*1440,W,(i+1)*1440)),QL)
pon('luz-movil',im(med(t,2)),QM)
# color sin luz, recortado a la caja fina
c=np.load('color.npy');px=144;x0=int((-81.8+84)*px);y0=int((3-.4)*px);c=c[y0:y0+int(19.125*px),x0:x0+int(13.6*px)];c=np.stack([G(c[...,k],1.1) for k in range(3)],-1)
C=Image.fromarray(np.round(np.clip(c,0,1)*255).astype('u1')).resize((1024,1440),Image.LANCZOS);pon('color',C,58,subsampling='4:4:4')
# ríos: distancia al cauce (1 = en el cauce); dentro del recuadro del Titicaca, el lago (>.5)
rio=rio.reshape(H//2,4,W//2,4).mean((1,3));r=1-np.clip(rio,0,24)/24
yy,xx=np.mgrid[0:H//2,0:W//2];lo=-81.8+(xx+.5)*2/PX;la=.4-(yy+.5)*2/PX;caja=(lo>-70.6)&(lo<-68.25)&(la<-15.0)&(la>-17.0)
r=np.where(caja,np.clip(.5+med(sl,2)/40,0,1),r);pon('rios',im(r),62)
# mar y nieve: mar 0 a .40 según lo lejos de la costa (hasta 0.55 grados), tierra .60, nieve 1
v=np.where(sm>0,.60+.40*nieve,.40*(1-np.clip(-sm/165,0,1)));pon('nieve',im(med(v,2)),60)
pon('frontera',im(med(np.clip(.5+sd/80,0,1),2)),62)
z=np.sqrt(np.clip(G(np.maximum(Z,0),3.6)/6500,0,1));a=np.asarray(Image.fromarray(z.astype(np.float32)).resize((768,1080),Image.BOX));A=im(a);pon('alturas',A,82)
def g(p):
    n,i,q,f,k=p;b=io.BytesIO();i.save(b,f,quality=q,**({'speed':2} if f=='avif' else {}),**k);open(f'{O}/{n}.{f}','wb').write(b.getvalue());return n,b.tell()
with ThreadPoolExecutor(4) as e: R=dict(e.map(g,P))
e=np.asarray(Image.open(f'{O}/alturas.avif').convert('L')).astype(float)-np.asarray(A);print('error de alturas (niveles)',np.abs(e).mean().round(2),np.abs(e).max())
print({k:round(v/1024) for k,v in R.items()});resto=sum(v for k,v in R.items() if not k.startswith('luz'));pc=resto+sum(R[f'luz-{i}'] for i in(1,2,3,4));print('computadora',pc//1024,'KB | teléfono',(resto+R['luz-movil'])//1024,'KB',round(time.time()-t0,1))
