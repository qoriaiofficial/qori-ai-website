"""Rasterizador ortográfico rápido (numba): devuelve cara visible, profundidad y baricéntricas por píxel."""
import numpy as np, numba as nb
def eje(az,el=0):
    a=np.radians(az);e=np.radians(el);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);r=np.array([np.cos(a),np.sin(a),0.]);return d,r,np.cross(d,r)
class Orto:
    """px = cx + s*(p·r) ; py = cy - s*(p·u) ; d apunta de la figura a la cámara. per = perspectiva suave (1/distancia)"""
    def __init__(s,az,esc,cx,cy,el=0,per=0.): s.az=az;s.el=el;s.d,s.r,s.u=eje(az,el);s.s=esc;s.cx=cx;s.cy=cy;s.per=per
    def px(s,P):
        z=P@s.d;k=1/(1-s.per*z);return np.c_[s.cx+s.s*(P@s.r)*k,s.cy-s.s*(P@s.u)*k,z]
@nb.njit(cache=True)
def _ras(Q,F,w,h):
    id_=np.full((h,w),-1,np.int32);zb=np.full((h,w),-1e9);B=np.zeros((h,w,3))
    for f in range(F.shape[0]):
        a,b,c=Q[F[f,0]],Q[F[f,1]],Q[F[f,2]];ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-12: continue
        x0=max(0,int(np.floor(min(a[0],b[0],c[0]))));x1=min(w-1,int(np.ceil(max(a[0],b[0],c[0]))));y0=max(0,int(np.floor(min(a[1],b[1],c[1]))));y1=min(h-1,int(np.ceil(max(a[1],b[1],c[1]))))
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u=((b[0]-x)*(c[1]-y)-(b[1]-y)*(c[0]-x))/ar;v=((c[0]-x)*(a[1]-y)-(c[1]-y)*(a[0]-x))/ar;t=1-u-v
                if u<-1e-6 or v<-1e-6 or t<-1e-6: continue
                z=u*a[2]+v*b[2]+t*c[2]
                if z>zb[y,x]: zb[y,x]=z;id_[y,x]=f;B[y,x,0]=u;B[y,x,1]=v;B[y,x,2]=t
    return id_,zb,B
def raster(V,F,cam,w=1024,h=1024): return _ras(cam.px(V).astype(np.float64),F.astype(np.int64),w,h)
def nor_v(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);N=np.zeros_like(V)
    for i in range(3): np.add.at(N,F[:,i],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def interp(A,F,id_,B):
    f=F[np.maximum(id_,0)];return (A[f]*B[...,None]).sum(-2)*(id_>=0)[...,None]
