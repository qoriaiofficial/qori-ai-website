"""Herramientas de modelado propias. Unidad: 1 = 1 píxel de los renders de 1024 px. X = izquierda del personaje, Y = atrás, Z = arriba (suela en 0)."""
import numpy as np, triangle as tri
from scipy.interpolate import PchipInterpolator as PC, CubicSpline as CS
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
def nz(v,ax=-1): v=np.asarray(v,float);return v/np.maximum(np.linalg.norm(v,axis=ax,keepdims=True),1e-12)
def marco(d,ref=(0,-1,0)):
    d=nz(d);x=np.cross(np.asarray(ref,float),d)
    if np.linalg.norm(x)<1e-6: x=np.cross([1,0,0],d)
    x=nz(x);return x,np.cross(d,x),d
def rot(ax,g):
    ax=nz(ax);a=np.radians(g);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
class Ma:
    """malla: V, F, material y peso de normal por cara, coordenada de diseño q por vértice"""
    def __init__(s,V=None,F=None,M='crema',W=None,q=None):
        s.V=np.zeros((0,3)) if V is None else np.asarray(V,float);s.F=np.zeros((0,3),int) if F is None else np.asarray(F,int).reshape(-1,3);n=len(s.F)
        s.M=np.array([M]*n,dtype=object) if isinstance(M,str) else np.asarray(M,dtype=object);s.W=np.ones(n) if W is None else np.asarray(W,float);s.q=s.V.copy() if q is None else np.asarray(q,float);s.uvp=np.full((len(s.V),2),np.nan)
    def __add__(s,o): r=Ma(np.r_[s.V,o.V],np.r_[s.F,o.F+len(s.V)],np.r_[s.M,o.M],np.r_[s.W,o.W],np.r_[s.q,o.q]);r.uvp=np.r_[s.uvp,o.uvp];return r
    def mueve(s,R=None,t=(0,0,0)):
        R=np.eye(3) if R is None else np.asarray(R,float);F=s.F if np.linalg.det(R)>0 else s.F[:,::-1];r=Ma(s.V@R.T+np.asarray(t,float),F,s.M,s.W,s.q);r.uvp=s.uvp;return r
    def fuera(s):
        a,b,c=(s.V[s.F[:,i]]-s.V.mean(0) for i in range(3))
        if (a*np.cross(b,c)).sum()<0: s.F=s.F[:,::-1]
        return s
def dens(P,res):
    """densifica un contorno cerrado conservando las esquinas"""
    P=np.asarray(P,float);o=[]
    for a,b in zip(P,np.roll(P,-1,0)): n=max(1,int(np.ceil(np.linalg.norm(b-a)/res)));o+=[a+(b-a)*i/n for i in range(n)]
    return np.array(o)
def curva(P,n=6,cerrada=True):
    """contorno suave que pasa por los puntos"""
    P=np.asarray(P,float);Q=np.r_[P,P[:1]] if cerrada else P;t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1)**.7)];c=CS(t,Q,bc_type='periodic' if cerrada else 'natural');u=np.concatenate([np.linspace(t[i],t[i+1],n,endpoint=False) for i in range(len(t)-1)]);return c(u if cerrada else np.r_[u,t[-1]])
def rrect(x0,y0,x1,y1,r=4,n=3):
    a=[]
    for cx,cy,g in ((x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)):
        for k in range(n+1): t=np.radians(g+90*k/n);a.append((cx+r*np.cos(t),cy+r*np.sin(t)))
    return np.array(a)
def inglete(P):
    e=nz(np.roll(P,-1,0)-P);n=np.c_[e[:,1],-e[:,0]];m=np.roll(n,1,0);d=np.maximum(1+(n*m).sum(1),.35);return (n+m)/d[:,None]          # hacia fuera en contorno antihorario
def area2(P): x,y=P.T;return .5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)
def placa(P,S,h0,h1,bis=2.,res=9,mat='crema',lado=None,huecos=(),area=None,canto=None,abre=0.,falda=3.):
    """placa de armadura: contorno 2D (a,b) sobre la superficie S(a,b,h), con lados y canto biselado"""
    L=[]
    for i,p in enumerate([P,*huecos]):
        p=dens(p,res);p=p if (area2(p)>0)==(i==0) else p[::-1];L.append(p)
    lado=lado or mat;canto=canto or mat;uvp=[];q=[];F=[];M=[];W=[];ins=[];seg=[];ho=[];k=0;n0=0
    for i,p in enumerate(L):
        n=len(p);m=inglete(p);uvp+=[p+m*min(h1-h0,falda),p+m*min(bis,falda)*.35];q+=[np.c_[p+m*abre,np.full(n,h0)],np.c_[p,np.full(n,h1-bis)]];I_=p-m*bis
        for _ in range(14):
            q0=Polygon(I_)
            if q0.is_valid: break
            e0=np.roll(p,-1,0)-p;e1=np.roll(I_,-1,0)-I_;mal=(e0*e1).sum(1)<.12*(e0*e0).sum(1);mal=mal|np.roll(mal,1)
            if not mal.any(): mal[:]=True
            I_=np.where(mal[:,None],p+(I_-p)*.72,I_)
        ins.append(I_);j=np.arange(n);j2=(j+1)%n
        for a,(mt,w) in enumerate(((lado,1.),(None,0))):
            if a==0: A,B=n0+j,n0+n+j;C,D=n0+n+j2,n0+j2;F+=[np.c_[A,D,C],np.c_[A,C,B]];M+=[lado]*(2*n);W+=[1.]*(2*n)
        n0+=2*n;seg.append(np.c_[k+j,k+j2]);k+=n
        if i: ho.append(np.array(Polygon(p).representative_point().coords[0]))
    I=np.vstack(ins);d=dict(vertices=I,segments=np.vstack(seg));
    if ho: d['holes']=np.array(ho)
    T=None
    for o_ in (f'pYYq20a{area or res*res*.62:.2f}',f'pq20a{area or res*res*.62:.2f}',f'pa{area or res*res*.62:.2f}'):
        try: T=tri.triangulate(d,o_)
        except RuntimeError: continue
        if len(T['vertices'])>=k and np.allclose(T['vertices'][:k],I): break
    assert T is not None,(P.tolist());iv=T['vertices'];q.append(np.c_[iv,np.full(len(iv),h1)]);F.append(T['triangles']+n0);M+=[mat]*len(T['triangles']);W+=[1.]*len(T['triangles']);k=0;b0=0
    for p in L:
        n=len(p);j=np.arange(n);j2=(j+1)%n;A,B=b0+n+j,n0+k+j;D,C=b0+n+j2,n0+k+j2;F+=[np.c_[A,D,C],np.c_[A,C,B]];M+=[canto]*(2*n);W+=[.01]*(2*n);b0+=2*n;k+=n
    if h1-h0>6.5 and falda>1:
        uvp.append(iv);b0=0;F0=[];fs=0;nq=sum(map(len,q));ex_q=[];ex_u=[]
        for i,p in enumerate(L):
            n=len(p);c_=np.r_[p,p[:1]];s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c_,axis=0),axis=1))];m=inglete(p);e=np.r_[p+m*abre,(p+m*abre)[:1]];ex_q+=[np.c_[e,np.full(n+1,h0)],np.c_[c_,np.full(n+1,h1-bis)]];ex_u+=[np.c_[s_,np.full(n+1,0.)],np.c_[s_,np.full(n+1,h1-bis-h0)]];j=np.arange(n);A=nq+j;D=nq+j+1;B=nq+n+1+j;C=nq+n+2+j;F[2*i]=np.c_[A,D,C];F[2*i+1]=np.c_[A,C,B];nq+=2*(n+1)
        q+=ex_q;uvp+=ex_u
    else: uvp.append(iv)
    q=np.vstack(q);F=np.vstack(F);V=S(q[:,0],q[:,1],q[:,2]);c=L[0].mean(0);e=.5;f=lambda a,b,h:S(np.array([a]),np.array([b]),np.array([h]))[0];h=(h0+h1)/2
    c=iv[T['triangles'][0]].mean(0);J=np.cross(f(c[0]+e,c[1],h)-f(c[0]-e,c[1],h),f(c[0],c[1]+e,h)-f(c[0],c[1]-e,h))@(f(c[0],c[1],h+e)-f(c[0],c[1],h-e))
    r=Ma(V,F if J>0 else F[:,::-1],M,W,q);r.uvp=np.vstack(uvp);return r
def plano(c,x,y,n): c,x,y,n=(np.asarray(v,float) for v in (c,x,y,n));return lambda a,b,h:c+np.outer(a,x)+np.outer(b,y)+np.outer(h,n)
def bisel(pf):
    """perfil [(s,r,b,mat del tramo que sigue)] → puntos con cantos matados"""
    o=[];n=len(pf);P=np.array([[p[0],p[1]] for p in pf],float)
    for i,p in enumerate(pf):
        b=p[2] if len(p)>2 else 0;m=p[3] if len(p)>3 else None
        if b and 0<i<n-1:
            u=P[i-1]-P[i];v=P[i+1]-P[i];lu,lv=np.linalg.norm(u),np.linalg.norm(v);o.append((*(P[i]+u/lu*min(b,lu*.48)),1,m));o.append((*(P[i]+v/lv*min(b,lv*.48)),0,m))
        else: o.append((*P[i],0,m))
    return o                                   # (s, r, ¿empieza bisel?, material)
def torno(pf,p=(0,0,0),d=(0,0,1),seg=32,mat='oro',ref=(0,-1,0),esc=None,liso=False):
    pf=bisel(pf) if not liso else [(a,b,0,None) for a,b in pf];x,y,z=marco(d,ref);p=np.asarray(p,float);a=np.arange(seg+1)/seg*2*np.pi;V=[];q=[];F=[];M=[];W=[];ix=[];m=mat;rm=max(b for _,b,*_ in pf);s_=0;pr=None
    for s,r,_,_ in pf:
        if pr is not None: s_+=np.hypot(s-pr[0],r-pr[1])
        pr=(s,r);ex,ey=(1,1) if esc is None else esc(s);ix.append(len(V));V+=[p+z*s+x*np.cos(t)*r*ex+y*np.sin(t)*r*ey for t in a];q+=[(t*rm,s,r) for t in a]
    for i in range(len(pf)-1):
        m=pf[i][3] or m;w=.01 if pf[i][2] else 1.
        for j in range(seg):
            A,B,C,D=ix[i]+j,ix[i]+j+1,ix[i+1]+j+1,ix[i+1]+j
            if pf[i][1]>1e-6: F.append((A,B,C));M.append(m);W.append(w)
            if pf[i+1][1]>1e-6: F.append((A,C,D));M.append(m);W.append(w)
    return Ma(V,F,np.array(M,dtype=object),W,q).fuera()
def casco_convexo(P,mat='oro',mats=None):
    """pieza facetada: envolvente convexa; el peso de cada cara es el área de su faceta"""
    P=np.asarray(P,float);h=ConvexHull(P);F=h.simplices.copy();c=P.mean(0);n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);fl=((P[F].mean(1)-c)*n).sum(1)<0;F[fl]=F[fl][:,::-1];A=np.linalg.norm(n,axis=1)/2;k=np.unique(np.round(h.equations,3),axis=0,return_inverse=True)[1].ravel();ar=np.bincount(k,A)[k];us=np.unique(F);r=np.full(len(P),-1);r[us]=np.arange(len(us))
    return Ma(P[us],r[F],mat,(ar/ar.max())**2+1e-4)
def cajab(tam,b,c=(0,0,0),ejes=None,mat='oro',conico=0.):
    """caja con todos los cantos biselados"""
    t=np.asarray(tam,float)/2;P=[]
    for i in range(3):
        for s in np.array(np.meshgrid([-1,1],[-1,1],[-1,1])).T.reshape(-1,3): e=t-b;e[i]=t[i];P.append(s*e)
    P=np.array(P);P[:,:2]*=(1-conico*P[:,2:]/t[2]);m=casco_convexo(P,mat);m.q=m.V.copy();return m.mueve(None if ejes is None else np.asarray(ejes,float),c)
def extru(P,x0,x1,b,mat,ejes,c):
    """prisma convexo de contorno P (en y,z locales) biselado en los extremos x"""
    P=np.asarray(P,float);g=P.mean(0);m=inglete(P if area2(P)>0 else P[::-1]);P=P if area2(P)>0 else P[::-1];I=P-m*b;Q=np.r_[np.c_[np.full(len(P),x0+b),P],np.c_[np.full(len(P),x1-b),P],np.c_[np.full(len(P),x0),I],np.c_[np.full(len(P),x1),I]];o=casco_convexo(Q,mat);o.q=o.V.copy();return o.mueve(ejes,c)
SEC8=np.array([(-.62,-1),(.62,-1),(1,-.55),(1,.55),(.62,1),(-.62,1),(-1,.55),(-1,-.55)])
def barrido(P,anc,gr,ref,mat='oro',sec=SEC8,cierra=True,cerrado=False,wb=(1,3,5,7)):
    P=np.asarray(P,float);n=len(P);T=nz(np.roll(P,-1,0)-np.roll(P,1,0) if cerrado else np.gradient(P,axis=0));anc=np.broadcast_to(anc,n);gr=np.broadcast_to(gr,n);m=len(sec);V=[];q=[];F=[];W=[];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];per=np.r_[0,np.cumsum(np.linalg.norm((np.roll(sec,-1,0)-sec)*[anc.mean()/2,gr.mean()/2],axis=1))]
    R=np.asarray(ref(np.arange(n)) if callable(ref) else np.repeat([ref],n,0),float)
    for i in range(n):
        N=nz(R[i]-(R[i]@T[i])*T[i]);B=np.cross(T[i],N)
        for j,(a,b) in enumerate(sec): V.append(P[i]+B*a*anc[i]/2+N*b*gr[i]/2);q.append((L[i],a*anc[i]/2,b*gr[i]/2))
    for i in range(n if cerrado else n-1):
        k=(i+1)%n
        for j in range(m): l=(j+1)%m;a,b,c,d=i*m+j,i*m+l,k*m+l,k*m+j;F+=[(a,b,c),(a,c,d)];W+=[.01 if j in wb else 1.]*2
    if cierra and not cerrado:
        for i,s in ((0,-1),(n-1,1)):
            c0=len(V)
            for j,(a,b) in enumerate(sec): N=nz(R[i]-(R[i]@T[i])*T[i]);B=np.cross(T[i],N);V.append(P[i]+T[i]*s*gr[i]*.13+B*a*anc[i]/2*.86+N*b*gr[i]/2*.75);q.append((L[i]+s*2,a*anc[i]/2,b*gr[i]/2))
            c=len(V);V.append(P[i]+T[i]*s*gr[i]*.13);q.append((L[i]+s*2,0,0))
            for j in range(m): l=(j+1)%m;F+=[(i*m+j,i*m+l,c0+l),(i*m+j,c0+l,c0+j),(c0+j,c0+l,c)] if s>0 else [(i*m+l,i*m+j,c0+j),(i*m+l,c0+j,c0+l),(c0+l,c0+j,c)];W+=[.01,.01,1.]
    return Ma(V,F,mat,W,q).fuera()
class Cuerpo:
    """cuerpo por secciones superelípticas: filas (z, a, y_frente, y_atrás, x_centro, n)"""
    def __init__(s,filas,fino=600):
        T=np.array([f+((0,2.4) if len(f)==4 else (2.4,) if len(f)==5 else ()) for f in filas],float);T=T[np.argsort(T[:,0])];t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(T[:,:4],axis=0),axis=1))];u=np.linspace(0,t[-1],fino);R=np.stack([PC(t,T[:,i])(u) for i in range(6)],1);R[:,0]=np.maximum.accumulate(R[:,0]+np.arange(fino)*1e-7);s.R=R;s.u=u
    def sec(s,z): R=s.R;f=lambda i:np.interp(z,R[:,0],R[:,i]);a=np.maximum(f(1),1e-3);yf,ya=f(2),f(3);return a,np.maximum((ya-yf)/2,1e-3),(ya+yf)/2,f(4),f(5)
    def f(s,P): a,b,yc,xc,n=s.sec(P[:,2]);fuera=np.maximum(np.maximum(s.R[0,0]-P[:,2],P[:,2]-s.R[-1,0]),0);return (np.abs((P[:,0]-xc)/a)**n+np.abs((P[:,1]-yc)/b)**n)**(1/n)+fuera
    def az(s,th,z,h=0.):
        """punto a azimut th (0 = frente, + hacia su izquierda) y altura z, separado h"""
        th,z=np.broadcast_arrays(np.asarray(th,float),np.asarray(z,float));a,b,yc,xc,n=s.sec(z);S,C=np.sin(th),-np.cos(th);r=(np.abs(S/a)**n+np.abs(C/b)**n)**(-1/n);x,y=r*S,r*C;nx,ny=np.abs(x/a)**(n-1)*np.sign(x)/a,np.abs(y/b)**(n-1)*np.sign(y)/b;l=np.hypot(nx,ny)+1e-12;return np.stack([xc+x+nx/l*h,yc+y+ny/l*h,z],-1)
    def arco(s,z0):
        """superficie parametrizada por arco (px) desde el frente"""
        t=np.linspace(-np.pi,np.pi,721);P=s.az(t,np.full(721,float(z0)));L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];L-=L[360];return (lambda a,b,h:s.az(np.interp(a,L,t),b,h)),L[-1],(lambda g:np.interp(np.radians(g),t,L))
    def rayo(s,C,D,rm=260.):
        C=np.asarray(C,float);D=nz(D);C=np.broadcast_to(C,D.shape);lo=np.zeros(len(D));hi=np.full(len(D),rm)
        for _ in range(34): m=(lo+hi)/2;d=s.f(C+D*m[:,None])<1;lo=np.where(d,m,lo);hi=np.where(d,hi,m)
        return C+D*lo[:,None]
    def nor(s,P,e=.6):
        g=np.stack([s.f(P+np.eye(3)[i]*e)-s.f(P-np.eye(3)[i]*e) for i in range(3)],1);return nz(g)
    def malla(s,nz_=24,seg=64,mat='crema',tapas=True,filas=None):
        u=np.linspace(0,s.u[-1],nz_) if filas is None else np.interp(filas,s.R[:,0],s.u);Z=np.interp(u,s.u,s.R[:,0]);t=np.arange(seg)/seg*2*np.pi;V=np.vstack([s.az(t,np.full(seg,z)) for z in Z]);F=[]
        for i in range(len(Z)-1):
            for j in range(seg): k=(j+1)%seg;a,b,c,d=i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j;F+=[(a,b,c),(a,c,d)]
        if tapas:
            for i,sg in ((0,-1),(len(Z)-1,1)):
                c=len(V);V=np.r_[V,[V[i*seg:(i+1)*seg].mean(0)]]
                for j in range(seg): k=(j+1)%seg;F.append((c,i*seg+j,i*seg+k) if sg>0 else (c,i*seg+k,i*seg+j))
        return Ma(V,F,mat).fuera()
def anillo(cu,z0,z1,h0,h1,bis,seg=64,mat='cuero',onda=None):
    """banda cerrada alrededor de un cuerpo, con cantos biselados"""
    pr=[(z0,h0,1),(z0,h1-bis,.01),(z0+bis,h1,1),(z1-bis,h1,.01),(z1,h1-bis,1),(z1,h0,1)];t=np.arange(seg+1)/seg*2*np.pi-np.pi;V=[];q=[];F=[];W=[];m=seg+1
    for z,h,_ in pr: V.append(cu.az(t,np.full(m,z)+(onda(t) if onda else 0),h));q.append(np.c_[t*cu.sec((z0+z1)/2)[0],np.full(m,z),np.full(m,h)])
    for i in range(5):
        for j in range(seg): a,b,c,d=i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j;F+=[(a,b,c),(a,c,d)];W+=[pr[i][2]]*2
    return Ma(np.vstack(V),F,mat,W,np.vstack(q)).fuera()
def ojal(c,n,R,r,seg=22,mat='oro',ov=(1,1),ref=(0,0,1),anch=1.):
    x,y,z=marco(n,ref);a=np.arange(seg)/seg*2*np.pi;P=np.asarray(c)+np.outer(np.cos(a)*ov[0],x)*R+np.outer(np.sin(a)*ov[1],y)*R;return barrido(P,2*r*anch,2*r,lambda i:P-np.asarray(c),mat,cerrado=True)

def trazos(L,w):
    """trazos (polilíneas) → polígonos con grosor w: [(contorno, huecos)]"""
    g=unary_union([LineString(l).buffer(w/2,cap_style='square',join_style='mitre') for l in L]);g=g.simplify(.02);g=[g] if g.geom_type=='Polygon' else list(g.geoms);f=lambda r:np.array(r.coords)[:-1];return [(f(p.exterior),[f(h) for h in p.interiors]) for p in g]
def greca(L,w,S,h0,h1,b,mat='oro',res=14):
    o=None
    for e,h in trazos(L,w): m=placa(e,S,h0,h1,b,res,mat,huecos=h,falda=.9);o=m if o is None else o+m
    return o
