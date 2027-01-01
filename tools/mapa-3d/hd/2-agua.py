# ocurrencia de agua (JRC, 30 m) → 500 px por grado
import tifffile,numpy as np,sys
t=sys.argv[1];a=tifffile.TiffFile(f'jrc/{t}.tif');p=a.pages[0];print(p.shape,p.dtype,p.is_tiled,p.tile if p.is_tiled else p.rowsperstrip)
x=p.asarray(maxworkers=1);x=np.where(x==255,0,x);H=x.shape[0]//8*8;o=np.zeros((H//8,x.shape[1]//8),np.uint8)
for i in range(0,H,800): o[i//8:(i+800)//8]=x[i:i+800].reshape(-1,8,x.shape[1]//8,8).mean((1,3))
np.save(f'jrc/{t}.npy',o);print(t,o.shape,o.max(),(o>50).mean())
