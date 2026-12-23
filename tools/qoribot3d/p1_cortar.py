"""Paso 1: suaviza el escalonado del modelo base y lo corta en piezas de robot con operaciones booleanas limpias."""
import numpy as np, manifold3d as M, scipy.sparse as sp
from vista import *
b=np.load('base2.npz');V,F=b['V'].copy(),b['F'];n=len(V)
E=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]];A=sp.coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)).tocsr();A=((A+A.T)>0).astype(float);L=sp.diags(1/np.asarray(A.sum(1)).ravel())@A
for i in range(16):
    V=V+.55*(L@V-V);V=V-.575*(L@V-V)
def man(V,F): return M.Manifold(M.Mesh(vert_properties=np.asarray(V,'f4'),tri_verts=np.asarray(F,'u4')))
def arr(m):
    q=m.to_mesh();return np.asarray(q.vert_properties)[:,:3].astype(float),np.asarray(q.tri_verts).astype(int)
def caja(a,b): a=np.array(a,float);b=np.array(b,float);return M.Manifold.cube((b-a).tolist()).translate(a.tolist())
def rotz(d):
    d=np.array(d,float);d/=np.linalg.norm(d);t=np.array([0,-1,0.]);x=np.cross(t,d);x/=np.linalg.norm(x);y=np.cross(d,x);return np.c_[x,y,d]
def cil(p,d,s0,s1,r0,r1=None,seg=96):
    c=M.Manifold.cylinder(s1-s0,r0,r1 if r1 else r0,seg);R=rotz(d);o=np.array(p)+np.array(d)/np.linalg.norm(d)*s0;return c.transform(np.c_[R,o])
def semi(p,nrm,g=3.):   # semiespacio por debajo del plano (contra la normal)
    R=rotz(nrm);c=M.Manifold.cube([g*2,g*2,g]).translate([-g,-g,-g]);return c.transform(np.c_[R,np.array(p,float)])
B=man(V,F);print(B.status(),B.num_tri())
Az=lambda l:(np.array([l*.409,-.081,-.1825]),np.array([l*.434,-.354,-.8285])/np.linalg.norm([.434,.354,.8285]))
P={}
# ---- cabeza: sin plumas, asas ni pomo; la franja se reconstruye siguiendo su propio arco
cab=B^caja((-1,-1,.231),(1,1,2))
from trimesh import Trimesh;from trimesh.ray.ray_pyembree import RayMeshIntersector;import scipy.ndimage as nd
cv,cf=arr(cab);C=np.array([0,.0,.47]);na,nb_=720,360
al=np.arange(na)/na*2*np.pi;be=(np.arange(1,nb_)/nb_-.5)*np.pi;AA,BB=np.meshgrid(al,be,indexing='ij')     # al: giro alrededor del eje x (0 frente, 90 arriba); be: hacia los lados
D=np.stack([np.sin(BB),-np.cos(BB)*np.cos(AA),np.cos(BB)*np.sin(AA)],-1);RI=RayMeshIntersector(Trimesh(cv,cf,process=False));o=C+D.reshape(-1,3)*3
loc,ri,_=RI.intersects_location(o,-D.reshape(-1,3),multiple_hits=False);Rr=np.full(AA.size,np.nan);Rr[ri]=np.linalg.norm(loc-C,axis=1);Rr=Rr.reshape(AA.shape)
q=(cv[:,2]>.30)&(cv[:,2]<.56)&(np.abs(cv[:,0])<.27);p=cv[q]-C;K=np.linalg.lstsq(np.c_[p**2,p],np.ones(len(p)),rcond=None)[0]
qa=(D**2)@K[:3];qb=D@K[3:];R0=(-qb+np.sqrt(qb**2+4*qa))/(2*qa);res=Rr-R0
arriba=(AA>np.radians(35))&(AA<np.radians(150));franja=np.abs(BB)<np.radians(19)
mal=arriba&(np.abs(BB)<np.radians(72))&(D[...,2]>.18)&(res>np.where(franja,.036,.012));mal=nd.binary_dilation(mal,iterations=13)
mal|=(AA>np.radians(44))&(AA<np.radians(136))&(np.abs(BB)<np.radians(40));mal&=(AA>np.radians(25))&(AA<np.radians(160))&(np.abs(BB)<np.radians(56));perilla=(np.abs(BB)>=np.radians(50))&(np.abs(BB)<np.radians(84))&(AA>np.radians(40))&(AA<np.radians(150))&(D[...,2]>.265)&(nd.binary_dilation(res>.012,iterations=9));mal|=perilla
# relleno en dos zonas: calota (polinomio liso, simétrico) y franja central (su propio arco, columna por columna)
def base(D): x2,y,z=D[...,0]**2,D[...,1],D[...,2];return np.stack([np.ones_like(y),y,z,x2,y*y,z*z,y*z,x2*y,x2*z,y**3,y*y*z,y*z*z,z**3,x2*x2,x2*y*y,x2*z*z],-1)
G=base(D);cal=(AA>np.radians(30))&(AA<np.radians(178))&(np.abs(BB)>np.radians(24))&(np.abs(BB)<np.where(D[...,2]>.24,np.radians(80),np.radians(60)))&~nd.binary_dilation(mal,iterations=3)&(np.abs(res)<.05)&~((AA<np.radians(75))&(D[...,2]<.35))&(D[...,2]>.05)
for it in range(4):
    co=np.linalg.lstsq(G[cal],Rr[cal],rcond=None)[0];e_=np.abs(G@co-Rr);cal=cal&(e_<max(.004,2.5*np.median(e_[cal])))
liso_=G@co;print('calota: error medio',e_[cal].mean().round(5),cal.sum())
R2=Rr.copy();R2[mal]=liso_[mal]
for b_ in np.nonzero(np.abs(be)<np.radians(23.5))[0]:
    k=np.nonzero(mal[:,b_])[0]
    if len(k)==0: continue
    v_=np.arange(max(0,k[0]-60),min(na//2-6,k[-1]+60));ok=~nd.binary_dilation(mal[:,b_],iterations=2)[v_];y_=Rr[v_,b_]-liso_[v_,b_];c3=np.polyfit(al[v_][ok]-1.57,y_[ok],3);pv=np.polyval(c3,al-1.57);e0=np.median((Rr[k[0]-6:k[0]-1,b_]-liso_[k[0]-6:k[0]-1,b_])-pv[k[0]-6:k[0]-1]);e1=np.median((Rr[k[-1]+2:k[-1]+7,b_]-liso_[k[-1]+2:k[-1]+7,b_])-pv[k[-1]+2:k[-1]+7]);t_=(k-k[0])/max(k[-1]-k[0],1);R2[k,b_]=liso_[k,b_]+pv[k]+e0*(1-t_)+e1*t_
# empalme sin escalón en el borde del parche
dif=np.where(mal,0,Rr-R2);bo=nd.binary_dilation(mal,iterations=2)&~mal;src=np.where(bo,Rr-np.where(np.abs(BB)>np.radians(23.5),liso_,Rr),0);wg=nd.gaussian_filter(bo.astype(float),4);cr=nd.gaussian_filter(src,4)/np.maximum(wg,1e-6);R2[mal]+=np.clip(cr[mal],-.006,.006)*np.exp(-(nd.distance_transform_edt(mal)[mal]/6)**2)*(np.abs(BB[mal])>np.radians(23.5))
R2=np.where(mal,nd.gaussian_filter(R2,(3,.6)),R2)
top=np.where(mal,R2,.9);pt=C+D*top[...,None]
nbp=nb_-1;idx=np.arange(na*nbp).reshape(na,nbp);v=np.r_[pt.reshape(-1,3),[C+[-.9,0,0]],[C+[.9,0,0]]];sg=np.roll(idx,-1,0)
f=np.r_[np.c_[idx[:,:-1].ravel(),sg[:,:-1].ravel(),sg[:,1:].ravel()],np.c_[idx[:,:-1].ravel(),sg[:,1:].ravel(),idx[:,1:].ravel()],np.c_[np.full(na,na*nbp),sg[:,0],idx[:,0]],np.c_[np.full(na,na*nbp+1),idx[:,-1],sg[:,-1]]]
pr=man(v,f);print('estrella',pr.status(),pr.volume());pr=pr if pr.volume()>0 else man(v,f[:,::-1]);cs_=(cab^pr)-caja((-1,.12,.2),(1,1,.262))
cv,cf=arr(cs_);RI=RayMeshIntersector(Trimesh(cv,cf,process=False));nz_,ne_=144,26;fi_=np.arange(nz_)/nz_*2*np.pi;e0=-39.;ele=np.radians(np.linspace(e0,-90,ne_+1)[:-1])
def tiro(e): d=np.c_[np.cos(e)*np.sin(fi_),-np.cos(e)*np.cos(fi_),np.full(nz_,np.sin(e))];o=C+d*2;loc,ri,_=RI.intersects_location(o,-d,multiple_hits=False);q=np.full(nz_,np.nan);q[ri]=np.linalg.norm(loc-C,axis=1);return q
r0=nd.median_filter(tiro(np.radians(e0)),9,mode='wrap');r1=nd.median_filter(tiro(np.radians(e0+4)),9,mode='wrap');r0=nd.gaussian_filter1d(r0,2.5,mode='wrap');pend=np.clip((r0-nd.gaussian_filter1d(r1,2.5,mode='wrap'))/4,-.004,.001);v=[];f=[]
for i_,e in enumerate(ele):
    t_=i_/ne_;R_=(1-t_)**2*(1+2*t_)*r0+t_*(1-t_)**2*pend*(90+e0)*1.0+(t_**2*(3-2*t_))*.268
    v+=list(C+np.c_[np.cos(e)*np.sin(fi_),-np.cos(e)*np.cos(fi_),np.full(nz_,np.sin(e))]*(R_*(1 if i_ else .9995))[:,None])
n_=len(v);v+=[C+[0,0,-.268],C]
for i_ in range(ne_-1):
    for j_ in range(nz_): k_=(j_+1)%nz_;f+=[(i_*nz_+j_,(i_+1)*nz_+j_,(i_+1)*nz_+k_),(i_*nz_+j_,(i_+1)*nz_+k_,i_*nz_+k_)]
for j_ in range(nz_): k_=(j_+1)%nz_;f+=[((ne_-1)*nz_+j_,n_,(ne_-1)*nz_+k_),(n_+1,j_,k_)]
v=np.array(v,float);f=np.array(f);cu=man(v,f);cu=cu if cu.volume()>0 else man(v,f[:,::-1]);print('mentón',cu.status(),cu.volume(),r0.min().round(3),r0.max().round(3))
cono=man(np.r_[v[:nz_]*0+C+(v[:nz_]-C)*1.6,[C-[0,0,1.2]],[C]],np.r_[[(j_,n0,(j_+1)%nz_) for j_ in range(nz_) for n0 in (nz_,)],[(nz_+1,j_,(j_+1)%nz_) for j_ in range(nz_)]]);cono=cono if cono.volume()>0 else man(np.r_[v[:nz_]*0+C+(v[:nz_]-C)*1.6,[C-[0,0,1.2]],[C]],np.r_[[(j_,(j_+1)%nz_,nz_) for j_ in range(nz_)],[(nz_+1,(j_+1)%nz_,j_) for j_ in range(nz_)]])
P['casco']=(cs_-cono)+cu
# ---- piernas: la bruta de cada lado tiene pegado algo distinto (brújula / bolsa); la intersección con su espejo queda limpia
bi=B^caja((-.34,-.30,-1.2),(-.015,.075,-.2));bd=B^caja((.015,-.30,-1.2),(.34,.075,-.2))
esp=lambda m:m.mirror([1,0,0])
mus=(bd^esp(bi))^(M.Manifold.cylinder(1.2,.128,.128,96).translate([.16,-.088,-1.3])+caja((0,-.3,-.68),(.33,-.14,-.54)))
corte=semi((.036,0,-.467),(-1.37,0,1))^caja((-1,-1,-2),(1,1,-.306))
rod=caja((.09,-.5,-.668),(.262,-.135,-.556))
for l in (1,-1):
    m=(mus^corte)^caja((-1,-1,-.628),(1,1,1));m=m-rod
    k=(mus^caja((-1,-1,-.662),(1,1,-.628)))+(mus^rod)
    P['muslo'+'DxI'[l+1]]=m if l==1 else esp(m);P['rodilla'+'DxI'[l+1]]=k if l==1 else esp(k)
bt=(B^caja((0,-.6,-1.2),(.6,.4,-.690)))^esp(B^caja((-.6,-.6,-1.2),(0,.4,-.690)));P['botaI']=bt;P['botaD']=esp(bt)
# ---- torso y pelvis (los brazos son cilindros: se tornean en el paso 2 con las mismas medidas)
an=None
for l in (1,-1):
    c,u=Az(l);q=cil(c,u,-.45,.2,.112);an=q if an is None else an+q
tr=B^caja((-.27,-.36,-.50),(.27,.10,.10));tr=tr-an
for l in (1,-1):
    m=mus if l==1 else esp(mus);ct=corte if l==1 else esp(corte);tr=tr-ct
zs=np.array([-.60,-.32,-.22,-.16,-.10,-.04,.02,.055]);ws=np.array([.30,.30,.262,.196,.176,.158,.142,.130]);fs_=np.array([.40,.40,.40,.30,.292,.286,.280,.274]);na_=72;a_=np.arange(na_)/na_*2*np.pi;v=[];f=[]
for z_,w_,d_ in zip(zs,ws,fs_):
    sn,cs=np.sin(a_),np.cos(a_);ex=3.2;b_=np.where(cs>0,d_,.095);rr=(np.abs(sn/w_)**ex+np.abs(cs/b_)**ex)**(-1/ex);v+=list(np.c_[sn*rr,-cs*rr,np.full(na_,z_)])
for i_ in range(len(zs)-1):
    for j_ in range(na_): k_=(j_+1)%na_;A_,B_,C_,D_=i_*na_+j_,i_*na_+k_,(i_+1)*na_+k_,(i_+1)*na_+j_;f+=[(A_,B_,C_),(A_,C_,D_)]
n_=len(v);v+=[(0,0,zs[0]),(0,0,zs[-1])]
for j_ in range(na_): k_=(j_+1)%na_;f+=[(n_,k_,j_),(n_+1,(len(zs)-1)*na_+j_,(len(zs)-1)*na_+k_)]
v=np.array(v,float);f=np.array(f);lof=man(v,f);lof=lof if lof.volume()>0 else man(v,f[:,::-1]);print('molde pecho',lof.status(),lof.volume())
tr=(tr^lof)-caja((-.5,-.5,-.7),(-.150,-.17,-.318))
P['torso_bruto']=tr
bol=(B^caja((.19,-.24,-.47),(.31,.06,-.27)))-mus.translate([-.16,.088,0]).scale([1.03,1.03,1]).translate([.16,-.088,0]);P['bolsa']=bol
def grande(m,v=2e-5):
    q=[x for x in m.decompose() if x.volume()>v];r=q[0]
    for x in q[1:]: r=r+x
    return r
P={k:grande(m) for k,m in P.items()}
np.savez('p1.npz',**{k+'_V':arr(m)[0] for k,m in P.items()},**{k+'_F':arr(m)[1] for k,m in P.items()})
for k,m in P.items(): print(k,m.num_tri(),len(m.decompose()),[round(x,2) for x in m.bounding_box()])
def junta(ks):
    vs,fs,n=[],[],0
    for k in ks: v,f=arr(P[k]);vs.append(v);fs.append(f+n);n+=len(v)
    return np.vstack(vs),np.vstack(fs)
VV,FF=junta(P);hoja('v/p1.png',[pinta(VV,FF,az=a,el=e,esc=430,w=560,h=880) for a,e in ((0,0),(-45,8),(-90,0),(180,0),(45,-15))]+[],5)
v,f=arr(P['casco']);hoja('v/p1h.png',[pinta(v,f,az=a,el=e,c=(0,0,.5),esc=800,w=560,h=560) for a,e in ((0,20),(-50,25),(180,20),(0,85),(50,20))],5)
