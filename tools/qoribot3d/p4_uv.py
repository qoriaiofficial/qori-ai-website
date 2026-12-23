"""Paso 4: rostro (ojos y boca como piezas propias), UV de todo el modelo y mapa de posiciones por texel."""
import numpy as np,pickle,xatlas,trimesh,time
from geo import *;from ras import _ras
from trimesh.ray.ray_pyembree import RayMeshIntersector
O=pickle.load(open('p3.pkl','rb'));RI=RayMeshIntersector(trimesh.Trimesh(O['casco']['V'],O['casco']['F'],process=False))
def visor(xz):
    xz=np.asarray(xz,float);o=np.c_[xz[:,0],np.full(len(xz),-1.),xz[:,1]];loc,ri,_=RI.intersects_location(o,np.repeat([[0,1.,0]],len(o),0),multiple_hits=False);y=np.full(len(o),np.nan);y[ri]=loc[:,1];return np.c_[xz[:,0],y,xz[:,1]]
def trazo(xz,nom,h,w=.0215):
    P=visor(xz);C=np.array([0,-.02,.40]);P=P+(P-C)/np.linalg.norm(P-C,axis=1,keepdims=True)*.0035;r=lambda t:-(np.array([np.interp(t,np.linspace(0,1,len(P)),P[:,i]) for i in range(3)])-C)*-1
    a=np.linspace(0,1,len(P));an=w*np.where((a<.01)|(a>.99),.74,1.);V,F,M=cinta(P,an,.006,r,'cian',.5);F=fuera(V,F);O[nom]=dict(V=V,F=F,M=np.array(['cian']*len(F)),H=np.array([h]*len(V)))
t=np.linspace(0,np.pi,17)
for s,k in ((1,'L'),(-1,'R')):
    xs=np.r_[[-.0475]*3,-.0475*np.cos(t),[.0475]*3];zs=np.r_[[.349,.362,.375],.384+.041*np.sin(t),[.375,.362,.349]];trazo(np.c_[s*.114+xs,zs],'ojo_'+k,'ojo.'+k)
u=np.linspace(-1,1,17);trazo(np.c_[u*.050,.318-.030*(1-np.abs(u)**2.1)],'boca','boca',.0185)
TAM=2048;ALTO_CAPA=600
esc=dict(cadera=.35,codo=.45,junta=.45,cuello=.4,casco=1.12,ojo=1.2,boca=1.2,pluma=1.15,brujula=1.3,broche=1.6,torso=1.15,mano=.95,borlas=.7,mochila=.85,brazo=.7)
at=xatlas.Atlas();K=[k for k in O if k!='capa'];t0=time.time()
for k in K:
    e=next((v for a,v in esc.items() if k.startswith(a)),1.);at.add_mesh((O[k]['V']*e).astype('f4'),O[k]['F'].astype('u4'))
co=xatlas.ChartOptions();co.max_cost=3.;co.normal_deviation_weight=1.6;co.max_iterations=2;po=xatlas.PackOptions();po.padding=3;po.resolution=1900;po.bilinear=True;po.create_image=False
at.generate(co,po);print('atlas',at.width,at.height,at.utilization if hasattr(at,'utilization') else '',round(time.time()-t0,1),'s',at.chart_count)
W_,H_=at.width,at.height
for i,k in enumerate(K):
    vm,f,uv=at[i];o=O[k];o['V']=o['V'][vm];o['H']=o['H'][vm];o['F']=f.astype(int);o['uv']=np.c_[uv[:,0],ALTO_CAPA/TAM+uv[:,1]*(1-ALTO_CAPA/TAM)]
# capa: rejilla propia (exterior arriba, forro reducido)
o=O['capa'];Vc,Fc,Mc=o['V'],o['F'],o['M'];z=np.load('capa.npz');nf,nt=z['PH'].shape;idx=lambda i,j,c:(i%nf)*nt+j+c*nf*nt
V=[];uv=[];F=[];M=[];CP=[]
for c in (0,1):
    b=len(V);h0,h1=((2,ALTO_CAPA*.72),(ALTO_CAPA*.74,ALTO_CAPA-6))[c]
    for i in range(nf+1):
        for j in range(nt): V.append(Vc[idx(i,j,c)]);uv.append(((3+(TAM-6)*i/nf)/TAM,(h0+(h1-h0)*j/(nt-1))/TAM));CP.append((i/nf,j/(nt-1),c))
    for i in range(nf):
        for j in range(nt-1):
            a,b_,c_,d=b+i*nt+j,b+i*nt+j+1,b+(i+1)*nt+j+1,b+(i+1)*nt+j;q=[(a,b_,c_),(a,c_,d)];F+=q if c==0 else [x[::-1] for x in q];M+=['tela' if c==0 else 'forro']*2
n1=(nf+1)*nt
for i in range(nf):
    a,d=i*nt+nt-1,(i+1)*nt+nt-1;F+=[(a,a+n1,d+n1),(a,d+n1,d)];M+=['fleco']*2;a,d=i*nt,(i+1)*nt;F+=[(a+n1,a,d),(a+n1,d,d+n1)];M+=['tela']*2
V=np.array(V);F=np.array(F);
# orientación igual que la original
n0=np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][2]]-V[F[0][0]]);sg=np.sign(n0@(V[F[0][0]]-np.array([0,-.02,V[F[0][0]][2]-.05])));F=F if sg>0 else F[:,::-1]
O['capa']=dict(V=V,F=F,M=np.array(M),H=np.array(['capa']*len(V)),uv=np.array(uv),cp=np.array(CP))
pickle.dump(O,open('p4.pkl','wb'));print('caras',sum(len(o['F']) for o in O.values()),'vértices',sum(len(o['V']) for o in O.values()))
# mapa por texel
import numpy as np
from ras import nor_v
ids=[];B=[];ks=list(O);off=0;VV=[];FF=[];UU=[]
for k in ks: VV.append(O[k]['V']);FF.append(O[k]['F']+off);UU.append(O[k]['uv']);off+=len(O[k]['V'])
VV=np.vstack(VV);FF=np.vstack(FF);UU=np.vstack(UU);Q=np.c_[UU*TAM-.5,np.zeros(len(UU))];t_,z_,b_=_ras(Q,FF.astype(np.int64),TAM,TAM);print('cobertura',(t_>=0).mean().round(3));np.savez('texel.npz',t=t_,b=b_.astype('f4'))
