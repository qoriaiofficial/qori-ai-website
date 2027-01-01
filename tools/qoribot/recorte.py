"""Recorte de los renders de QoriBot: solo hace transparente el gris liso del fondo.
El interior del personaje queda idéntico, píxel por píxel. En el contorno (unos 3 px) y en las rendijas
entre plumas, borlas y dedos, un cálculo de transparencia separa el personaje del gris.
Uso:  python recorte.py <carpeta con 1.webp 2.png 3.webp 4.webp> <salida>"""
import sys, numpy as np, warnings; warnings.filterwarnings('ignore')
from PIL import Image
from scipy.ndimage import label, distance_transform_edt, binary_dilation
from pymatting import estimate_alpha_cf, estimate_foreground_ml
D,O=sys.argv[1]+'/',sys.argv[2]+'/'      # carpeta con los 4 renders originales, carpeta de salida
V={'frente':('4.webp',518,947),'tres-cuartos':('1.webp',516,947),'lado':('2.png',560,937),'espalda':('3.webp',511,947)}
# rendijas donde el gris queda encerrado entre colores vivos (x0,y0,x1,y1)
R={'frente':[(462,118,650,205),(322,630,382,700),(482,688,552,728),(622,615,700,700),(258,655,335,690),(690,655,770,690)],
   'tres-cuartos':[(440,118,610,215),(355,655,402,715),(488,675,530,728),(622,580,662,680),(285,650,350,690),(680,645,745,690)],
   'lado':[(495,85,592,200),(380,640,492,700),(455,380,500,420)],
   'espalda':[(425,118,600,200),(340,600,690,722),(255,655,325,690),(695,655,770,690),(340,530,385,650),(640,530,690,650)]}
W,H=620,886; cruz=np.ones((3,3),bool)
for n,(f,cx,pie) in V.items():
    I=np.asarray(Image.open(D+f).convert('RGB')).astype(np.float64);B=np.median(I[:30].reshape(-1,3),0)
    d=np.abs(I-B).max(-1);cr=I.max(-1)-I.min(-1);lum=I.mean(-1)
    L,k=label(d<=5);borde=set(np.unique(np.r_[L[0],L[-1],L[:,0],L[:,-1]]))-{0};sz=np.bincount(L.ravel())
    fondo=np.isin(L,[i for i in range(1,k+1) if i in borde or sz[i]>=14])
    zona=np.zeros(d.shape,bool)
    for x0,y0,x1,y1 in R[n]: zona[y0:y1,x0:x1]=True
    orla=(cr<=9)&(lum>B.mean()-10)
    for _ in range(4): fondo|=binary_dilation(fondo,cruz)&orla
    claro=zona&(cr<=20)&(lum>B.mean()-22)&(~fondo);L,k=label(claro);sz=np.bincount(L.ravel());sz[0]=0;fondo|=claro&(sz[L]>=2)
    L,k=label(~fondo,cruz);sz=np.bincount(L.ravel());sz[0]=0;fondo|=(~fondo)&(sz[L]<400)
    dist=distance_transform_edt(~fondo)
    duda=(~fondo)&((dist<=2.9)|(zona&(cr<=44)&(lum>120)&(dist<=9)))
    if n=='lado':                                            # resplandor de la piedra del pecho sobre el gris: queda como brillo semitransparente
        g=np.zeros(d.shape,bool);g[440:575,634:676]=True;duda|=g&(~fondo)&(lum>188)&(cr<130)&(dist<=12)
    tri=np.where(fondo,0.,1.);tri[duda]=.5
    a=estimate_alpha_cf(I/255,tri,laplacian_kwargs={'epsilon':1e-5});a=np.clip((a-.05)/.90,0,1);a[tri==1]=1;a[fondo]=0
    # restos sueltos semitransparentes lejos del cuerpo
    L,k=label(a>.06,cruz);sz=np.bincount(L.ravel());sz[0]=0;a[(a>0)&(sz[L]<400)]=0
    F=estimate_foreground_ml(I/255,a)*255
    C=np.where((a>=1)[...,None],I,np.clip(F,0,255));out=np.dstack([np.round(C),np.round(a*255)]).astype('u1')
    igual=(out[...,:3][tri==1]==I[tri==1].astype('u1')).all()
    ys,xs=np.nonzero(out[...,3]>8);x0,y0=cx-W//2,pie+3-H
    assert xs.min()>x0+1 and xs.max()<x0+W-2 and ys.min()>y0+1
    Image.fromarray(out,'RGBA').crop((x0,y0,x0+W,y0+H)).save(O+n+'.png')
    print(n,'figura',xs.max()-xs.min()+1,'x',ys.max()-ys.min()+1,'| márgenes',xs.min()-x0,x0+W-1-xs.max(),ys.min()-y0,y0+H-1-ys.max(),'| interior idéntico',bool(igual),f'| {(tri==1).sum()/(a>.03).sum():.1%} sin tocar')
