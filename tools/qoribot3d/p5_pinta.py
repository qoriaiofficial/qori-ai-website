"""Paso 5: pinta el atlas. Detalles tomados de los renders de Prime (placas, gema, brújula, iconos, plumas, tejido de la capa) y placas crema con sus grietas doradas."""
import numpy as np,pickle,cv2,time,sys,numba as nb,scipy.ndimage as nd
from calcos import I as REN
from geo import nz
from modelo import *
from scipy.interpolate import CubicSpline
T=2048;O=pickle.load(open('p4.pkl','rb'));P2=pickle.load(open('p2.pkl','rb'));tx=np.load('texel.npz');tid,bar=tx['t'],tx['b'].astype(float)
ks=list(O);VV=np.vstack([O[k]['V'] for k in ks]);off=np.r_[0,np.cumsum([len(O[k]['V']) for k in ks])];FF=np.vstack([O[k]['F']+off[i] for i,k in enumerate(ks)]);MM=np.concatenate([O[k]['M'] for k in ks]);PP=np.concatenate([[i]*len(O[k]['F']) for i,k in enumerate(ks)])
# normales suaves por posición (para los cortes de UV)
key=np.unique(np.round(VV,5),axis=0,return_inverse=True)[1].ravel();n_=np.cross(VV[FF[:,1]]-VV[FF[:,0]],VV[FF[:,2]]-VV[FF[:,0]]);NK=np.zeros((key.max()+1,3))
for i in range(3): np.add.at(NK,key[FF[:,i]],n_)
NV=NK/np.maximum(np.linalg.norm(NK,axis=1,keepdims=True),1e-12);NV=NV[key]
ok=tid>=0;f=tid[ok];b=bar[ok][:,:,None];P=(VV[FF[f]]*b).sum(1);N=(NV[FF[f]]*b).sum(1);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);part=PP[f];mat=MM[f];n=len(P);x,y,z=P.T;h=-y
col=np.zeros((n,3));met=np.zeros(n);rug=np.full(n,.6);emi=np.zeros((n,3))
S=lambda *c:np.array(c,float)/255
C=dict(crema=S(231,212,188),oro=S(212,150,48),oro2=S(140,90,28),bronce=S(176,124,58),oscuro=S(70,66,61),goma=S(92,88,82),cuero=S(120,90,62),cuero2=S(96,70,48),turq=S(38,98,104),negro=S(13,14,17),rojo=S(150,32,24),forro=S(92,34,24),cian=S(40,235,250))
@nb.njit(cache=True,parallel=True)
def _rn(P,s):
    o=np.empty(P.shape[0])
    for q in nb.prange(P.shape[0]):
        v=0.
        X=np.floor(P[q]);fr=P[q]-X;w=fr*fr*(3-2*fr)
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    k=(int(X[0])+a)*374761393+(int(X[1])+b)*668265263+(int(X[2])+c)*1274126177+s*982451653;k=(k^(k>>13))*1274126177;k=k^(k>>16);r=(k&0xffff)/65535.
                    v+=r*(w[0] if a else 1-w[0])*(w[1] if b else 1-w[1])*(w[2] if c else 1-w[2])
        o[q]=v
    return o
def rn(Q,s=0): Q=np.asarray(Q,float);Q=np.c_[Q,np.zeros((len(Q),3-Q.shape[1]))] if Q.shape[1]<3 else Q;return _rn(Q+1000.,s)
def hs(a,b,s=0): k=(np.asarray(a,np.int64)*374761393+np.asarray(b,np.int64)*668265263+s*982451653);k=(k^(k>>13))*1274126177;return ((k^(k>>16))&0xffff)/65535.
def ss(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def pon(m,c,a=None,me=None,ru=None):
    """mezcla color c en los texeles m con opacidad a"""
    ix=np.nonzero(m)[0] if m.dtype==bool else m
    if len(ix)==0: return
    a=np.ones(len(ix)) if a is None else np.broadcast_to(a,len(ix));A=a[:,None];col[ix]=col[ix]*(1-A)+np.asarray(c)*A
    if me is not None: met[ix]=met[ix]*(1-a)+me*a
    if ru is not None: rug[ix]=rug[ix]*(1-a)+ru*a
def grietas(ix,u,v,cu,cv,s,fuerza=.95,fino=.0017):
    """juntas de placas: hiladas irregulares, líneas que se cortan, motas doradas"""
    p3=P[ix];wo=(rn(p3*14,s)-.5)*.018;wo2=(rn(p3*14,s+7)-.5)*.018;fi=(rn(p3*60,s+3)-.5)*.0032;U=u+wo+fi;W=v+wo2+fi
    r=np.floor(W/cv);dv=np.minimum(W-r*cv,(r+1)*cv-W);U2=U/cu+hs(r,0,s)*1.7;cc=np.floor(U2);du=np.minimum(U2-cc,cc+1-U2)*cu;lu=np.where(U2-cc<.5,cc,cc+1)
    lv=np.where(W/cv-r<.5,r,r+1);va=(hs(lu,r,s+1)>.34)&(rn(p3*np.array([9,9,9.]),s+11)>.40);vb=(hs(np.floor(U/cu*1.0),lv,s+2)>.40)&(rn(p3*9,s+12)>.42)
    d=np.minimum(np.where(va,du,9),np.where(vb,dv,9));gr=fino*(.7+.9*rn(p3*30,s+5));a=1-ss(gr*.55,gr*1.25,d);sombra=(1-ss(gr,gr*4.5,d))*.20;pon(ix,S(150,108,66),sombra*fuerza);or_=rn(p3*26,s+6);co=np.where((or_>.50)[:,None],S(196,140,54),S(112,78,48));pon(ix,co,a*.86*fuerza)
    # motas
    g=.030;c0=np.floor(p3/g);k1=hs(c0[:,0]*7+c0[:,2],c0[:,1],s+20);cen=(c0+.25+.5*np.stack([hs(c0[:,0]+c0[:,1]*13,c0[:,2],s+21+i) for i in range(3)],-1))*g;dd=np.linalg.norm((p3-cen)*np.array([1,1,.6]),axis=1);rad=.0016+.0026*hs(c0[:,0],c0[:,2]+c0[:,1]*5,s+30);a2=(k1>.60)*(1-ss(rad*.7,rad*1.2,dd));pon(ix,np.where((k1>.8)[:,None],S(206,150,60),S(150,104,60)),a2*.85*fuerza)
def base_crema(ix,s=0):
    p3=P[ix];v=(rn(p3*7,s+40)-.5)*.075+(rn(p3*32,s+41)-.5)*.035;pon(ix,C['crema']*(1+v)[:,None]*np.stack([1+0*v,1-.25*np.abs(v),1-.9*np.abs(v)],-1),None,0.,.52)
def base_oro(ix,s=0,t=1.):
    p3=P[ix];v=(rn(p3*9,s+50)-.5)*.16+(rn(p3*45,s+51)-.5)*.07;pon(ix,C['oro']*t*(1+v)[:,None],None,.82,.34)
    a=ss(.74,.84,rn(p3*120,s+52))*ss(.5,.62,rn(p3*22,s+53));pon(ix,C['oro2'],a*.35)
def calco(k,quad,U,W,sup=3):
    """muestrea el render k dentro del cuadrilátero (TL,TR,BR,BL) con U,W en 0..1"""
    H=cv2.getPerspectiveTransform(np.float32([[0,0],[1,0],[1,1],[0,1]]),np.float32(quad));q=np.c_[U,W,np.ones(len(U))]@H.T;q=q[:,:2]/q[:,2:];return mues(k,q)
def mues(k,q):
    im=REN[k].astype('f4');n_=len(q);L=8192;o=np.empty((n_,3),'f4')
    for i in range(0,n_,L*32000): pass
    m=int(np.ceil(n_/2048));qq=np.zeros((m*2048,2),'f4');qq[:n_]=q;qq=qq.reshape(m,2048,2);r=[cv2.remap(im,qq[i:i+4096,:,0],qq[i:i+4096,:,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE) for i in range(0,m,4096)];return np.clip(np.vstack(r).reshape(-1,3)[:n_],0,255)/255.
def marca(ix,k,quad,U,W,a_=1.,color=None):
    """trazo dorado (glifo) sacado del render: lo oscuro del dibujo sobre crema"""
    e=(U>0)&(U<1)&(W>0)&(W<1)
    if not e.any(): return
    c=calco(k,quad,U[e],W[e]);l=c@np.array([.3,.55,.15]);b0=np.percentile(l,82);a=ss(.045,.20,b0-l);bo=np.minimum.reduce([U[e],1-U[e],W[e],1-W[e]]);a*=ss(0,.04,bo);pon(ix[e],S(172,112,50) if color is None else color,a*.95*a_)
sel=lambda *ns:np.nonzero(np.isin(part,[i for i,k in enumerate(ks) if any(k==n_ or k.startswith(n_+'_') for n_ in ns)]))[0]
# ===== colores planos por material
for m_,c_,me,ru in (('oscuro','oscuro',.1,.62),('goma','goma',0,.72),('bronce','bronce',.6,.45),('cuero','cuero',0,.62),('cuero2','cuero2',0,.62),('forro','forro',0,.9),('borla','rojo',0,.85),('fleco','rojo',0,.9),('turquesa','turq',.1,.25),('azulb','turq',.1,.3)):
    ix=np.nonzero(mat==m_)[0];v=(rn(P[ix]*11,3)-.5)*.16+(rn(P[ix]*60,4)-.5)*.10;pon(ix,C[c_]*(1+v)[:,None],None,me,ru)
base_oro(np.nonzero(mat=='oro')[0]);ix=np.nonzero(mat=='crema')[0];base_crema(ix);ix=sel('caña');ix=ix[mat[ix]=='crema'];grietas(ix,np.arctan2(np.abs(x[ix])-.187,h[ix]-.07)*.13,z[ix],.088,.072,4);ix=np.nonzero(mat=='cian')[0];pon(ix,C['cian'],None,0,.3);emi[ix]=C['cian']
ix=np.nonzero(mat=='lampara')[0];pon(ix,S(120,70,14),None,0,.3);emi[ix]=S(255,170,34)*.95
# cuero: costura y roces
ix=np.nonzero(np.isin(mat,['cuero','cuero2']))[0];a=(rn(P[ix]*48,60)>.74)*(rn(P[ix]*13,61)>.5);pon(ix,S(172,140,104),a*.30)
# ===== casco
ix=sel('casco');base_crema(ix,1);X,Yh,Z_=x[ix],h[ix],z[ix];rr=np.sqrt(X**2+(Yh)**2+(Z_-.47)**2);lo=np.arctan2(X,Yh);la=np.arcsin(np.clip((Z_-.47)/rr,-1,1));al=np.degrees(np.arctan2(Z_-.47,Yh))%360;arc=np.where(al>300,al-360,al)
grietas(ix,lo*.30,(Z_-.47),.150,.105,1)
se=(np.abs(X/.253)**3.8+np.abs((Z_-.392)/.123)**3.8)**(1/3.8);fr=Yh>.05
banda=np.abs(X)<.102;placaF=banda&(((arc>-6)&(arc<=95)&(Z_>.447))|((arc>95)&(arc<205)))
v_=fr&(se<1.03)&~placaF;bz=ss(1.035,.985,se)*v_;pon(ix,C['negro'],bz,0.,.10);m2=fr&(se>=1.0)&(se<1.10)&~placaF;pon(ix[m2],S(120,88,60),(1-ss(1.0,1.075,se[m2]))*.55)
bo=ss(.102,.096,np.abs(X))*placaF;i2=ix[placaF];c0=col[i2].copy();base_oro(i2,5);col[i2]=c0*(1-bo[placaF][:,None])+col[i2]*bo[placaF][:,None]
m2=(np.abs(np.abs(X)-.103)<.006)&(arc>-6)&(arc<150)&(Z_>.30);pon(ix[m2],S(74,48,24),(1-ss(.0015,.006,np.abs(np.abs(X[m2])-.103)))*.8)
# greca de la frente (render de frente)
U=(X+.080)/.160;W=1-(arc-1.5)/39;m2=(U>0)&(U<1)&(W>0)&(W<1)&(Yh>0);c=calco('F',[(500.8,188.5),(548.5,190),(562,259),(489.5,258)],U[m2],W[m2]);e=np.minimum.reduce([U[m2],1-U[m2],W[m2],1-W[m2]]);pon(ix[m2],c*.94,ss(0,.05,e),.6,.48)
# placa de la nuca (render de espalda)
qx=514-X/.00237;qy=197+(arc-141)*np.pi/180*.297/.00237;R_=lambda x0,y0,x1,y1:np.minimum.reduce([qx-x0,x1-qx,qy-y0,y1-qy]);d=np.maximum.reduce([R_(478,196,547,300),R_(453,252,574.5,312),R_(483,300,544.5,338.5)]);m2=(d>-3)&(arc>120)&(arc<215)&(np.abs(X)<.2)
pon(ix[m2],S(96,64,34),ss(-3.,-.5,d[m2])*.8);c=mues('E',np.c_[qx,qy][m2]);pon(ix[m2],c*.96,ss(-.6,.6,d[m2]),.62,.46);m2=(arc>=205)&(arc<240)&banda;pass
# audífonos (render de lado)
for s_ in (-1,1):
    m2=(X*s_>.262);hx=(Yh[m2]-.015);hz=(Z_[m2]-.4045);r_=np.hypot(hx,hz);i2=ix[m2];in_=r_<.150;base_oro(i2[in_],8);k_=53.2/.1385;q=np.c_[535+hx*k_,303-hz*k_];ax=np.abs(N[i2]@np.array([1.,0,0]));m3=(r_<.1375);c=mues('L',q[m3]);pon(i2[m3],c*1.03,ss(.25,.6,ax[m3])*ss(.1375,.133,r_[m3]))
    ci=(c[:,2]>.45)&(c[:,2]-c[:,0]>.28)&(r_[m3]<.076);cl=np.clip((c[:,2]-c[:,0]-.25)*2,0,1)*(r_[m3]<.076);emi[i2[m3]]=c*cl[:,None]*ss(.25,.6,ax[m3])[:,None];met[i2[m3]]=np.where(r_[m3]<.074,.1,met[i2[m3]]);m3=(r_>=.135)&(r_<.150);pon(i2[m3],S(80,52,26),(1-ss(.004,.012,np.abs(r_[m3]-.146)))*.6)
# ===== torso
ix=sel('torso');base_crema(ix,2);X,Yh,Z_=x[ix],h[ix],z[ix];th=np.arctan2(X,Yh+.08);grietas(ix,th*.22,Z_,.105,.075,2)
top=(N[ix][:,2]>.8)&(Z_>.02);pon(ix[top],C['oscuro'],None,.1,.6);la_=(np.abs(X)>.13)&(Z_>-.21)&(Yh<.10);pon(ix[la_],C['oscuro'],ss(.13,.15,np.abs(X[la_]))*.95,.1,.6)
for s_ in (-1,1):
    A=np.array([s_*.092,.055]);B_=np.array([s_*.186,-.205]);d_=B_-A;L=np.linalg.norm(d_);d_/=L;q=np.c_[X,Z_]-A;t_=q@d_;w_=np.abs(q@np.array([-d_[1],d_[0]]));m2=(w_<.027)&(t_>-.02)&(t_<L)&(Yh>.06);i2=ix[m2];a=ss(.027,.0235,w_[m2]);seg=np.floor((t_[m2]+.02)/.050);fs=((t_[m2]+.02)/.050)%1
    pon(i2,C['cuero']*1.02,a,0,.6);m3=seg%2==1;pon(i2[m3],C['oro']*.96,a[m3]*ss(.02,.09,fs[m3])*ss(.98,.91,fs[m3]),.7,.38);pon(i2,S(62,42,26),np.maximum((1-ss(.02,.06,np.minimum(fs,1-fs)))*.75,ss(.0205,.0245,w_[m2])*.8)*a)
ci=(Z_>-.299)&(Z_<-.212);i2=ix[ci];pon(i2,C['cuero']*.98,None,0,.6);e=np.minimum(Z_[ci]+.299,-.212-Z_[ci]);pon(i2,S(70,48,30),(1-ss(.004,.012,e))*.8);seg=np.abs((th[ci]*.24/.052)%1-.5)*2;pon(i2,S(70,48,30),ss(.93,.99,seg)*.6)
for a_ in (-.155,-.098,.098,.155): d_=np.hypot(X-a_,Z_+.255);m2=(d_<.0135)&(Yh>.12);pon(ix[m2],C['oro']*1.05,ss(.0135,.011,d_[m2]),.7,.35);pon(ix[m2],S(74,48,24),(1-ss(.0015,.004,np.abs(d_[m2]-.0125)))*.7)
m2=(np.abs(X)>.165)&(Z_>-.325)&(Z_<-.185)&(np.abs(X)<.30);i2=ix[m2];pon(i2,C['cuero2']*1.1,.9,0,.6);m3=np.abs(Z_[m2]+.232)<.012;pon(i2[m3],C['oro']*.95,.9,.7,.4)
# hebilla
U=(X+.054)/.108;W=(-.203-Z_)/.151;m2=(U>-.02)&(U<1.02)&(W>-.02)&(W<1.02)&(Yh>.1);c=calco('F',[(492.5,572),(546.8,572),(543,634.5),(497,634.5)],np.clip(U[m2],0.01,.99),np.clip(W[m2],0.01,.99));pon(ix[m2],c*1.04,ss(.2,.6,N[ix[m2]]@np.array([0,-1.,0])),0,.5)
# gema (render de frente)
xt,zt=X/.116,(Z_+.068);zt=np.where(zt>0,zt/.118,zt/.126);dd=np.abs(xt)+np.abs(zt);m2=(dd<1.06)&(Yh>.1)&(Z_<.05);H=cv2.getPerspectiveTransform(np.float32([[0,.05],[.116,-.068],[0,-.194],[-.116,-.068]]),np.float32([[523,454],[570,501],[523,571],[475.5,501]]));q=np.c_[X[m2],Z_[m2],np.ones(m2.sum())]@H.T;c=mues('F',q[:,:2]/q[:,2:]);a=ss(1.06,1.0,dd[m2]);pon(ix[m2],c*1.03,a,.55,.36);g=dd[m2]<.80;gi=ix[m2][g];gw=ss(.79,.70,dd[m2][g])[:,None];emi[gi]=(c[g]**1.35)*.92*gw;col[gi]=c[g]*(1-.58*gw);met[gi]=.0;rug[gi]=.15
np.save('gema_ix.npy',gi)
# ===== botas
for k in ('R','L'):
    ix=sel('bota_'+k);base_crema(ix,3);sx=-1 if k=='R' else 1;X=(x[ix]*sx-.205);Yh=h[ix];Z_=z[ix];an=np.arctan2(X,Yh-.045);ra=np.hypot(X,Yh-.045)
    toe=(Yh>.19)|((ra>.16)&(Yh>.1));grietas(ix,np.where(toe,X,an*.13),np.where(toe,Yh+Z_*.5,Z_),.088,.072,4 if k=='R' else 5)
    zb=-.842-.052*(1-np.cos(np.clip(an,-np.pi,np.pi)))/1.05;zb=np.where(np.abs(an)>1.7,-.898,zb);bnd=(np.abs(Z_-zb)<.0145)&(ra<.185)&(Yh<.205);i2=ix[bnd];base_oro(i2,9);e=np.abs(Z_-zb);m2=(np.abs(e-.0155)<.004)&(ra<.185)&(Yh<.205);pon(ix[m2],S(80,52,28),(1-ss(.0008,.004,np.abs(e[m2]-.0155)))*.85)
    for s_ in (-1,1):
        d_=np.hypot(Yh-.05,Z_+.872);m2=(X*s_>.07)&(d_<.040);i2=ix[m2];base_oro(i2,10);dm=d_[m2];pon(i2,S(80,52,28),np.maximum(1-ss(.0015,.004,np.abs(dm-.0385)),1-ss(.001,.0035,np.abs(dm-.0215)))*.8)
    su=(Z_<-.945);i2=ix[su];base_oro(i2,11);per=np.where(np.abs(N[i2][:,0])>.6,Yh[su],X[su]);fz=np.abs((per/.062)%1-.5)*2;pon(i2,S(70,44,20),ss(.93,.975,fz)*(Z_[su]>-.99)*(Z_[su]<-.955)*.85);m2=np.abs(Z_+.945)<.005;pon(ix[m2],S(80,52,28),.75);pon(ix[(N[ix][:,2]<-.8)&(Z_<-.97)],C['oscuro'],.9,0,.8)
    for a0,rend,quad,sc in ((0,'E',[(398.8,801.5),(451.2,802.5),(449.6,840.2),(397.2,840)],1.),(np.pi,'E',[(398.8,801.5),(451.2,802.5),(449.6,840.2),(397.2,840)],1.),(np.pi/2,'E',[(398.8,801.5),(451.2,802.5),(449.6,840.2),(397.2,840)],1.),(-np.pi/2,'E',[(398.8,801.5),(451.2,802.5),(449.6,840.2),(397.2,840)],1.)):
        da=(an-a0+np.pi)%(2*np.pi)-np.pi;U=da*.128/(.112*sc)+.5;W=(-.712-Z_)/(.086*sc);m2=np.abs(da)<1.;marca(ix[m2],rend,quad,U[m2],W[m2])
# ===== muslos
for k in ('R','L'):
    ix=sel('muslo_'+k);ix=ix[mat[ix]=='crema'];sx=-1 if k=='R' else 1;X=x[ix]*sx-.160;Yh=h[ix]-.088;an=np.arctan2(X,Yh);grietas(ix,an*.115,z[ix],.085,.078,6 if k=='R' else 7);U=(an-.18)*.115/.066;W=(-.395-z[ix])/.125;marca(ix,'F',[(582.5,656),(612.5,654.5),(616,717),(584,721)],U,W,.95)
    d_=np.hypot((-y[ix]-.075)*1.,z[ix]+.585);m2=(np.abs(X)>.07)&(d_<.03);pon(ix[m2],S(150,104,58),(1-ss(.0015,.0035,np.abs(d_[m2]-.024)))*.8);pon(ix[m2],C['oro'],ss(.010,.007,d_[m2]),.6,.4)
# ===== guantes y brazos
for k in ('R','L'):
    s_=-1 if k=='R' else 1;c_=np.array([s_*.409,-.081,-.1825]);u_=nz([s_*.434,-.354,-.8285]);r0=nz(np.array([s_,0,0])-u_*(s_*u_[0]));r1=np.cross(u_,r0)
    for pz in ('guante_','brazo_'):
        ix=sel(pz+k);ix=ix[mat[ix]=='crema'];q=P[ix]-c_;sa=q@u_;an=np.arctan2(q@r1,q@r0);grietas(ix,an*.105,sa,.090,.075,12 if k=='R' else 13)
        if pz=='guante_':
            for j,a0 in enumerate((0,1.45,-1.45,2.9)):
                da=(an-a0+np.pi)%(2*np.pi)-np.pi;U=da*.105*(1 if k=='R' else -1)/.108+.5;W=(sa+.030)/.108;m2=np.abs(da)<1;marca(ix[m2],'L',[(489.5,534),(529,533),(530,578),(487.5,577)],U[m2],W[m2],.95)
            pon(ix,S(150,104,58),(1-ss(.0008,.0022,np.abs(sa+.052)))*.7);pon(ix,S(150,104,58),(1-ss(.0008,.0022,np.abs(sa-.088)))*.6)
# ===== manos
for k in ('R','L'):
    ix=sel('mano_'+k);ix=ix[mat[ix]=='crema'];g_=P2['MANO'][k];q=P[ix]-g_['w'];U,W=q@g_['T'],q@g_['d'];dp=(q@g_['N']<-.018)&(W<.112);grietas(ix[dp],U[dp],W[dp],.075,.048,15,.8,.0014);dor=(q@g_['N']<-.02)&(np.abs(U)<.058)&(W<.107)&(W>.018);e=np.minimum.reduce([U+.058,.054-U,W-.019,.105-W]);pon(ix[dor],S(170,126,74),(1-ss(.0008,.0024,np.abs(e[dor]-.010)))*.6)
# ===== rodilleras y oro con brillo de canto
ix=sel('bolsa');pon(ix,C['cuero']*1.02*(1+(rn(P[ix]*20,62)-.5)*.2)[:,None],None,0,.6);d_=np.abs(z[ix]+.300);pon(ix,C['oro'],(1-ss(.008,.012,d_)),.7,.38);pon(ix,S(62,42,26),(1-ss(.001,.004,np.abs(d_-.0125)))*.8);d_=np.abs(z[ix]+.395);pon(ix,C['oro'],(1-ss(.006,.009,d_))*.9,.7,.38)
ix=sel('rodillera');q=P[ix];pon(ix,C['oro']*1.10,ss(-.60,-.57,q[:,2])*.5)
# ===== broche y brújula
ix=sel('broche');c_=np.array([0,-.278,.0855]);d_=nz((0,-1,.10));q=P[ix]-c_;up=nz(np.array([0,0,1.])-d_*d_[2]);U=q@np.array([1.,0,0]);W=q@up;r_=np.hypot(U,W);m2=(r_<.0505)&(N[ix]@d_>.15);k_=20.6/.0505;c=mues('F',np.c_[521.3+U[m2]*k_,433.8-W[m2]*k_]);pon(ix[m2],c*1.06,ss(.15,.45,N[ix[m2]]@d_)*ss(.0505,.048,r_[m2]));i2=ix[m2][r_[m2]<.036];met[i2]=.1;rug[i2]=.2
ix=sel('brujula');cb,nb_,tb=P2['cb'],P2['nb'],P2['tb'];xb=np.cross(tb,nb_);q=P[ix]-cb;U,W=q@xb,q@tb;r_=np.hypot(U,W);se_=q@nb_;m2=(r_<.0685)&(se_>.008)&(N[ix]@nb_>.2);sg=1 if xb[0]>0 else -1;c=mues('F',np.c_[398.8+sg*U[m2]/.0685*26.4,693.6-W[m2]/.0685*31.4]);pon(ix[m2],c*1.06,ss(.0685,.064,r_[m2]),.35,.35)
for a_ in range(16):
    pass
an=np.arctan2(U,W);m2=(r_>.084)&(se_<.02)&(se_>-.03);fz=np.abs((an/(2*np.pi)*16)%1-.5)*2;pon(ix[m2],S(84,56,26),ss(.95,.985,fz[m2])*.7)
# ===== plumas (render de frente)
RP=dict(roja1=((500,171),(430,93),19.5),amarilla=((525,166),(527,79),25),azul=((555,180),(628,99),20),verde=((581,197),(678,151),19),roja2=((604,205),(691,214),16));base_p=dict(roja1=S(196,44,42),amarilla=S(247,180,46),azul=S(28,112,176),verde=S(98,164,36),roja2=S(202,42,40))
for kk,(a,b_,hw) in RP.items():
    ix=sel('pluma_'+kk);g_=P2['PLU'][kk];q=P[ix]-g_['a'];s_=np.clip(q@g_['d']/g_['L'],0,1.02);w_=np.clip((q@g_['x'])/(g_['an']/2),-1.1,1.1);a=np.array(a,float);b_=np.array(b_,float);d_=b_-a;n2=np.array([-d_[1],d_[0]])/np.linalg.norm(d_);sg=np.sign(g_['x'][0]*n2[0]-g_['x'][2]*n2[1]) or 1
    c=mues('F',a+d_*s_[:,None]*.985+n2*(w_*sg*hw)[:,None]);B0=base_p[kk];di=np.abs(c/np.maximum(c.sum(1,keepdims=True),.05)-B0/B0.sum()).sum(1);ok_=ss(.30,.18,di)*(c.sum(1)>.35)
    barb=np.abs(((s_*17-np.abs(w_)*3.2+rn(P[ix]*40,70)*.5)%1)-.5)*2;pr=B0*(1+.10*(rn(P[ix]*25,71)-.5))[:,None]*(1-.16*ss(.80,.97,barb))[:,None]*(.80+.28*np.clip(s_+.15,0,1))[:,None];cc=pr*(1-ok_[:,None])+c*1.04*ok_[:,None];pon(ix,cc,None,0,.72);ra=(1-ss(.02,.055,np.abs(w_)))*(s_<.94);pon(ix,B0*.42,ra*.55*(1-.75*ok_))
# ===== borlas
ix=sel('borlas');bo_=P2['BO'];di=((P[ix][:,None,:2]-bo_[None,:,:2])**2).sum(-1);j=di.argmin(1);q=P[ix]-bo_[j];an=np.arctan2(q[:,0],q[:,1]);fz=np.abs((an/(2*np.pi)*14)%1-.5)*2;m2=q[:,2]<-.016;pon(ix[m2],S(92,14,14),ss(.55,.95,fz[m2])*.75);pon(ix[m2],S(196,52,42),(1-ss(.1,.5,fz[m2]))*.35);m2=(q[:,2]<-.008)&(q[:,2]>-.016);pon(ix[m2],S(208,120,44),.8)
# ===== capa: tejido real de los renders, columna por columna
ci=ks.index('capa');ix=np.nonzero(part==ci)[0];CPv=np.zeros((len(VV),3));CPv[off[ci]:off[ci+1]]=O['capa']['cp'];cp=(CPv[FF[tid[ok][ix]]]*bar[ok][ix][:,:,None]).sum(1);ph=cp[:,0]*360;t_=cp[:,1];ab=np.where(ph>180,360-ph,ph);lado=np.where(ph>180,-1,1)
cz=np.load('capa.npz');Sc=cz['S'];nfc,ntc=Sc.shape[:2];Lc=np.linalg.norm(np.diff(Sc,axis=1),axis=-1).cumsum(1);Lc=np.c_[np.zeros(nfc),Lc]
med=Sc[:,int(ntc*.62)];sg_=np.linalg.norm(np.roll(med,-1,0)-med,axis=1);su_=np.r_[0,np.cumsum(sg_)];tot=su_[-1]
g1=np.clip(ph/360*nfc,0,nfc);LL=np.r_[Lc,Lc[:1]];lt=nd.map_coordinates(LL,[g1,np.clip(t_,0,1)*(ntc-1)],order=1);lm_=np.interp(g1,np.arange(nfc+1),LL[:,-1]);v=lm_-lt;u=np.interp(g1,np.arange(nfc+1),su_)
def tejido(u,v,seed=0):
    """rombos concéntricos de la capa: amarillo, oliva, azul petróleo y rojo, con borde naranja, franja oscura y flecos"""
    p3=np.c_[u*30,v*30,0*u];wo=(rn(p3*.55,81)-.5)*.013;wo2=(rn(p3*.55,82)-.5)*.013;fi=(rn(p3*2.6,83)-.5)*.0050;fi2=(rn(p3*2.6,84)-.5)*.0050
    q=.0042;U=u+wo+fi;W=v+wo2+fi2;U=np.where(rn(p3*.9,85)>.42,np.round(U/q)*q,U);W=np.where(rn(p3*.9,86)>.42,np.round(W/q)*q,W)
    nr=13;w=tot/nr;hh=.176;a=U/w;b_=(W-.036)/hh
    ia,ib=np.floor(a),np.floor(b_);dA=np.abs(a-ia-.5)*2+np.abs(b_-ib-.5)*2;A=dA<1;ja=np.round(a);jb=np.round(b_);dB=np.abs(a-ja)*2+np.abs(b_-jb)*2;d=np.where(A,dA,dB);ca=np.where(A,ia%nr,ja%nr+50);cb=np.where(A,ib,jb+50);h1,h2,h3=hs(ca,cb,5),hs(ca,cb,6),hs(ca,cb,7)
    RO,RO2,AM,OL,PE,NA,OS=S(172,38,24),S(126,28,23),S(212,156,46),S(82,74,42),S(44,64,72),S(210,94,36),S(50,43,38)
    c=np.zeros((len(u),3));c[:]=RO
    def z_(m,k): c[m]=k
    m=A;z_(m,RO);z_(m&(d<.76),AM);z_(m&(d<.62),OL);z_(m&(d<.62)&(h1>.62),OS);z_(m&(d<.36),AM);z_(m&(d<.215),RO);z_(m&(d<.215)&(h2>.7),NA)
    m=~A;z_(m,PE);z_(m&(h1>.55),OS);z_(m&(h1>.8),RO2);z_(m&(d<.62),RO);z_(m&(d<.62)&(h2>.6),OL);z_(m&(d<.46),AM);z_(m&(d<.30),PE);z_(m&(d<.30)&(h3>.5),RO);z_(m&(d<.12),AM)
    # triángulos y puntos sueltos en las esquinas de los rombos chicos
    e=m&(d>.70);k=rn(p3*.75,88);z_(e&(k>.66),OL);z_(e&(k>.76),AM*.92);z_(e&(k<.24),RO)
    z_((v<.0375),NA);z_((v<.0325),RO);z_((v<.0270),NA*.96+.03);z_((v<.0222),OS*np.array([1.15,.85,.85]));z_((v<.0150),RO2*.95);z_((v>.0375)&(v<.0405),OS)
    g=1+(rn(p3*1.6,89)-.5)*.30+(rn(p3*6.5,90)-.5)*.22;c=c*g[:,None];hil=1-.10*((np.abs((u/.0042)%1-.5)<.2)|(np.abs((v/.0042)%1-.5)<.2));c=c*hil[:,None]
    fl=v<.0150;c[fl]*=(.72+.5*np.abs((u[fl]/.0066+rn(p3[fl]*2,91)*.6)%1-.5)*2)[:,None];return np.clip(c,0,1)
te=mat[ix]=='tela';ext=cp[:,2]<.5;m2=te&ext;pon(ix[m2],tejido(u[m2],v[m2]),None,0,.88);m2=te&~ext;pon(ix[m2],S(140,32,26),None,0,.9)
m2=mat[ix]=='forro';c=tejido(u[m2],v[m2]);pon(ix[m2],c*.42+S(70,22,16)*.35,None,0,.9)
# ===== oclusión ambiental
t0=time.time()
from trimesh.ray.ray_pyembree import RayMeshIntersector;import trimesh
oq=~np.isin(PP,[i for i,k in enumerate(ks) if k.startswith(('rodillera','brujula','ojo','boca'))]);FO_=FF[oq];R=RayMeshIntersector(trimesh.Trimesh(VV,FO_,process=False));rg=np.random.default_rng(1);nr=96;D=rg.normal(size=(nr,3));D/=np.linalg.norm(D,axis=1,keepdims=True);oc=np.zeros(len(VV));Pn=VV+NV*.004
for d in D: dv=NV*1.02+d;dv/=np.linalg.norm(dv,axis=1,keepdims=True);hit=R.intersects_first(Pn,dv);l=np.where(hit>=0,1.,0);pc=VV[FO_[np.maximum(hit,0)]].mean(1);l*=np.clip(1-np.linalg.norm(pc-Pn,axis=1)/.22,0,1)**.7;oc+=l
av=1-oc/nr;kn=key.max()+1;sm=np.bincount(key,av,kn)/np.maximum(np.bincount(key,minlength=kn),1);av=sm[key];ao=(av[FF[f]]*bar[ok]).sum(1);ao=np.clip(ao,0,1);k_=np.clip(ao**1.15*1.05,.20,1);k_=np.where((part==ks.index('mochila'))&(mat=='oro'),np.maximum(k_,.92),k_);print('oclusión',round(time.time()-t0,1),'s')
tinte=np.stack([k_**.82,k_**1.0,k_**1.15],-1);sinemi=emi.max(1)<.05;col=np.where(sinemi[:,None],col*(.16+.84*tinte),col)
def imagen(v,c=3):
    A=np.zeros((T,T,c),'f4');A[ok]=v.reshape(n,c);_,(jy,jx)=nd.distance_transform_edt(~ok,return_indices=True);return A[jy,jx]
A=imagen(np.clip(col,0,1));cv2.imwrite('t_color.png',(A*255+.5).astype('u1')[...,::-1]);G=imagen(np.stack([np.clip(ao,0,1),np.clip(rug,.05,1),np.clip(met,0,1)],-1));cv2.imwrite('t_orm.png',(cv2.resize(G,(1024,1024),interpolation=cv2.INTER_AREA)*255+.5).astype('u1')[...,::-1]);E=imagen(np.clip(emi,0,1));cv2.imwrite('t_emi.png',(cv2.resize(E,(1024,1024),interpolation=cv2.INTER_AREA)*255+.5).astype('u1')[...,::-1])
# vista rápida con la textura
UU=np.vstack([O[k]['uv'] for k in ks]);
def vista(az,el=0,c=(0,0,0),esc=400,w=560,h=840,sin=()):
    s_=2;cam=Orto(az,esc*s_,w*s_/2,h*s_/2,el);m=~np.isin(PP,[i for i,k in enumerate(ks) if any(k.startswith(q) for q in sin)]);Fm=FF[m];t,zz,bb=raster(VV-np.array(c),Fm,cam,w*s_,h*s_);uv=interp(UU,Fm,t,bb);nn=interp(NV,Fm,t,bb);nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9);a=cv2.remap(A,(uv[...,0]*T-.5).astype('f4'),(uv[...,1]*T-.5).astype('f4'),cv2.INTER_LINEAR)
    L=nz(cam.d*.62+cam.u*.62-cam.r*.45);sh=.52+.50*np.clip(nn@L,0,1)+.12*np.clip(nn@nz(cam.d+cam.r),0,1);e=cv2.remap(E,(uv[...,0]*T-.5).astype('f4'),(uv[...,1]*T-.5).astype('f4'),cv2.INTER_LINEAR);H_=nz(L+cam.d);sp=np.clip(nn@H_,0,1)**40*.16;o=np.clip(a*sh[...,None]+sp[...,None]+e*.4,0,1);o=np.where((t>=0)[...,None],o,.78);return cv2.resize((o*255).astype('u1'),(w,h),interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    hoja('v/p5.png',[vista(a) for a in (0,-29,270,180)],4)
    hoja('v/p5z.png',[vista(0,0,(0,0,.45),900,640,600),vista(-60,8,(0,0,.45),900,640,600),vista(180,0,(0,0,.45),900,640,600),vista(0,0,(0,0,-.08),1000,640,600),vista(-35,0,(0,0,-.75),1100,640,600),vista(-90,0,(0,0,-.1),900,640,600)],3)
