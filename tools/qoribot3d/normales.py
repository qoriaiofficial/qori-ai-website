"""Normales con cantos: los biseles pesan poco, así cada cara plana queda plana y el canto recoge el brillo."""
import numpy as np,numba as nb
@nb.njit(cache=True)
def _esq(fn,pe,orden,ini,cosu,nc):
    o=np.zeros((nc,3))
    for k in range(len(ini)-1):
        for a in range(ini[k],ini[k+1]):
            ca=orden[a];fa=ca//3;s0=s1=s2=0.
            for b in range(ini[k],ini[k+1]):
                fb=orden[b]//3
                if fn[fa,0]*fn[fb,0]+fn[fa,1]*fn[fb,1]+fn[fa,2]*fn[fb,2]>=cosu: s0+=fn[fb,0]*pe[fb];s1+=fn[fb,1]*pe[fb];s2+=fn[fb,2]*pe[fb]
            l=(s0*s0+s1*s1+s2*s2)**.5+1e-20;o[ca,0]=s0/l;o[ca,1]=s1/l;o[ca,2]=s2/l
    return o
def normales(V,F,W,ang,tol=3):
    """devuelve la normal por esquina (3·caras) y las caras con área"""
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);l=np.linalg.norm(n,axis=1);ok=l>1e-7;F=F[ok];n=n[ok]/l[ok][:,None];pe=l[ok]*np.asarray(W)[ok]
    key=np.unique(np.round(V,tol),axis=0,return_inverse=True)[1].ravel();kc=key[F].ravel();od=np.argsort(kc,kind='stable');ks=kc[od];ini=np.r_[0,np.nonzero(np.diff(ks))[0]+1,len(ks)];return _esq(n,pe,od,ini,np.cos(np.radians(ang)),len(kc)),ok

def norm_pieza(p,V,F,R):
    """normales de una pieza ya colocada; donde hay superficie exacta (casco) se usa la suya"""
    N,ok=normales(V,F,p['W'],p['ang'])
    if 'NK' in p: K=p['NK']@R.T;K=K if np.linalg.det(R)>0 else K[:,::-1];N=K[ok].reshape(-1,3)
    return N,ok
