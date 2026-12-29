import numpy as np,time,io,sys
from PIL import Image
from scipy.ndimage import gaussian_filter
from concurrent.futures import ThreadPoolExecutor
t0=time.time();W,H=4096,5760;PX=W/13.6
q=np.load('luz.npz');m=np.load('masc.npz');E1,S1,A1,E2,S2,A2,E3,S3,A3=[q[k+n] for n in '123' for k in 'ESA'];Z=np.load('Z.npy')
G=lambda a,s:gaussian_filter(a.astype(np.float32),s);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
Zt=np.maximum(Z,0)
with ThreadPoolExecutor(4) as e: z1,z4,z14,z40=e.map(lambda v:G(*v),((Zt,.6),(Zt,3.2),(Zt,13),(Zt,40)))
c1,c2=np.clip((z1-z4)/80,-1,1),np.clip((z4-z14)/420,-1,1);c3=np.clip((z14-z40)/900,-1,1)      # filo fino, cresta y cordillera
f1,f2,f3=E1*(.40+.60*S1),E2*(.24+.76*S2),E3*(.34+.66*S3)
sol=f1*.30+f2*.42+f3*.28;sol=sol*(.55+.45*np.clip(f2,0,1.5)**.8)
cielo=(A1**1.1)*(A2**1.5)*(A3**.7)
t=.325*np.clip(sol,0,2)**1.05+.155*cielo*(.75+.25*np.clip(E1,0,1.4))
t=t+np.clip(c2*.65+c1*.35,0,1)*.42*np.clip(sol-.55,0,1.1)+np.clip(c3,0,1)*.08*np.clip(sol-.4,0,1)-np.clip(-c3,0,1)*.07-np.clip(-c2,0,1)*.05
monte=ss(6,60,np.sqrt(G((z1-z4)**2,9))+np.sqrt(G((z4-z14)**2,14))*.35)
piso=.45;t=np.where(monte<1,t*monte+(piso+np.clip((t-.46)*1.0+np.clip((z4-z40)/45,-1,1)*.075*ss(500,250,z40),-.3,.3))*(1-monte),t)
tierra=ss(-1.2,1.2,m['sm']);t=t*tierra+.42*(1-tierra)
t=np.clip(t,0,1)
# lejos del Perú el detalle no se ve (niebla o negro): se suaviza y pesa menos
lej=ss(40,150,-m['sd']);t=t*(1-lej)+G(t,3.2)*lej
np.save('t.npy',t.astype(np.float32));print('tono',np.percentile(t[m['peru']],[1,10,50,90,99]).round(2),round(time.time()-t0,1))
I=Image.fromarray(np.round(t*255).astype('u1'));I.save('out/luz.png',compress_level=1)
def pesa(a):
    f,q,i=a;s=0
    im=I.crop((0,i*1440,W,(i+1)*1440));b=io.BytesIO()
    if f=='webp': im.save(b,'webp',quality=q,method=4)
    else: im.save(b,'avif',quality=q,speed=6)
    return a,b.tell()
import collections;r=collections.Counter()
with ThreadPoolExecutor(4) as e:
    for a,n in e.map(pesa,[(f,q,i) for f,q in(('avif',50),) for i in range(4)]): r[a[:2]]+=n
print({k:v//1024 for k,v in r.items()},round(time.time()-t0,1))
