"""Vista rápida con numba: varias tomas de una malla con color por vértice o por cara."""
import numpy as np,cv2
from ras import *
def pinta(V,F,col=None,cara=None,az=0,el=0,c=(0,0,0),esc=370,w=560,h=760,fondo=(58,60,66),N=None):
    cam=Orto(az,esc,w/2,h/2,el);V=np.asarray(V,float)-np.array(c);t,z,b=raster(V,F,cam,w*2,h*2) if False else raster(V,F,Orto(az,esc*2,w,h,el),w*2,h*2)
    N=nor_v(V,F) if N is None else N;n=interp(N,F,t,b);n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
    L1=cam.d*.6+cam.u*.7-cam.r*.5;L1/=np.linalg.norm(L1);L2=cam.d*.7+cam.r*.8;L2/=np.linalg.norm(L2);sh=.30+.62*np.clip(n@L1,0,1)+.22*np.clip(n@L2,0,1)
    base=np.full(t.shape+(3,),.82) if col is None and cara is None else (interp(col,F,t,b) if cara is None else cara[np.maximum(t,0)])
    o=np.where((t>=0)[...,None],base*sh[...,None]*255,np.array(fondo,float));o=np.clip(o,0,255).astype('u1');return cv2.resize(o,(w,h),interpolation=cv2.INTER_AREA)
def hoja(ruta,ims,cols):
    f=[np.hstack(ims[i:i+cols]) for i in range(0,len(ims),cols)];W=max(x.shape[1] for x in f);f=[np.pad(x,((0,0),(0,W-x.shape[1]),(0,0))) for x in f];cv2.imwrite(ruta,np.vstack(f)[...,::-1])
