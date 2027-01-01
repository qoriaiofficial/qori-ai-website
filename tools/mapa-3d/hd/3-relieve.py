import glob,os,math,numpy as np,time
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter,map_coordinates
t0=time.time();L0,L1,B1=-81.8,-68.2,.4;W,H=4096,5760;PX=W/(L1-L0);B0=B1-H/PX
T={tuple(map(int,os.path.basename(p)[:-4].split('_'))):p for p in glob.glob('t10/*.png')}
x0,y0=min(k[0] for k in T),min(k[1] for k in T);nx,ny=max(k[0] for k in T)-x0+1,max(k[1] for k in T)-y0+1
d=np.zeros((ny*256,nx*256),np.float32)
def f(i):
    (x,y),p=i;a=np.asarray(Image.open(p).convert('RGB')).astype(np.float32);d[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
with ThreadPoolExecutor(4) as e:list(e.map(f,T.items()))
print(len(T),nx*ny,d.shape,d.min(),d.max(),time.time()-t0)
N=1024*256;lon=L0+(np.arange(W)+.5)/PX;lat=B1-(np.arange(H)+.5)/PX
cx=(lon+180)/360*N-x0*256-.5;cy=(1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*N-y0*256-.5
def g(k):
    a,b=k*720,(k+1)*720;ya,yb=max(0,int(cy[a])-12),min(d.shape[0],int(cy[b-1])+13);s=gaussian_filter(d[ya:yb],.85)
    return map_coordinates(s,np.meshgrid(cy[a:b]-ya,cx,indexing='ij'),order=1,mode='nearest').astype(np.float32)
with ThreadPoolExecutor(3) as e:Z=np.concatenate(list(e.map(g,range(8))))
np.save('Z.npy',Z);print('B0',B0,'px/grado',PX,Z.shape,Z.min(),Z.max(),time.time()-t0)
for n,lo,la in(('Huascarán',-77.604,-9.122),('Coropuna',-72.655,-15.52),('Misti',-71.409,-16.294),('Ausangate',-71.231,-13.789),('Colca (cañón)',-71.9,-15.61),('Titicaca',-69.6,-15.9)):
    i,j=int((B1-la)*PX),int((lo-L0)*PX);q=Z[i-9:i+10,j-9:j+10];print(n,int(q.max()),int(q.min()))
