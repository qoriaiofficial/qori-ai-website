# Los cinco ríos por su cauce real: la línea de Natural Earth dice cuál es; el agua vista por satélite (JRC) y el fondo de los valles (relieve) dicen por dónde pasa.
import numpy as np,shapefile,time,json
from scipy.ndimage import map_coordinates,minimum_filter,gaussian_filter1d,binary_dilation
from skimage.graph import MCP_Geometric
from skimage.draw import line
from PIL import Image
L0,L1,B1,W,H=-81.8,-68.2,.4,4096,5760;PX=W/(L1-L0);Z=np.load('Z.npy');t0=time.time()
A=np.zeros((10000,10000),np.uint8)      # lon -80..-60, lat 0..-20, 500 px por grado
A[:5000,:5000]=np.load('jrc/80W_0N.npy');A[:5000,5000:]=np.load('jrc/70W_0N.npy');A[5000:,:5000]=np.load('jrc/80W_10S.npy');A[5000:,5000:]=np.load('jrc/70W_10S.npy')
lon=L0+(np.arange(W)+.5)/PX;lat=B1-(np.arange(H)+.5)/PX
O=map_coordinates(A.astype(np.float32),np.meshgrid(-lat*500-.5,(lon+80)*500-.5,indexing='ij'),order=1,mode='constant')/100;np.save('agua.npy',O.astype(np.float32))
r=shapefile.Reader('ne/ne_10m_rivers_lake_centerlines');f=[x[0] for x in r.fields[1:]];R={}
for s in r.shapeRecords():
    d=dict(zip(f,s.record))
    if d['name'] in('Amazonas','Ucayali','Marañón','Huallaga','Madre de Dios'):
        P=s.shape.points;k=list(s.shape.parts)+[len(P)];R[d['name']]=[P[a:b] for a,b in zip(k,k[1:])]
out={}
for n,P in [(n,p) for n,L in R.items() for p in L if len(p)>3]:
    P=np.array(P)
    if n=='Ucayali': P=P[P[:,1]>-10.72]               # el Ucayali empieza en Atalaya, donde se juntan el Tambo y el Urubamba
    P=P[(P[:,0]>L0+.02)&(P[:,0]<L1-.02)&(P[:,1]<B1-.02)]
    if len(P)<3: continue
    q=np.c_[(B1-P[:,1])*PX,(P[:,0]-L0)*PX];s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];m=max(2,int(s[-1]/170));q=np.c_[np.interp(np.linspace(0,s[-1],m+1),s,q[:,0]),np.interp(np.linspace(0,s[-1],m+1),s,q[:,1])]
    dens=np.c_[np.interp(np.linspace(0,s[-1],int(s[-1])),s,(B1-P[:,1])*PX),np.interp(np.linspace(0,s[-1],int(s[-1])),s,(P[:,0]-L0)*PX)].astype(int)
    a0,b0=np.maximum(dens.min(0)-60,0);a1,b1=np.minimum(dens.max(0)+60,[H,W]);z=Z[a0:a1,b0:b1];o=O[a0:a1,b0:b1]
    cor=np.zeros(z.shape,bool);cor[np.clip(dens[:,0]-a0,0,z.shape[0]-1),np.clip(dens[:,1]-b0,0,z.shape[1]-1)]=1;cor=binary_dilation(cor,iterations=30)      # hasta unos 11 km de la línea guía
    sobre=np.clip(z-minimum_filter(z,25),0,1500);c=.05+(1-np.clip(o*1.6,0,1))**2*1.0+sobre/60.;c[~cor]=1e4
    pt=[]                                                    # cada apoyo se corre al punto más barato de su alrededor
    for y,x in q:
        y,x=int(np.clip(y-a0,0,z.shape[0]-1)),int(np.clip(x-b0,0,z.shape[1]-1));ya,xa=max(0,y-22),max(0,x-22);v=c[ya:y+23,xa:x+23];k=np.unravel_index(np.argmin(v),v.shape);pt.append((ya+k[0],xa+k[1]))
    cam=[]
    for a,b in zip(pt[::2],pt[2::2]+([pt[-1]] if len(pt)%2==0 else [])):
        g=MCP_Geometric(c);g.find_costs([a],[b]);cam+=g.traceback(b)[(1 if cam else 0):]
    cam=np.array(cam,float);w=np.array([gaussian_filter1d(cam[:,k],5.0,mode='nearest') for k in(0,1)]).T+[a0,b0]
    if n=='Marañón': w=np.r_[w,[[(B1+4.443)*PX,(-73.445-L0)*PX]]] if w[-1][1]>w[0][1] else np.r_[[[(B1+4.443)*PX,(-73.445-L0)*PX]],w]      # se junta con el Ucayali cerca de Nauta: ahí nace el Amazonas
    en=O[np.clip(w[:,0].round().astype(int),0,H-1),np.clip(w[:,1].round().astype(int),0,W-1)];zz=Z[np.clip(w[:,0].round().astype(int),0,H-1),np.clip(w[:,1].round().astype(int),0,W-1)]
    out.setdefault(n,[]).append(w.tolist());print(n,'puntos',len(w),'| km',int(np.hypot(*np.diff(w,axis=0).T).sum()/PX*111),'| sobre agua de satélite',f'{(en>.15).mean()*100:.0f}%','| altura',int(zz[0]),'→',int(zz[-1]),'| suma de subidas',int(np.clip(np.diff(zz[::20]),0,None).sum()),'m',round(time.time()-t0,1),flush=True)
json.dump(out,open('rios.json','w'))
