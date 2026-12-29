# Luz de cine pintada sobre el relieve real: sol bajo del oeste-noroeste con sombras proyectadas, sombra de valle (oclusión) y brillo de cresta.
import numpy as np,math,time,sys
from numba import njit,prange
from scipy.ndimage import gaussian_filter
from concurrent.futures import ThreadPoolExecutor
t0=time.time();Z=np.load('Z.npy');W,H=4096,5760;PX=W/13.6
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
G=lambda a,s:gaussian_filter(a,s,mode='nearest')
Zt=np.maximum(Z,0).astype(np.float32)
with ThreadPoolExecutor(4) as e: z1,z3,z9,z30=e.map(lambda s:G(Zt,s),(.55,3,9,30))
@njit(parallel=True,fastmath=True,cache=True)
def horizonte(z,dx,dy,n,cr):
    H,W=z.shape;o=np.zeros_like(z)
    for i in prange(H):
        for j in range(W):
            m=0.;d=1.;b=z[i,j]
            for k in range(n):
                y=i+dy*d;x=j+dx*d
                if y<0 or x<0 or y>=H-1 or x>=W-1: break
                a=int(y);c=int(x);fy=y-a;fx=x-c
                v=(z[a,c]*(1-fx)+z[a,c+1]*fx)*(1-fy)+(z[a+1,c]*(1-fx)+z[a+1,c+1]*fx)*fy
                t=(v-b)/d
                if t>m:m=t
                d*=cr
            o[i,j]=m
    return o
az,el=math.radians(300),math.radians(31);L=(math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))
def pinta(z,p1,p2,b):
    gy,gx=np.gradient(z);n=1/np.sqrt(gx**2+gy**2+1);dif=np.clip(-gx*n*L[0]-gy*n*L[1]+n*L[2],0,1);som=0;ao=0
    for o in(-.10,0,.10): som=som+1-ss(el-b,el+b,np.arctan(horizonte(z,math.sin(az+o),-math.cos(az+o),*p1)))
    for q in range(0,360,30): ao=ao+1-np.sin(np.arctan(horizonte(z,math.sin(math.radians(q)),-math.cos(math.radians(q)),*p2)))
    print(round(time.time()-t0,1),flush=True);return (dif/math.sin(el)).astype(np.float32),(som/3).astype(np.float32),(ao/12).astype(np.float32)
U=1/111000*PX
bajo=1-ss(300,900,G(Zt,20))
fino=((z1*.85+z3*.15)*5.0*U+G(np.clip(Zt,0,700),1.0)*bajo*6.0*U).astype(np.float32)      # en el llano amazónico, lomas y riberas más marcadas
E1,S1,A1=pinta(fino,(24,1.2),(12,1.35),.12)
from PIL import Image
amp=lambda a:np.asarray(Image.fromarray(a).resize((W,H),Image.BICUBIC))
r=lambda a,k:a.reshape(H//k,k,W//k,k).mean((1,3))
E2,S2,A2=pinta((G(r(Zt,2),1.35)*8.0*U/2).astype(np.float32),(28,1.17),(14,1.32),.13)      # laderas y quebradas
E3,S3,A3=pinta((G(r(Zt,4),1.9)*11*U/4).astype(np.float32),(30,1.16),(18,1.28),.16)       # cordilleras y valles
np.savez('luz.npz',E1=E1,S1=S1,A1=A1,E2=amp(E2),S2=amp(S2),A2=amp(A2),E3=amp(E3),S3=amp(S3),A3=amp(A3));print(time.time()-t0)
