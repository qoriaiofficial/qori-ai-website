"""Paso 2: piezas nuevas que siguen los renders: capa, borlas, mochila, manos de 4 dedos, plumas, asa, brújula, juntas y rostro."""
import numpy as np, trimesh, scipy.ndimage as nd
from geo import *; from vista import *
from trimesh.ray.ray_pyembree import RayMeshIntersector
Z=np.load('p1.npz');b=np.load('base2.npz');Vb,Fb=b['V'],b['F'];Pc={}
import scipy.sparse as sp
def suave(V,F,it=16):
    n=len(V);E=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]];A=sp.coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)).tocsr();A=((A+A.T)>0).astype(float);L=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    for i in range(it): V=V+.55*(L@V-V);V=V-.575*(L@V-V)
    return V
Vs=suave(Vb,Fb,10);TB=trimesh.Trimesh(Vs,Fb,process=False);RB=RayMeshIntersector(TB)
def pon(n,V,F,mat,h): Pc.setdefault(n,Pz()).add(V,fuera(np.asarray(V),np.asarray(F)),mat,h)
Lb={1:'L',-1:'R'}      # L = su izquierda (+x)
def eje_brazo(l): return np.array([l*.409,-.081,-.1825]),nz([l*.434,-.354,-.8285])
# ============ brazos y juntas
for l in (1,-1):
    k=Lb[l];c,u=eje_brazo(l)
    V,F,M=torno([(-.31,0),(-.30,.05),(-.28,.082),(-.25,.0925),(-.125,.0925),(-.112,.090),(-.106,.082),(-.106,0)],c,u,28,'crema');pon('brazo_'+k,V,F,M,'upperarm.'+k)
    V,F,M=bola(c-u*.092,.087,24,'oscuro',u,11);pon('codo_'+k,V,F,M,'codo.'+k)
    pf=[(-.070,0),(-.070,.080),(-.078,.088),(-.083,.098),(-.080,.106),(-.070,.1095),(-.03,.1090),(.0,.106),(.05,.1005),(.098,.0970),(.108,.0966),(.1085,.1005),(.114,.1055),(.122,.1070),(.131,.1060),(.139,.1015),(.143,.094),(.141,.078),(.130,.070),(.130,0)]
    V,F,M=torno(pf,c,u,36,['oscuro','oscuro']+['crema']*8+['oro']*7+['oscuro']*2);pon('guante_'+k,V,F,M,'forearm.'+k)
# ============ manos: 3 dedos + 1 pulgar
MANO={}
def dedo(n,p,d,ref,hs,L,k,pulgar=False):
    e=1.24 if not pulgar else 1.18;dz=nz(d)
    def pon(n,V,F,M,h): q=np.asarray(V)-p;a=(q@dz)[:,None]*dz;globals()['pon'](n,p+a+(q-a)*e,F,M,h)
    if not pulgar:
        r=.0268;V,F,M=bola(p,.0245,14,'oscuro',d,9);pon(n,V,F,M,hs[0])
        V,F,M=torno([(.004,0),(.004,.0215),(.0135,.0215),(.0135,.0265),(.0165,.0292),(.0310,.0292),(.0340,.0265),(.0340,.0258),(.0360,.0268),(.0590,.0266),(.0618,.0246),(.0622,.0180),(.0622,0)],p,d,14,['oscuro']*2+['oro']*5+['crema']*5);pon(n,V,F,M,hs[0])
        q=p+nz(d)*L[0];x,y,z=marco(d,ref)
        V,F,M=torno([(-.0272,0),(-.0272,.0085),(-.0255,.0105),(-.0158,.0105),(-.0158,.0182),(.0158,.0182),(.0158,.0105),(.0255,.0105),(.0272,.0085),(.0272,0)],q,x,10,['oro']*3+['bronce']*3+['oro']*3);pon(n,V,F,M,hs[1])
        s=L[0];V,F,M=torno([(s+.0030,0),(s+.0030,.0180),(s+.0034,.0242),(s+.0060,.0261),(s+.0282,.0257),(s+.0308,.0238),(s+.0312,.0170),(s+.0312,0)],p,d,14,'crema');pon(n,V,F,M,hs[1])
        q=p+nz(d)*L[1]
        V,F,M=torno([(-.0262,0),(-.0262,.0080),(-.0246,.0098),(-.0152,.0098),(-.0152,.0172),(.0152,.0172),(.0152,.0098),(.0246,.0098),(.0262,.0080),(.0262,0)],q,x,10,['oro']*3+['bronce']*3+['oro']*3);pon(n,V,F,M,hs[2])
        s=L[1];pf=[(s+.0030,0),(s+.0030,.0170),(s+.0034,.0232),(s+.0058,.0250),(s+.0240,.0246)]+[(s+.0240+.0225*np.sin(a),.0246*np.cos(a)) for a in np.radians((24,48,70))]+[(s+.0466,0)]
        V,F,M=torno(pf,p,d,14,'crema');pon(n,V,F,M,hs[2])
    else:
        V,F,M=bola(p,.0290,14,'oscuro',d,9);pon(n,V,F,M,hs[0])
        V,F,M=torno([(0,0),(0,.0245),(.0300,.0225),(.0330,.0180),(.0330,0)],p,d,16,'oscuro');pon(n,V,F,M,hs[0])
        x,y,z=marco(d,ref);q=p+nz(d)*L[0]
        V,F,M=bola(q,.0205,12,'bronce',d,7);pon(n,V,F,M,hs[1])
        s=L[0];V,F,M=torno([(s+.0040,0),(s+.0040,.0230),(s+.0065,.0285),(s+.0205,.0290),(s+.0235,.0262),(s+.0235,.0255),(s+.0255,.0266),(s+.0425,.0262),(s+.0452,.0242),(s+.0456,.0170),(s+.0456,0)],p,d,14,['oro']*5+['crema']*5);pon(n,V,F,M,hs[1])
        q=p+nz(d)*L[1]
        V,F,M=torno([(-.0268,0),(-.0268,.0085),(-.0252,.0104),(-.0158,.0104),(-.0158,.0184),(.0158,.0184),(.0158,.0104),(.0252,.0104),(.0268,.0085),(.0268,0)],q,x,10,['oro']*3+['bronce']*3+['oro']*3);pon(n,V,F,M,hs[2])
        s=L[1];pf=[(s+.0050,0),(s+.0050,.0170),(s+.0054,.0236),(s+.0080,.0254),(s+.0250,.0250)]+[(s+.0250+.0230*np.sin(a),.0250*np.cos(a)) for a in np.radians((22,44,64,80))]+[(s+.0481,0)]
        V,F,M=torno(pf,p,d,14,'crema');pon(n,V,F,M,hs[2])
for l in (1,-1):
    k=Lb[l];c,u=eje_brazo(l);w=c+u*.132;d=nz([l*.26,-.24,-.93]);N=nz(np.array([0,-1.,0])-d*(-d[1]));T=np.cross(d,N);T*=np.sign(T[0]*l);n='mano_'+k
    hu='hand.'+k;MANO[k]=dict(w=w,d=d,N=N,T=T);E=np.c_[T,-N,d]                    # columnas: pulgar, dorso, dedos
    at=lambda t,nn,s: w+T*t+N*nn+d*s
    V,F,M=bola(w-u*.012,.047,18,'oscuro',u,9);pon(n,V,F,M,hu)
    V,F,M=torno([(-.02,0),(-.02,.041),(.020,.041),(.024,.036),(.024,0)],w,d,18,'oscuro');pon(n,V,F,M,hu)
    V,F,M=rcaja((.150,.062,.104),.026,at(.000,.000,.068),E,3,'oscuro');pon(n,V,F,M,hu)
    for t,s,a,b_ in ((.034,.047,.063,.052),(-.033,.047,.063,.052),(.046,.094,.041,.032),(.000,.097,.041,.032),(-.046,.094,.041,.032)):
        V,F,M=rcaja((a,.016,b_),.0075,at(t,.0285,s),E,1,'goma');pon(n,V,F,M,hu)
    V,F,M=rcaja((.128,.034,.086),.013,at(-.002,-.0295,.062),E,3,'crema');pon(n,V,F,M,hu)      # placa del dorso
    ds=lambda ang: nz(d*np.cos(np.radians(ang))+T*np.sin(np.radians(ang)))
    J={}
    for q,(t,s,ang) in dict(index=(.0560,.102,37),middle=(.0010,.116,5),ring=(-.0550,.104,-21)).items():
        p=at(t,0,s);L=(.0655,.1000);dedo(n,p,ds(ang),N,[f'{q}{i}.{k}' for i in (1,2,3)],L,k);J[q]=[p]+[p+ds(ang)*x for x in L]+[p+ds(ang)*.147]
    p=at(.061,-.010,.036);dt=nz(T*.99-d*.10+N*.22);L=(.0360,.0865);dedo(n,p,dt,N,[f'thumb{i}.{k}' for i in (1,2,3)],L,k,True);J['thumb']=[p]+[p+dt*x for x in L]+[p+dt*.135]
    MANO[k]['J']=J
# ============ cuello, rodillas, caderas
V,F,M=torno([(.05,0),(.05,.105),(.17,.105),(.20,.112),(.215,.105),(.25,.105),(.25,0)],(0,-.01,0),(0,0,1),28,'oscuro');pon('cuello',V,F,M,'neck')
mu,mf=Z['musloI_V'],Z['musloI_F'];TM=trimesh.Trimesh(mu,mf,process=False);RM=RayMeshIntersector(TM)
q=mu[(mu[:,2]<-.50)&(mu[:,2]>-.55)];ax_=np.array([.160,-.088]);nth,nzm=44,22;th=np.arange(nth)/nth*2*np.pi;dirs=np.c_[np.cos(th),np.sin(th),0*th]
zr=np.minimum(-.472+1.37*(ax_[0]+.118*np.cos(th)-.036),-.318);zr=nd.gaussian_filter1d(zr,1.2,mode='wrap')          # borde de arriba, inclinado hacia la ingle
zg=np.linspace(-.628,-.318,60);RR=np.full((nth,60),np.nan)
for j_,z_ in enumerate(zg):
    o=np.c_[np.full(nth,ax_[0]),np.full(nth,ax_[1]),np.full(nth,z_)]+dirs*.3;loc,ri,_=RM.intersects_location(o,-dirs,multiple_hits=False);RR[ri,j_]=np.linalg.norm(loc[:,:2]-ax_,axis=1)
fre=np.abs((np.degrees(th)+90+180)%360-180);TH,ZG=np.meshgrid(fre,zg,indexing='ij');RR[(TH<44)&(ZG<-.545)]=np.nan;RR[(RR<.085)|(RR>.135)]=np.nan
RR[ZG>zr[:,None]+.004]=np.nan;m=np.isfinite(RR);w=nd.gaussian_filter(m*1.,(1.5,2.5),mode=('wrap','nearest'));w2=nd.gaussian_filter(m*1.,(5,8),mode=('wrap','nearest'))
Rf=nd.gaussian_filter(np.where(m,RR,0),(1.5,2.5),mode=('wrap','nearest'))/np.maximum(w,1e-4);Rg=nd.gaussian_filter(np.where(m,RR,0),(5,8),mode=('wrap','nearest'))/np.maximum(w2,1e-4);RR=np.where(w>.35,Rf,Rg)
def muslo(l):
    V=[];M=[];prof=[(0,-.018,'x'),(0,0,'crema')]
    fil=[]                                     # filas: (altura relativa t, desvío radial, desvío z)
    fil.append((0,-.026,.010));fil.append((0,-.006,-.001));fil.append((0,.001,.004))
    for t_ in np.linspace(.05,.93,nzm): fil.append((t_,0,0))
    fil+=[(.955,.004,0),(1,.0055,-.004),(1,.0035,.003),(1,-.006,.005),(1,-.020,.002),(1,-.030,-.030)]
    for t_,dr,dz in fil:
        for i_ in range(nth):
            z_=-.628+(zr[i_]+.628)*t_;R_=np.interp(z_,zg,RR[i_]);V.append((l*(ax_[0]+np.cos(th[i_])*(R_+dr)),ax_[1]+np.sin(th[i_])*(R_+dr),z_+dz))
    n=len(fil);F=[];mt=['oscuro']+['crema']*(nzm+1)+['crema']+['oro']*3+['oscuro']*1
    mt=mt+['oscuro']*(n-1-len(mt))
    for a_ in range(n-1):
        for i_ in range(nth): k_=(i_+1)%nth;A,B,C_,D_=a_*nth+i_,a_*nth+k_,(a_+1)*nth+k_,(a_+1)*nth+i_;F+=[(A,B,C_),(A,C_,D_)];M+=[mt[a_]]*2
    for fila,s0 in ((0,-1),(n-1,1)):
        c_=len(V);V.append(tuple(np.mean(V[fila*nth:(fila+1)*nth],0)))
        for i_ in range(nth): k_=(i_+1)%nth;F.append((c_,fila*nth+i_,fila*nth+k_) if s0>0 else (c_,fila*nth+k_,fila*nth+i_));M.append('oscuro')
    return np.array(V),np.array(F),M
for l in (1,-1):
    k=Lb[l];V,F,M=muslo(l);pon('muslo_'+k,V,F,M,'thigh.'+k)
    V,F,M=bola((l*.160,-.086,-.385),.092,22,'oscuro',(0,0,1),11);pon('cadera_'+k,V,F,M,'pelvis')
    V,F,M=bola((l*.176,-.080,-.640),.097,22,'oscuro',(1,0,0),11);pon('junta_rod_'+k,V,F,M,'rodilla.'+k)
    V,F,M=rcaja((.122,.066,.112),.030,(l*.177,-.178,-.620),np.c_[(1,0,0),nz((0,1,-.10)),nz((0,.10,1))],4,'oro');pon('rodillera_'+k,V,F,M,'rodilla.'+k)
# borde limpio de las botas, siguiendo su propio contorno
bv,bf=Z['botaI_V'],Z['botaI_F'];RBo=RayMeshIntersector(trimesh.Trimesh(bv,bf,process=False));nr_=48;tb_=np.arange(nr_)/nr_*2*np.pi;db=np.c_[np.cos(tb_),np.sin(tb_),0*tb_]
def contorno(z_):
    r_=np.full(nr_,np.nan);o=np.array([.187,-.070,z_])+db*.4;loc,ri,_=RBo.intersects_location(o,-db,multiple_hits=False);r_[ri]=np.hypot(loc[:,0]-.187,loc[:,1]+.070);return nd.gaussian_filter1d(nd.median_filter(r_,5,mode='wrap'),1.2,mode='wrap')
r1=contorno(-.700);r2=contorno(-.735);dr=np.clip((r1-r2)/.035,-.25,.25)
for l in (1,-1):
    k=Lb[l];pf=[(-.7110,-.0090,0),(-.7085,.0030,1),(-.7010,.0046,1),(-.6800,.0036,1),(-.6690,-.0012,1),(-.6655,-.0085,1),(-.6660,-.0155,1),(-.6700,-.0200,1),(-.6850,-.0225,1),(-.7110,-.0235,1)];V=[];F=[];M=[]
    for z_,e,_ in pf: rr_=r1+dr*np.clip(z_+.700,0,.03)+e;V+=[(l*(.187+np.cos(t_)*q),-.070+np.sin(t_)*q,z_) for t_,q in zip(tb_,rr_)]
    n_=len(pf);mt=['crema']*6+['oscuro']*3
    for a_ in range(n_-1):
        for i_ in range(nr_): k_=(i_+1)%nr_;F+=[(a_*nr_+i_,a_*nr_+k_,(a_+1)*nr_+k_),(a_*nr_+i_,(a_+1)*nr_+k_,(a_+1)*nr_+i_)];M+=[mt[a_]]*2
    for fila,s0 in ((0,-1),(n_-1,1)):
        c_=len(V);V.append(tuple(np.mean(V[fila*nr_:(fila+1)*nr_],0)))
        for i_ in range(nr_): k_=(i_+1)%nr_;F.append((c_,fila*nr_+i_,fila*nr_+k_) if s0>0 else (c_,fila*nr_+k_,fila*nr_+i_));M.append('oscuro')
    pon('caña_'+k,V,F,M,'shin.'+k)
# ============ capa: rejilla cerrada alrededor del cuerpo
nf,nt=128,36;ph=np.arange(nf)/nf*2*np.pi;t=np.linspace(0,1,nt);PH,TT=np.meshgrid(ph,t,indexing='ij');ab=np.degrees(np.where(ph>np.pi,2*np.pi-ph,ph))
hem=np.interp(ab,[0,12,28,45,60,75,88,97,105,113,124,140,160,180],[.030,.018,-.014,-.053,-.088,-.114,-.126,-.150,-.225,-.305,-.355,-.382,-.396,-.402]);hem=nd.gaussian_filter1d(hem,1.6,mode='wrap')
z0=np.interp(ab,[0,20,60,180],[.206,.218,.226,.228]);z0=nd.gaussian_filter1d(z0,3,mode='wrap')
zz=z0[:,None]+(hem-z0)[:,None]*TT
zk=[-.45,-.40,-.30,-.20,-.13,-.05,.03,.10,.16,.19,.215,.23]
aw=np.interp(zz,zk,[.385,.385,.400,.445,.505,.468,.412,.368,.325,.285,.235,.20]);bf=np.interp(zz,zk,[.24]*7+[.255,.245,.225,.200,.18]);bb=np.interp(zz,zk,[.262,.258,.240,.222,.212,.205,.200,.196,.190,.182,.165,.14])
s,c=np.sin(PH),np.cos(PH);ex=2.15;bq=np.where(c>0,bf,bb);rho=(np.abs(s/aw)**ex+np.abs(c/bq)**ex)**(-1/ex);cy=np.array([0,-.02,0]);S=np.stack([s*rho,-c*rho,zz],-1)+cy
def nor(S):
    du=np.roll(S,-1,0)-np.roll(S,1,0);dv=np.gradient(S,axis=1);n=np.cross(dv,du);n/=np.linalg.norm(n,axis=-1,keepdims=True);o=S-np.array([0,-.02,-.25]);return n*np.sign((n*o).sum(-1,keepdims=True))
N=nor(S);o=(S+N*.16).reshape(-1,3);loc,ri,ti=RB.intersects_location(o,-N.reshape(-1,3),multiple_hits=False);dd=np.full(len(o),np.nan);dd[ri]=.16-np.linalg.norm(loc-o[ri],axis=1)
dd=dd.reshape(nf,nt);dd[np.abs(np.nan_to_num(dd,nan=9))>.10]=np.nan
m=np.isfinite(dd);w=nd.gaussian_filter(m.astype(float),(1.2,.8),mode=('wrap','nearest'));ds_=nd.gaussian_filter(np.where(m,dd,0),(1.2,.8),mode=('wrap','nearest'))/np.maximum(w,1e-3);fino=np.where(m,dd,ds_)
fr=1-np.clip((np.abs(ab)[:,None]-82)/22,0,1);fr=fr*fr*(3-2*fr);fr=fr*np.where(TT>.93,1-(TT-.93)/.14,1)*np.clip((TT-.03)/.16,0,1)**.7
crudo=nd.gaussian_filter(fino,(.7,.5),mode=('wrap','nearest'));k_=int(.86*nt);fino[:,k_:]=fino[:,k_:k_+1];fino=nd.median_filter(np.pad(fino,((4,4),(0,0)),mode='wrap'),(5,3),mode='nearest')[4:-4];fino=nd.gaussian_filter(fino,(1.1,.9),mode=('wrap','nearest'));mz=np.clip((TT-.45)/.25,0,1);fino=crudo*(1-mz)+fino*mz;print('capa: ajuste medio al modelo (frente)',np.nanmean(np.abs(dd[(fr>.9)])).round(4))
esp_=np.clip((np.abs(ab)[:,None]-92)/20,0,1)
pl=TT**1.25*(.013*np.sin(11*PH+.6)+.008*np.sin(19*PH+2.1)+.005*np.sin(29*PH+.3))*esp_+.010*np.exp(-((zz-.165)/.018)**2)*esp_+.006*np.exp(-((zz-.122)/.014)**2)*esp_*np.sin(3*PH+1)
D=np.clip(fino,-.05,.06)*fr+pl;S2=S+N*D[...,None];S2=np.stack([nd.gaussian_filter(S2[...,i],(.55,.55),mode=('wrap','nearest')) for i in range(3)],-1)
for l in (1,-1):       # la tela pasa por fuera de los brazos
    c_,u_=eje_brazo(l);rel=S2-c_;sa=rel@u_;rad=rel-sa[...,None]*u_;rr=np.linalg.norm(rad,axis=-1);lim=np.interp(sa,[-.34,-.28,-.12,-.08,.03,.06],[.05,.112,.114,.124,.124,.05]);ex_=np.maximum(lim-rr,0)*(sa<.055)*(np.sign(rad@np.array([l*1.,0,.55]))>0);ex_=nd.gaussian_filter(ex_,(1.0,.6),mode=('wrap','nearest'))*1.15;S2=S2+rad/np.maximum(rr,1e-6)[...,None]*ex_[...,None]
S2=np.stack([nd.gaussian_filter(S2[...,i],(.5,.5),mode=('wrap','nearest')) for i in range(3)],-1)
N2=nor(S2);In=S2-N2*np.interp(TT,[0,.06,.94,1],[.010,.013,.012,.007])[...,None]
idx=np.arange(nf*nt).reshape(nf,nt);nx=np.roll(idx,-1,0);quad=lambda a,b_,c_,d_:np.r_[np.c_[a.ravel(),b_.ravel(),c_.ravel()],np.c_[a.ravel(),c_.ravel(),d_.ravel()]]
fo=quad(idx[:,:-1],idx[:,1:],nx[:,1:],nx[:,:-1]);fi=fo[:,::-1]+nf*nt;bh=quad(idx[:,-1],idx[:,-1]+nf*nt,nx[:,-1]+nf*nt,nx[:,-1]);bt_=quad(idx[:,0]+nf*nt,idx[:,0],nx[:,0],nx[:,0]+nf*nt)
VC=np.r_[S2.reshape(-1,3),In.reshape(-1,3)];FC=np.r_[fo,fi,bh,bt_];MC=['tela']*len(fo)+['forro']*len(fi)+['fleco']*len(bh)+['tela']*len(bt_);pon('capa',VC,FC,MC,'capa')
np.savez('capa.npz',S=S2,In=In,PH=PH,TT=TT,ab=ab,hem=hem)
# borlas en el borde de atrás
ho=S2[:,-1]*.5+In[:,-1]*.5;at_=np.nonzero(ab>108)[0];L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ho[at_],axis=0),axis=1))];nb=17;BO=[]
for i,sv in enumerate(np.linspace(.012,L_[-1]-.012,nb)):
    p=np.array([np.interp(sv,L_,ho[at_][:,j]) for j in range(3)]);BO.append(p);a=.0178+.0014*np.sin(i*2.3);lg=.074+.006*np.sin(i*1.7)
    V,F,M=torno([(-.014,0),(-.012,.009),(-.002,.0125),(.008,.0130),(.0115,.0098),(.016,.0108),(.029,a*.92),(.048,a*1.06),(lg,a*1.16),(lg+.003,a*.9),(lg-.002,0)],p,(0,0,-1),9,['borla']*10);pon('borlas',V,F,M,'capa')
# broche
V,F,M=torno([(-.02,0),(-.02,.046),(.004,.050),(.013,.0505),(.019,.046),(.020,.040),(.015,.036),(.0145,.034),(.018,.018),(.0195,0)],(0,-.278,.0855),nz((0,-1,.10)),28,['oro']*6+['turquesa']*3);pon('broche',V,F,M,'chest')
# ============ mochila
c0=np.array([0,.236,-.026]);X=np.eye(3);h='mochila'
def cj(tam,r,c,mat,n=1,e=X): V,F,M=rcaja(tam,r,np.asarray(c,float),e,n,mat);pon('mochila',V,F,M,h)
cj((.336,.186,.412),.060,c0-[0,.012,0],'cuero',4)
cj((.286,.030,.352),.014,c0+[0,.083,0],'cuero',3)
for sx in (-1,1):
    cj((.026,.016,.262),.0075,c0+[sx*.104,.103,.018],'oro');cj((.036,.018,.030),.008,c0+[sx*.098,.104,.146],'oro');cj((.030,.018,.026),.008,c0+[sx*.104,.104,-.112],'oro')
    V,F,M=torno([(-.01,0),(-.01,.017),(.006,.017),(.010,.013),(.011,0)],c0+[sx*.106,.098,-.150],(0,1,0),14,'oro');pon('mochila',V,F,M,h)
    for z in (.088,-.080): cj((.030,.052,.066),.009,c0+[sx*.170,.040,z],'oro');cj((.018,.030,.040),.007,c0+[sx*.184,.046,z],'cuero')
    cj((.030,.060,.230),.012,c0+[sx*.166,-.030,.0],'cuero2');cj((.024,.050,.060),.010,c0+[sx*.176,-.036,.118],'oro')
cj((.214,.010,.010),.004,c0+[0,.099,-.150],'oro')
cj((.120,.018,.044),.008,c0+[0,.100,-.098],'oro',3);
for sx in (-1,1): cj((.048,.012,.024),.005,c0+[sx*.0265,.107,-.098],'lampara')
cj((.092,.040,.034),.010,c0+[0,.070,-.196],'oro')
cj((.250,.120,.050),.022,c0+[0,-.004,.196],'cuero2',3);cj((.150,.050,.030),.012,c0+[0,.060,.196],'oro',3)
P_=[c0+np.array([.078*np.cos(a),.034+.018*np.sin(a),.212+.046*np.sin(a)]) for a in np.linspace(0,np.pi,15)];V,F,M=cinta(P_,.024,.018,(0,1,0),'cuero2');pon('mochila',V,F,M,h)
hexa=lambda R,z=0: [c0+np.array([R*np.sin(a),.0995,.036+R*np.cos(a)]) for a in np.arange(7)/6*2*np.pi]
for R_,g_ in ((.056,.0085),(.034,.0075)):
    q=hexa(R_)
    for i in range(6): V,F,M=cinta([q[i]+(q[i+1]-q[i])*x for x in (-.03,.5,1.03)],g_,.012,(0,1,0),'oro');pon('mochila',V,F,M,h)
V,F,M=torno([(0,0),(0,.012),(.006,.011),(.009,0)],c0+[0,.098,.036],(0,1,0),6,'oro');pon('mochila',V,F,M,h)
for z_ in (.104,-.032): V,F,M=torno([(0,0),(0,.0075),(.006,.0065),(.009,0)],c0+[0,.098,z_],(0,1,0),10,'oro');pon('mochila',V,F,M,h)
# ============ asa del casco (una sola, en su lado derecho, como en los renders)
from scipy.interpolate import CubicSpline
q=np.array([(-.290,.150,.578),(-.300,.120,.636),(-.256,.066,.704),(-.182,.010,.752),(-.106,-.030,.760),(-.066,-.048,.742)]);cs=CubicSpline(np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))],q);u_=np.linspace(0,cs.x[-1],26);P_=cs(u_)
V,F,M=cinta(P_,np.interp(u_/cs.x[-1],[0,.12,.8,1],[.060,.068,.070,.076]),.030,lambda s:np.array([-1+s*.9,.0,.25+s*.9]),'oro',.45);pon('asa',V,F,M,'head')
V,F,M=rcaja((.050,.074,.066),.016,(-.284,.156,.562),np.c_[nz((.90,.0,.43)),(0,1,0),nz((-.43,0,.90))],3,'oro');pon('asa',V,F,M,'head')
# pomo dorado que sujeta las plumas
V,F,M=rcaja((.070,.060,.052),.014,(0,-.088,.768),None,3,'oro');pon('asa',V,F,M,'head')
# ============ plumas: 5, base y punta medidas en los renders
PL=dict(roja1=((-.032,-.052,.748),(-.215,.120,.925),.096),amarilla=((.0,-.062,.752),(.010,.020,.985),.112),azul=((.030,-.052,.750),(.225,.050,.925),.098),verde=((.050,-.045,.742),(.335,.075,.800),.094),roja2=((.062,-.040,.728),(.360,.085,.655),.080))
PLU={}
for i,(k,(a,b_,an)) in enumerate(PL.items()):
    a=np.array(a);b_=np.array(b_);d=b_-a;L=np.linalg.norm(d);d/=L;gi=np.array(dict(roja1=(-.62,-.78,.15),amarilla=(-.12,-1,.05),azul=(.42,-.9,.1),verde=(.25,-.85,.45),roja2=(.45,-.75,.45))[k]);n=nz(gi-d*(gi@d));x=np.cross(d,n);nu,nv=15,7;V=[];uv=[]
    for i_ in range(nu):
        s_=1-(1-i_/(nu-1))**1.25;ww=an/2*(np.sqrt(max(0,1-((s_-.58)/.42)**2)) if s_>.58 else .16+.84*np.sin(np.pi/2*s_/.58)**1.15)
        for j in range(nv):
            v_=(j/(nv-1)*2-1);p=a+d*L*s_+n*(.030*np.sin(np.pi*s_)*-1+.020*s_**2)+x*v_*ww+n*(-.012*v_**2*np.sin(np.pi*min(1,s_*1.02)));V.append(p);uv.append((s_,v_))
    V=np.array(V);g=lambda i_,j:i_*nv+j;F=[]
    for i_ in range(nu-1):
        for j in range(nv-1): F+=[(g(i_,j),g(i_+1,j),g(i_+1,j+1)),(g(i_,j),g(i_+1,j+1),g(i_,j+1))]
    F=np.array(F);NN=nor_v(V,F);s1=np.sign((NN@n).mean());uv=np.array(uv);gr=(.0045*(1-uv[:,1]**2)+.0008)*(1-uv[:,0]**6*.8);Vt=np.r_[V+n*gr[:,None],V-n*gr[:,None]];o_=len(V);F1=F if s1>0 else F[:,::-1]
    br=[g(i_,0) for i_ in range(nu)]+[g(nu-1,j) for j in range(1,nv)]+[g(i_,nv-1) for i_ in range(nu-2,-1,-1)]+[g(0,j) for j in range(nv-2,0,-1)];br=np.array(br);bn=np.roll(br,-1);FB=np.r_[np.c_[br,bn,bn+o_],np.c_[br,bn+o_,br+o_]]
    pon('pluma_'+k,Vt,np.r_[F1,F1[:,::-1]+o_,FB],'pluma_'+k,'pluma%d'%(i+1));PLU[k]=dict(a=a,d=d,L=L,x=x,n=n,an=an)
# ============ brújula y cadena
cb=np.array([-.223,-.268,-.471]);nb_=nz((-.175,-.983,.051));tb=nz(np.array([0,0,1.])-nb_*nb_[2])
V,F,M=torno([(-.034,0),(-.034,.072),(-.028,.084),(-.012,.0925),(.010,.0925),(.022,.0880),(.027,.0800),(.0265,.0720),(.019,.0670),(.0165,.0660),(.0175,.030),(.0190,.0290),(.0225,.0260),(.0235,.0),],cb,nb_,40,['oro']*9+['azulb']*1+['oro']*3,ref=tb);pon('brujula',V,F,M,'brujula')
xb=np.cross(tb,nb_)
for a in np.radians((0,90,180,270)): e=xb*np.sin(a)+tb*np.cos(a);V,F,M=rcaja((.022,.030,.014),.004,cb+e*.093,np.c_[np.cross(e,nb_),nb_,e],1,'oro');pon('brujula',V,F,M,'brujula')
top=cb+tb*.093
V,F,M=aro(top+tb*.022,nb_,.0235,.0085,22,8,'oro',ref=tb);pon('brujula',V,F,M,'brujula')
V,F,M=aro(top+tb*.056,xb,.0165,.0068,18,8,'oro',(1,1.25),ref=tb);pon('brujula',V,F,M,'cadena2')
V,F,M=aro(top+tb*.094,nb_,.0255,.0090,22,8,'oro',(1,1.1),ref=tb);pon('brujula',V,F,M,'cadena1')
np.savez('p2.npz',**{k+'_V':p.V for k,p in Pc.items()},**{k+'_F':p.F for k,p in Pc.items()},**{k+'_M':np.array(p.M) for k,p in Pc.items()},**{k+'_H':np.array(p.H) for k,p in Pc.items()})
import pickle;pickle.dump(dict(MANO=MANO,PLU=PLU,BO=np.array(BO),cb=cb,top=top,tb=tb,nb=nb_,c0=c0),open('p2.pkl','wb'))
COL=dict(oro=(.85,.62,.2),bronce=(.45,.3,.15),crema=(.93,.87,.78),oscuro=(.22,.21,.2),goma=(.33,.32,.31),tela=(.7,.22,.12),forro=(.35,.12,.08),fleco=(.6,.1,.08),borla=(.7,.12,.1),cuero=(.45,.33,.24),cuero2=(.38,.27,.18),lampara=(1,.8,.2),turquesa=(.1,.45,.5),azulb=(.08,.3,.42),pluma_roja1=(.8,.15,.12),pluma_roja2=(.8,.15,.12),pluma_amarilla=(.95,.7,.15),pluma_azul=(.1,.4,.7),pluma_verde=(.35,.65,.12))
def todo():
    vs,fs,cs_,n=[],[],[],0
    for k,p in Pc.items(): vs.append(p.V);fs.append(p.F+n);n+=len(p.V);cs_+=[COL[m_] for m_ in p.M]
    for k in ('casco','botaI','botaD','torso_bruto','bolsa'): v,f=Z[k+'_V'],Z[k+'_F'];vs.append(v);fs.append(f+n);n+=len(v);cs_+=[(.93,.88,.8)]*len(f)
    return np.vstack(vs),np.vstack(fs),np.array(cs_)
if __name__=='__main__':
    print({k:len(p.F) for k,p in Pc.items()},sum(len(p.F) for p in Pc.values()))
    V,F,C=todo();COL['x']=(1,0,1);hoja('v/p2.png',[pinta(V,F,cara=C,az=a,el=e,esc=400,w=560,h=840) for a,e in ((0,0),(-28,0),(-90,0),(180,0),(35,8))],5)
    ims=[]
    for k,az in (('R',0),('R',180),('R',-70),('L',20)): m_=MANO[k];ims.append(pinta(V,F,cara=C,az=az,el=5,c=m_['w']+m_['d']*.08,esc=1700,w=560,h=560))
    hoja('v/p2h.png',ims,4)
