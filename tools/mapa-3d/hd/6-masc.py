# Máscaras finas: frontera (Natural Earth 1:10m + costa del relieve), mar/nieve, ríos, lago Titicaca
import numpy as np,json,shapefile,time
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,distance_transform_edt,label,binary_closing
t0=time.time();L0,B1=-81.8,.4;W,H=4096,5760;PX=W/13.6;Z=np.load('Z.npy');O=np.load('agua.npy')
G=lambda a,s:gaussian_filter(a.astype(np.float32),s);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
r=shapefile.Reader('ne/ne_10m_admin_0_countries');f=[x[0] for x in r.fields[1:]]
im=Image.new('L',(W,H));dr=ImageDraw.Draw(im);T=Image.new('L',(W,H));dt=ImageDraw.Draw(T)
for s in r.iterShapes(): pass
for sr in r.iterShapeRecords():
    d=dict(zip(f,sr.record));b=sr.shape.bbox
    if b[2]<L0 or b[0]>-68 or b[3]<-19 or b[1]>1: continue
    P=sr.shape.points;k=list(sr.shape.parts)+[len(P)]
    for a,c in zip(k,k[1:]):
        q=[((x-L0)*PX,(B1-y)*PX) for x,y in P[a:c]];dt.polygon(q,fill=255)
        if d['ADM0_A3']=='PER': dr.polygon(q,fill=255)
peru=np.asarray(im)>127;tierra=np.asarray(T)>127
# la costa la decide el relieve de la NASA y el agua de satélite, cerca de la costa oficial
di=distance_transform_edt(tierra)-distance_transform_edt(~tierra);mar=~tierra
cerca=np.abs(di)<9;baja=(Z<=1.0)|(O>.5);lm,_=label(mar|(cerca&baja));mm=lm==np.bincount(lm[mar]).argmax()
mar=np.where(cerca,mm&(baja|(di<-5)),mar);tierra=~mar
# el Perú: su frontera de Natural Earth, y del lado del mar, la costa fina
lejosdepais=(np.asarray(T)>127)&~peru;dp=distance_transform_edt(~peru);dv=distance_transform_edt(~lejosdepais);peru=tierra&(peru|((dp<12)&(dp<dv)&(di<9)))
l,_=label(peru);n=np.bincount(l[peru]);peru=np.isin(l,np.nonzero(n>60)[0])&peru
sd=distance_transform_edt(peru)-distance_transform_edt(~peru)
sm=distance_transform_edt(tierra)-distance_transform_edt(~tierra)
print('frontera',round(time.time()-t0,1))
r=shapefile.Reader('ne/ne_10m_lakes');f=[x[0] for x in r.fields[1:]];im=Image.new('L',(W,H));dl=ImageDraw.Draw(im)
for sr in r.iterShapeRecords():
    if 'Titicaca' in str(sr.record): 
        P=sr.shape.points;k=list(sr.shape.parts)+[len(P)]
        for i,(a,c) in enumerate(zip(k,k[1:])): dl.polygon([((x-L0)*PX,(B1-y)*PX) for x,y in P[a:c]],fill=0 if i and len(k)>2 and c-a<200 else 255)
lago=np.asarray(im)>127;zona=distance_transform_edt(~lago)<14;co=int((-70+81.8)*PX);O=O.copy();O[:,co-4:co+5]=np.maximum(O[:,co-4:co-3],O[:,co+4:co+5]);lm,_=label(binary_closing((zona&(O>.45))|(lago&(O>.06)),iterations=2));k=np.bincount(lm[lago&(lm>0)]);lago=np.isin(lm,np.nonzero(k>900)[0][np.nonzero(k>900)[0]>0]);sl=distance_transform_edt(lago)-distance_transform_edt(~lago);print('Titicaca km²',int(lago.sum()/PX**2*111**2*np.cos(np.radians(16))))
R=json.load(open('rios.json'));E=2;rio=np.full((H//2,W//2),99.,np.float32);im=Image.new('L',(W*E,H*E));dr=ImageDraw.Draw(im)
for n,Ls in R.items():
    for w in Ls: dr.line([((x+.5)*E,(y+.5)*E) for y,x in w],fill=255,width=1)
dr_=distance_transform_edt(np.asarray(im)==0).astype(np.float32)/E;print('ríos',round(time.time()-t0,1))
z3=G(np.maximum(Z,0),1.2);tpi=z3-G(np.maximum(Z,0),26);nieve=ss(4960,5230,z3+np.clip(tpi-120,-260,420)*.55)*(Z>4700);print('nieve % del Perú',round((nieve[peru]>.5).mean()*100,2))
np.savez('masc.npz',sd=sd.astype(np.float32),sm=sm.astype(np.float32),sl=sl.astype(np.float32),rio=dr_[::1],nieve=nieve.astype(np.float32),peru=peru);print(time.time()-t0)
