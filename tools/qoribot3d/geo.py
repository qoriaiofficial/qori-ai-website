import numpy as np
def nz(v): v=np.asarray(v,float);return v/np.linalg.norm(v)
def marco(d,ref=(0,-1,0)):
    d=nz(d);r=np.asarray(ref,float);x=np.cross(r,d);
    if np.linalg.norm(x)<1e-6: x=np.cross([1,0,0],d)
    x=nz(x);return x,np.cross(d,x),d          # x, y, eje
class Pz:
    """pieza: V, F, material por cara, hueso por vértice"""
    def __init__(s): s.V=np.zeros((0,3));s.F=np.zeros((0,3),int);s.M=[];s.H=[]
    def add(s,V,F,mat,hueso):
        F=np.asarray(F,int);s.F=np.r_[s.F,F+len(s.V)];s.V=np.r_[s.V,np.asarray(V,float)];s.M+=list(mat) if isinstance(mat,(list,np.ndarray)) else [mat]*len(F);s.H+=list(hueso) if isinstance(hueso,(list,np.ndarray)) else [hueso]*len(V);return s
def torno(perfil,p,d,seg,mats,ref=(0,-1,0),esc=(1,1)):
    """perfil [(s,r)...]; mats: material de cada tramo. r=0 en los extremos cierra."""
    x,y,z=marco(d,ref);p=np.asarray(p,float);a=np.arange(seg)/seg*2*np.pi;V=[];ix=[];F=[];M=[]
    for s,r in perfil:
        if r<=1e-9: ix.append([len(V)]*seg);V.append(p+z*s)
        else: ix.append(list(range(len(V),len(V)+seg)));V+=[p+z*s+x*np.cos(t)*r*esc[0]+y*np.sin(t)*r*esc[1] for t in a]
    for i in range(len(perfil)-1):
        for j in range(seg):
            k=(j+1)%seg;A,B,C,D=ix[i][j],ix[i][k],ix[i+1][k],ix[i+1][j]
            if A!=B: F.append((A,B,C));M.append(mats[i] if isinstance(mats,list) else mats)
            if C!=D: F.append((A,C,D));M.append(mats[i] if isinstance(mats,list) else mats)
    return np.array(V),np.array(F),M
def bola(p,r,seg=16,mat='oscuro',d=(0,0,1),n=9):
    t=np.linspace(-np.pi/2,np.pi/2,n);pf=[(np.sin(a)*r,max(np.cos(a)*r,0) if 0<i<n-1 else 0) for i,a in enumerate(t)];return torno(pf,p,d,seg,mat)
def rcaja(tam,rad,c,ejes=None,n=3,mat='oscuro',abomba=0.):
    """caja redondeada: tam (x,y,z), radio, centro, ejes como columnas"""
    tam=np.array(tam,float)/2;rad=min(rad,tam.min()*.999);g=np.r_[-1+0*np.linspace(0,1,1)];V=[];F=[];key={}
    a=np.linspace(-1,1,2*n+2)     # reparto con más densidad en los cantos
    def eje1(h): e=np.r_[-h+rad*(1-np.cos(np.linspace(0,np.pi/2,n+1))),h-rad*(1-np.cos(np.linspace(np.pi/2,0,n+1)))];return e
    L=[eje1(h) for h in tam]
    for ax in range(3):
        u,v=(ax+1)%3,(ax+2)%3
        for sg in (-1,1):
            id_={}
            for i,pu in enumerate(L[u]):
                for j,pv in enumerate(L[v]):
                    q=np.zeros(3);q[ax]=sg*tam[ax];q[u]=pu;q[v]=pv;k=tuple(np.round(q,7))
                    if k not in key:
                        nu=np.clip(q,-(tam-rad),tam-rad);w=q-nu;l=np.linalg.norm(w);key[k]=len(V);V.append(nu+w/l*rad if l>1e-9 else q)
                    id_[i,j]=key[k]
            m,o=len(L[u]),len(L[v])
            for i in range(m-1):
                for j in range(o-1):
                    A,B,C,D=id_[i,j],id_[i+1,j],id_[i+1,j+1],id_[i,j+1];f=[(A,B,C),(A,C,D)]
                    F+=f if sg>0 else [t[::-1] for t in f]
    V=np.array(V);F=np.array([f for f in F if len(set(f))==3])
    if abomba: V[:,1]-=abomba*(1-(V[:,0]/tam[0])**2)*(1-(V[:,2]/tam[2])**2)*np.sign(-V[:,1])*-1*(np.abs(V[:,1])>tam[1]*.5)
    E=np.eye(3) if ejes is None else np.asarray(ejes);return V@E.T+np.asarray(c,float),F,mat
def cinta(P,anc,gr,ref,mat='oro',rad=.35,cierra=True):
    """tubo de sección rectangular redondeada a lo largo de una curva"""
    P=np.asarray(P,float);n=len(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);anc=np.broadcast_to(anc,n);gr=np.broadcast_to(gr,n);V=[];F=[]
    sec=[(-1+rad*.6,-1),(1-rad*.6,-1),(1,-1+rad),(1,1-rad),(1-rad*.6,1),(-1+rad*.6,1),(-1,1-rad),(-1,-1+rad)];m=len(sec)
    for i in range(n):
        r=np.asarray(ref(i/(n-1)) if callable(ref) else ref,float);N=nz(r-(r@T[i])*T[i]);B=np.cross(T[i],N)
        V+=[P[i]+B*a*anc[i]/2+N*b*gr[i]/2 for a,b in sec]
    for i in range(n-1):
        for j in range(m): k=(j+1)%m;a,b,c,d=i*m+j,i*m+k,(i+1)*m+k,(i+1)*m+j;F+=[(a,b,c),(a,c,d)]
    if cierra:
        for i,s in ((0,-1),(n-1,1)):
            c=len(V);V.append(P[i]+T[i]*s*gr[i]*.12)
            for j in range(m): k=(j+1)%m;F.append((c,i*m+j,i*m+k) if s>0 else (c,i*m+k,i*m+j))
    V=np.array(V);F=np.array(F);return V,F,mat
def aro(c,n,R,r,seg=24,m=8,mat='oro',ov=(1,1),ref=(0,0,1)):
    x,y,z=marco(n,ref);V=[];F=[]
    for i in range(seg):
        a=i/seg*2*np.pi;e=x*np.cos(a)*ov[0]+y*np.sin(a)*ov[1];q=np.asarray(c)+e*R;er=nz(e)
        for j in range(m): b=j/m*2*np.pi;V.append(q+er*np.cos(b)*r+z*np.sin(b)*r)
    for i in range(seg):
        for j in range(m): a,b,c_,d=i*m+j,((i+1)%seg)*m+j,((i+1)%seg)*m+(j+1)%m,i*m+(j+1)%m;F+=[(a,b,c_),(a,c_,d)]
    V=np.array(V);F=np.array(F);return V,F,mat
def fuera(V,F):
    """orienta hacia fuera una malla cerrada"""
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]];return F if (a*np.cross(b,c)).sum()>0 else F[:,::-1]
