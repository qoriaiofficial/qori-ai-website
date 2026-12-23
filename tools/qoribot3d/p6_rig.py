"""Paso 6: esqueleto, pesos, animaciones y GLB. Los huesos se guardan sin rotación de reposo: cada giro de la animación es directamente el giro en los ejes del personaje
(x: su izquierda, y: atrás, z: arriba). Se convierte a glTF (Y arriba) al escribir."""
import numpy as np,pickle,json,struct,cv2,numba as nb
from geo import nz
O=pickle.load(open('p4.pkl','rb'));P2=pickle.load(open('p2.pkl','rb'));MN=P2['MANO']
def ss(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
# ================= huesos: nombre → (padre, posición)
B={};B['root']=(None,(0,0,-1.));B['pelvis']=('root',(0,-.08,-.36));B['spine']=('pelvis',(0,-.075,-.24));B['chest']=('spine',(0,-.06,-.09));B['neck']=('chest',(0,-.01,.14));B['head']=('neck',(0,-.01,.225))
cen=lambda k:tuple(O[k]['V'].mean(0));B['ojo.L']=('head',cen('ojo_L'));B['ojo.R']=('head',cen('ojo_R'));B['boca']=('head',cen('boca'))
for i,k in enumerate(('roja1','amarilla','azul','verde','roja2')): B[f'pluma{i+1}']=('head',tuple(P2['PLU'][k]['a']))
for k,l in (('L',1),('R',-1)):
    c=np.array([l*.409,-.081,-.1825]);u=nz([l*.434,-.354,-.8285]);g=MN[k];B['shoulder.'+k]=('chest',(l*.07,-.01,.09));B['upperarm.'+k]=('shoulder.'+k,tuple(c-u*.300));B['forearm.'+k]=('upperarm.'+k,tuple(c-u*.092));B['hand.'+k]=('forearm.'+k,tuple(g['w']))
    for q in ('thumb','index','middle','ring'):
        for i in range(3): B[f'{q}{i+1}.{k}']=('hand.'+k if i==0 else f'{q}{i}.{k}',tuple(g['J'][q][i]))
    B['thigh.'+k]=('pelvis',(l*.160,-.086,-.385));B['shin.'+k]=('thigh.'+k,(l*.176,-.080,-.640));B['foot.'+k]=('shin.'+k,(l*.200,-.020,-.880))
    B['capa_f.'+k]=('chest',(l*.17,-.16,.10));B['capa_s.'+k]=('chest',tuple(c-u*.300));B['capa_b1.'+k]=('chest',(l*.20,.12,.10));B['capa_b2.'+k]=('capa_b1.'+k,(l*.25,.17,-.12))
B['capa_c1']=('chest',(0,.17,.10));B['capa_c2']=('capa_c1',(0,.21,-.14))
B['cadena1']=('pelvis',tuple(P2['top']+P2['tb']*.118));B['cadena2']=('cadena1',tuple(P2['top']+P2['tb']*.074));B['brujula']=('cadena2',tuple(P2['top']+P2['tb']*.038))
HU=list(B);ID={h:i for i,h in enumerate(HU)};POS=np.array([B[h][1] for h in HU],float)
# ================= vértices finales: normales con cantos vivos
@nb.njit(cache=True)
def esquinas(kc,fn,ar,orden,ini,cosu):
    n=len(kc);o=np.zeros((n,3))
    for k in range(len(ini)-1):
        for a in range(ini[k],ini[k+1]):
            ca=orden[a];fa=ca//3;s0=s1=s2=0.
            for b in range(ini[k],ini[k+1]):
                fb=orden[b]//3
                if fn[fa,0]*fn[fb,0]+fn[fa,1]*fn[fb,1]+fn[fa,2]*fn[fb,2]>=cosu: s0+=fn[fb,0]*ar[fb];s1+=fn[fb,1]*ar[fb];s2+=fn[fb,2]*ar[fb]
            l=(s0*s0+s1*s1+s2*s2)**.5+1e-12;o[ca,0]=s0/l;o[ca,1]=s1/l;o[ca,2]=s2/l
    return o
VO=[];NO=[];UO=[];FO=[];JO=[];WO=[];n0=0
def pesos(k,o):
    V=o['V'];n=len(V);W=np.zeros((n,len(HU)));sd=k[-1] if k[-2:] in('_L','_R') else None
    if k=='torso': z=V[:,2];a=ss(-.32,-.22,z);b=ss(-.19,-.05,z);W[:,ID['pelvis']]=1-a;W[:,ID['spine']]=a*(1-b);W[:,ID['chest']]=a*b
    elif k.startswith('bota'):
        z=V[:,2];h=-V[:,1];f=np.maximum(ss(-.835,-.905,z),ss(.15,.20,h)*ss(-.80,-.86,z));W[:,ID['foot.'+sd]]=f;W[:,ID['shin.'+sd]]=1-f
    elif k in('capa','borlas'):
        if k=='capa': ph,t=o['cp'][:,0]*360,o['cp'][:,1]
        else:
            cz=np.load('capa.npz');S=cz['S'][:,-1];bo=P2['BO'];j=((V[:,None,:2]-bo[None,:,:2])**2).sum(-1).argmin(1);q=((bo[:,None]-S[None])**2).sum(-1).argmin(1);ph=(q/len(S)*360)[j];t=np.ones(n)
        ab=np.where(ph>180,360-ph,ph);L=ph<180;w0=1-ss(.06,.52,t);nod=[0,45,92,138,180];h_=np.stack([np.interp(ab,nod,np.eye(5)[i]) for i in range(5)],1);h_=h_*h_*(3-2*h_);h_/=h_.sum(1,keepdims=True);b2=ss(.50,.92,t)
        W[:,ID['chest']]=w0+(1-w0)*h_[:,0]
        for kk,m in (('L',L),('R',~L)):
            r=(1-w0)*m;W[:,ID['capa_f.'+kk]]+=r*h_[:,1];W[:,ID['capa_s.'+kk]]+=r*h_[:,2];W[:,ID['capa_b1.'+kk]]+=r*h_[:,3]*(1-b2);W[:,ID['capa_b2.'+kk]]+=r*h_[:,3]*b2
        W[:,ID['capa_c1']]=(1-w0)*h_[:,4]*(1-b2);W[:,ID['capa_c2']]=(1-w0)*h_[:,4]*b2
    else:
        al={'mochila':'chest','codo.L':'upperarm.L','codo.R':'upperarm.R'}
        for h in np.unique(o['H']):
            m=o['H']==h
            if h.startswith('rodilla.'): W[m,ID['thigh'+h[7:]]]=.5;W[m,ID['shin'+h[7:]]]=.5
            else: W[m,ID[al.get(h,h)]]=1
    i=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,i,1);w/=w.sum(1,keepdims=True);return i,w
for k,o in O.items():
    V,F,U=o['V'],o['F'],o['uv'];key=np.unique(np.round(V,5),axis=0,return_inverse=True)[1].ravel();n_=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);l=np.linalg.norm(n_,axis=1);b=l>1e-12;F=F[b];n_=n_[b];l=l[b];fn=n_/l[:,None]
    kc=key[F].ravel();od=np.argsort(kc,kind='stable');ks_=kc[od];ini=np.r_[0,np.nonzero(np.diff(ks_))[0]+1,len(ks_)];ang=dict(capa=75,casco=58,torso=52,bota_L=52,bota_R=52,bolsa=60).get(k,41)
    N=esquinas(kc,fn,l,od,ini,np.cos(np.radians(ang)));C=F.ravel();cl=np.c_[C,np.round(N*400)].astype(int);_,iu,iv=np.unique(cl,axis=0,return_index=True,return_inverse=True);iv=iv.ravel();j,w=pesos(k,o)
    VO.append(V[C[iu]]);NO.append(N[iu]);UO.append(U[C[iu]]);JO.append(j[C[iu]]);WO.append(w[C[iu]]);FO.append(iv.reshape(-1,3)+n0);n0+=len(iu)
V=np.vstack(VO);N=np.vstack(NO);U=np.vstack(UO);J=np.vstack(JO);W=np.vstack(WO);F=np.vstack(FO);print('caras',len(F),'vértices',len(V),'huesos',len(HU))
# ================= animación
def rot(ax,g): ax=nz(ax);a=np.radians(g);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def eu(x=0,y=0,z=0): return rot((0,0,1),z)@rot((0,1,0),y)@rot((1,0,0),x)
def alinea(a,b): a,b=nz(a),nz(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def quat(R):
    t=np.trace(R)
    if t>0: s=np.sqrt(t+1)*2;q=[.25*s,(R[2,1]-R[1,2])/s,(R[0,2]-R[2,0])/s,(R[1,0]-R[0,1])/s]
    else:
        i=np.argmax(np.diag(R));j,k=(i+1)%3,(i+2)%3;s=np.sqrt(1+R[i,i]-R[j,j]-R[k,k])*2;q=[0]*4;q[0]=(R[k,j]-R[j,k])/s;q[i+1]=.25*s;q[j+1]=(R[j,i]+R[i,j])/s;q[k+1]=(R[k,i]+R[i,k])/s
    return np.array(q)
class Pose:
    def __init__(s): s.R={h:np.eye(3) for h in HU};s.T={};s.pie={}
    def g(s,h,x=0,y=0,z=0): s.R[h]=eu(x,y,z)@s.R[h];return s
    def eje(s,h,ax,a): s.R[h]=rot(ax,a)@s.R[h];return s
    def dedo(s,k,q,a1,a2,a3,ab=0):
        g=MN[k];j=g['J'][q];d=nz(j[1]-j[0]);ax=np.cross(d,g['N']) if q!='thumb' else np.cross(d,nz(g['N']*.55+g['d']*.8))
        for i,a in enumerate((a1,a2,a3)): s.eje(f'{q}{i+1}.{k}',ax,a)
        if ab: s.eje(f'{q}1.{k}',g['N'],ab)
    def mano(s,k,c): 
        for q,m in (('index',.85),('middle',1.),('ring',1.12)): s.dedo(k,q,16*c*m,24*c*m,18*c*m)
        s.dedo(k,'thumb',8*c,14*c,12*c)
    def piernas(s,obj,puntas):
        """IK de dos huesos: obj[k]=posición del tobillo; puntas[k]=giro del pie en el mundo"""
        Rp=s.R['root']@s.R['pelvis'];hp=POS[ID['pelvis']]+s.T.get('pelvis',0)
        for k in 'LR':
            H=hp+Rp@(POS[ID['thigh.'+k]]-POS[ID['pelvis']]);r1=POS[ID['shin.'+k]]-POS[ID['thigh.'+k]];r2=POS[ID['foot.'+k]]-POS[ID['shin.'+k]];L1,L2=np.linalg.norm(r1),np.linalg.norm(r2);v=np.asarray(obj[k])-H;D=min(np.linalg.norm(v),(L1+L2)*.9995);v=nz(v);a=np.arccos(np.clip((L1*L1+D*D-L2*L2)/(2*L1*D),-1,1));fr=nz(np.array([.10*(1 if k=='L' else -1),-1,0.])-v*(np.array([.10*(1 if k=='L' else -1),-1,0.])@v));K=H+v*np.cos(a)*L1+fr*np.sin(a)*L1;A=H+v*D
            Rt=alinea(r1,K-H)@np.eye(3);Rs=alinea(r2,A-K);s.R['thigh.'+k]=Rp.T@Rt;s.R['shin.'+k]=Rt.T@Rs;s.R['foot.'+k]=Rs.T@puntas[k]
TOB={k:POS[ID['foot.'+k]].copy() for k in 'LR'}
SUELA={}
for k in 'LR': m_=(J[np.arange(len(J)),W.argmax(1)]==ID['foot.'+k])&(V[:,2]<-.985);q_=V[m_]-TOB[k];q_[:,2]=-.12;SUELA[k]=q_[np.random.default_rng(0).permutation(len(q_))]
def brazo(p,k,sube=0,adel=0,codo=0,codo_l=0,tor=0,hom=0,man=(0,0,0)):
    """sube: aparta/levanta de lado; adel: hacia adelante; codo: flexión al frente; codo_l: flexión hacia arriba de lado; tor: giro del antebrazo (+ palma hacia adentro)"""
    l=1 if k=='L' else -1;u=nz([l*.434,-.354,-.8285]);p.g('shoulder.'+k,0,-l*(sube*.14+hom),0);p.R['upperarm.'+k]=eu(-adel,0,0)@eu(0,-l*sube*.86,0)
    p.R['forearm.'+k]=eu(0,-l*codo_l,0)@eu(-codo,0,0)@rot(u,l*tor*.65);p.R['hand.'+k]=eu(*man)@rot(MN[k]['d'],l*tor*.35)
    # la capa acompaña al brazo
    p.R['capa_s.'+k]=eu(-adel*.55,0,0)@eu(0,-l*max(sube,-4)*.98,0);p.R['capa_f.'+k]=eu(-adel*.62,0,0)@eu(0,-l*max(sube,0)*.50,0);p.R['capa_b1.'+k]=eu(max(-adel,0)*.35,-l*max(sube,0)*.34,0);p.R['capa_b2.'+k]=eu(0,-l*max(sube,0)*.10,0)
S_=np.sin;tau=2*np.pi
def base(p,f,am=1.):
    """respiración y cambio de peso; f en 0..1 del ciclo (periódico)"""
    r=S_(tau*f*2);sw=S_(tau*f);sw2=S_(tau*f+.6)
    p.T['pelvis']=np.array([.027*sw*am,.004*S_(tau*f*2+1)*am,-.014-.0035*(1-np.cos(tau*f*2))*.5*am-.004*abs(sw)*am]);p.g('pelvis',.6*r*am,2.7*sw*am,2.4*sw2*am)
    p.g('spine',-1.2*r*am,-1.9*sw*am,-.8*sw2*am);p.g('chest',-1.7*S_(tau*f*2-.35)*am,-1.5*S_(tau*f-.25)*am,-1.4*S_(tau*f+.2)*am);p.g('neck',.9*S_(tau*f*2-.6)*am,.5*sw*am,0);p.g('head',1.0*S_(tau*f*2-.9)*am+1.0,1.3*S_(tau*f-.7)*am,2.4*S_(tau*f+1.1)*am)
    return r,sw
def suelto(p,k,f,ph=0,am=1.): 
    r=S_(tau*f*2+ph);q=S_(tau*f+ph);return dict(sube=-5+1.6*r*am,adel=3+1.8*q*am,codo=13+2.6*S_(tau*f*2+ph-.6)*am,tor=46+3*q*am,hom=.9*r*am,man=(2*q*am,0,0))
def extras(p,f,am=1.,vel=0):
    for i in range(5): p.g(f'pluma{i+1}',(1.6*S_(tau*f*2+i*.9)+1.2*S_(tau*f*3+i*1.7))*am+vel*3,(1.0*S_(tau*f+i*1.3))*am,0)
    p.g('capa_c1',1.2+1.0*S_(tau*f*2-.8)*am,.9*S_(tau*f-.6)*am,0);p.g('capa_c2',1.0*S_(tau*f*2-1.5)*am,1.4*S_(tau*f-1.1)*am,0)
    for k,l in (('L',1),('R',-1)): p.g('capa_b1.'+k,1.0*S_(tau*f*2-.9+l*.3)*am,.7*S_(tau*f-.6)*am,0);p.g('capa_b2.'+k,1.2*S_(tau*f*2-1.6+l*.3)*am,1.1*S_(tau*f-1.2)*am,0)
def planta(p): p.piernas(TOB,{'L':np.eye(3),'R':np.eye(3)})
def quieto(t,T):
    f=t/T;p=Pose();base(p,f)
    for k,ph in (('L',0),('R',.9)): brazo(p,k,**suelto(p,k,f,ph));p.mano(k,.95+.12*S_(tau*f*2+ph))
    extras(p,f);planta(p);return p
def env(t,a,b,c,d): return ss(a,b,t)*(1-ss(c,d,t))
def mezcla(A,B_,w): return {k:(tuple(np.array(A[k])*(1-w)+np.array(B_[k])*w) if isinstance(A[k],tuple) else A[k]*(1-w)+B_[k]*w) for k in A}
D0=dict(sube=0,adel=0,codo=0,codo_l=0,tor=0,hom=0,man=(0,0,0))
def saluda(t,T):
    f=t/T;p=Pose();base(p,f,.6);e=env(t,.02,.50,T-.62,T-.04);an=.12*S_(np.pi*ss(0,.22,t))*(t<.3);o=S_(tau*2.05*(t-.42))*env(t,.38,.60,T-.80,T-.50);o2=S_(tau*2.05*(t-.42)-.7)*env(t,.38,.60,T-.80,T-.50)
    brazo(p,'L',**{**D0,**mezcla({**D0,**suelto(p,'L',f)},{**D0,'sube':2,'adel':6,'codo':24,'tor':50,'hom':1},e)})
    brazo(p,'R',**mezcla({**D0,**suelto(p,'R',f,.9)},{**D0,'sube':66,'adel':12,'codo':10,'codo_l':60+18*o,'tor':-4,'hom':3,'man':(0,-12*o2-2,0)},e));p.mano('L',1.);p.mano('R',.95*(1-e)-.10*e)
    for q,a in (('index',6),('ring',-6)): p.dedo('R',q,0,0,0,a*e*(1))
    p.g('chest',-1.5*e,-3.4*e,3.5*e);p.g('spine',0,-2.2*e,1.5*e);p.g('head',-2*e,7.5*e+1.2*o*.6,-4*e);p.T['pelvis']=p.T['pelvis']+np.array([.016*e,0,-.004*S_(np.pi*np.clip(t/.5,0,1))]);extras(p,f,1.,0)
    for i in range(5): p.g(f'pluma{i+1}',2.5*o2*(.6+.1*i),1.5*o,0)
    planta(p);return p
def camina(t,T):
    f=t/T;p=Pose();a=.112;ob={};pu={};st=.60
    def pie(q,k):
        """talón → planta → punta: el punto de apoyo queda fijo en el suelo (que se mueve hacia atrás a velocidad constante)"""
        SO=SUELA[k];pun,tal=SO[SO[:,1].argmin()],SO[SO[:,1].argmax()]
        def apoyo(u):
            y0=-a+2*a*u;pit=-12*(1-ss(0,.18,u))+21*ss(.60,1.06,u);R=eu(pit,0,0);pv=tal if pit<0 else pun;w=np.array([0,y0,0])+pv;A=w-R@pv;m=(SO@R.T)[:,2].min();return A[1],-m-.12,pit      # y del tobillo, altura extra, giro
        if q<st: return apoyo(q/st)
        u=(q-st)/(1-st);y1,z1,p1=apoyo(1.);y0,z0,p0=apoyo(0.);e=u*u*(3-2*u)*.62+u*.38;pit=p1*(1-ss(0,.80,u))+p0*ss(.40,1,u);m=(SO@eu(pit,0,0).T)[:,2].min();return y1+(y0-y1)*e,-m-.12+.040*S_(np.pi*u)**1.2,pit
    for k,ph in (('L',0),('R',.5)):
        y,zz,pit=pie((f+ph)%1.,k);ob[k]=TOB[k]+np.array([(-.030 if k=='L' else .030),y-.012,zz]);pu[k]=eu(pit,0,0)
    c1=np.cos(tau*f);s1=S_(tau*f);p.T['pelvis']=np.array([.020*S_(tau*f+.35),-.006,-.040+.012*np.cos(tau*2*f+2.2)]);p.g('pelvis',3,2.6*S_(tau*f+.35),-6.5*c1);p.g('spine',1.2,-2.0*S_(tau*f+.2),5.5*c1);p.g('chest',1.6+1.1*np.cos(tau*2*f+1.2),-2.2*S_(tau*f+.1),8.5*c1);p.g('neck',-2,.8*s1,-3.4*c1);p.g('head',-2.2+1.4*np.cos(tau*2*f+.4),1.6*S_(tau*f-.3),-4.0*c1)
    for k,l in (('L',1),('R',-1)): sw=np.cos(tau*f+(0 if k=='L' else np.pi));sl=np.cos(tau*f+(0 if k=='L' else np.pi)-.45);brazo(p,k,sube=-3+2*abs(sw),adel=-23*sw+1,codo=40-12*sl,tor=74,hom=.6,man=(-7*sl,0,0));p.mano(k,1.9+.15*sl)
    extras(p,f,.8,.6);p.g('capa_c1',5+2.2*np.cos(tau*2*f-.6),2.2*S_(tau*f-.5),0);p.g('capa_c2',4+3.2*np.cos(tau*2*f-1.5),3.*S_(tau*f-1.1),0)
    for k in 'LR': p.g('capa_b1.'+k,3.5+1.8*np.cos(tau*2*f-.8),1.6*S_(tau*f-.6),0);p.g('capa_b2.'+k,3+2.4*np.cos(tau*2*f-1.7),2.2*S_(tau*f-1.2),0)
    p.piernas(ob,pu);return p
def habla(t,T):
    f=t/T;p=Pose();base(p,f,.8);g=lambda c,w:np.exp(-(((f-c+.5)%1-.5)/w)**2)
    a=g(.18,.15);b=g(.52,.13);c=g(.82,.13);bt=S_(tau*f*5)*.5+S_(tau*f*3+1)*.5
    brazo(p,'R',sube=4+10*a+5*c-2*b,adel=10+15*a+9*c+2*b,codo=48+22*a+20*c+6*b+4*bt,tor=6+18*b-16*a-10*c,hom=1+1.5*a,man=(-6*a-5*c+3*bt,0,8*a))
    brazo(p,'L',sube=5+3*a+17*b+6*c,adel=11+3*a+14*b+9*c,codo=46+6*a+20*b+20*c-4*bt,tor=6+18*a-18*b-10*c,hom=1+1.8*b,man=(-7*b-5*c-3*bt,0,-10*b))
    p.mano('R',.75-.62*a-.5*c);p.mano('L',.75-.66*b-.5*c)
    for k,w in (('R',a),('L',b)): p.dedo(k,'index',0,0,0,(4 if k=='R' else -4)*w)
    p.g('spine',.6*c,-1.4*a+1.6*b,-2.4*a+3.0*b);p.g('chest',1.4*c-1.0*a,-1.6*a+1.8*b,-4.0*a+5.0*b);p.g('head',3.4*g(.30,.05)+3.0*g(.66,.05)-2.2*c,3.4*a-4.2*b,3.4*a-4.0*b+1.5*c);p.T['pelvis']=p.T['pelvis']+np.array([-.008*a+.012*b,-.006*c,0]);extras(p,f,1.1);planta(p);return p
def senala(t,T):
    f=t/T;p=Pose();base(p,f,.6);e=env(t,.05,.62,T-.62,T-.03);pk=(np.exp(-((t-1.05)/.13)**2)+np.exp(-((t-1.55)/.13)**2)+.8*np.exp(-((t-2.75)/.14)**2))*e;mi=env(t,.12,.55,1.75,2.15)*1.+.0
    brazo(p,'L',**mezcla({**D0,**suelto(p,'L',f)},{**D0,'sube':33+3*pk,'adel':20+4*pk,'codo':16-9*pk,'tor':66,'hom':2,'man':(-3,-6,0)},e));brazo(p,'R',**mezcla({**D0,**suelto(p,'R',f,.9)},{**D0,'sube':7,'adel':6,'codo':40,'tor':52,'hom':1},e))
    p.mano('R',1.05);w=e;p.mano('L',.95*(1-w));p.dedo('L','index',2*w,3*w,2*w,-14*w);p.dedo('L','middle',72*w,82*w,55*w);p.dedo('L','ring',76*w,84*w,58*w);p.dedo('L','thumb',26*w,34*w,24*w)
    p.g('spine',0,3*e,4*e);p.g('chest',1.5*e,3.5*e,8*e);p.g('neck',2*mi,0,7*mi);p.g('head',5*mi-1*e+2.5*pk,-3*e+3*mi,19*mi-5*(e-mi));p.T['pelvis']=p.T['pelvis']+np.array([.020*e,-.004*e,-.004*e]);extras(p,f);planta(p);return p
CL=dict(quieto=(quieto,6.0),saluda=(saluda,2.9),camina=(camina,1.0),habla=(habla,5.0),senala=(senala,3.6))
def muestrea(fn,T,fps=24):
    n=int(round(T*fps));Q=np.zeros((n+1,len(HU),4));Tr=np.zeros((n+1,3));PS=[fn(i/n*T,T) for i in range(n+1)]
    for i,p in enumerate(PS):
        Tr[i]=p.T.get('pelvis',np.zeros(3))
        for h in HU: Q[i,ID[h]]=quat(p.R[h])
    # péndulo de la brújula: resorte amortiguado movido por la pelvis
    acx=np.gradient(np.gradient(np.r_[Tr[:-1,0]]*1.))*fps*fps;gy=np.array([np.degrees(np.arctan2(p.R['pelvis'][1,0],p.R['pelvis'][0,0])) for p in PS[:-1]]);acy=np.gradient(np.gradient(np.r_[Tr[:-1,1]]*1.))*fps*fps+np.gradient(np.gradient(gy))*fps*fps*.0038;a=np.zeros(2);v=np.zeros(2);sal=np.zeros((n,2));dt=1/fps/8
    for rep in range(4):
        for i in range(n):
            for _ in range(8): fz=np.array([acy[i],acx[i]])*(3.0)-a*95-v*3.2;v+=fz*dt;a+=v*dt
            sal[i]=a
    sal=np.clip(sal,-.42,.42);sal=np.r_[sal,sal[:1]]
    for i,p in enumerate(PS):
        x_,y_=np.degrees(sal[i]);x_=min(x_,4)*1.;R0=p.R['pelvis'];inv=R0.T;Rm=inv@eu(x_*.55-1.5,-y_*.6,0) if True else 0;Q[i,ID['cadena1']]=quat(Rm);Q[i,ID['cadena2']]=quat(eu(x_*.3,-y_*.3,0));Q[i,ID['brujula']]=quat(eu(x_*.35,-y_*.45,y_*.4))
    for i in range(1,n+1): s=np.sign((Q[i]*Q[i-1]).sum(-1));s[s==0]=1;Q[i]*=s[:,None]
    return np.arange(n+1)/fps,Q,Tr
AN={k:muestrea(f,T) for k,(f,T) in CL.items()};pickle.dump(dict(HU=HU,POS=POS,B=B,AN=AN),open('p6.pkl','wb'))
# ================= escribe GLB
G=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1);bin_=bytearray();bv=[];ac=[]
def buf(a,tipo,comp,tgt=None,mm=False):
    a=np.ascontiguousarray(a);
    while len(bin_)%4: bin_.append(0)
    v=dict(buffer=0,byteOffset=len(bin_),byteLength=a.nbytes);
    if tgt: v['target']=tgt
    bv.append(v);bin_.extend(a.tobytes());d=dict(bufferView=len(bv)-1,componentType=comp,count=len(a),type=tipo)
    if mm: d['min']=np.atleast_1d(a.min(0)).tolist();d['max']=np.atleast_1d(a.max(0)).tolist()
    ac.append(d);return len(ac)-1
at=dict(POSITION=buf(G(V).astype('f4'),'VEC3',5126,34962,True),NORMAL=buf(G(N).astype('f4'),'VEC3',5126,34962),TEXCOORD_0=buf(U.astype('f4'),'VEC2',5126,34962),JOINTS_0=buf(J.astype('u1'),'VEC4',5121,34962),WEIGHTS_0=buf(W.astype('f4'),'VEC4',5126,34962));ind=buf(F.astype('u4').ravel(),'SCALAR',5125,34963)
nodes=[];
for h in HU: p,x=B[h];r=np.array(x)-(np.array(B[p][1]) if p else 0);nodes.append(dict(name=h,translation=G(r).tolist()))
nodes[0]['translation']=G(POS[0]-np.array([0,0,-1.])).tolist()     # los pies quedan en y = 0
for i,h in enumerate(HU):
    if B[h][0]: nodes[ID[B[h][0]]].setdefault('children',[]).append(i)
ibm=np.repeat(np.eye(4)[None],len(HU),0);ibm[:,3,:3]=-G(POS);ib=buf(ibm.astype('f4'),'MAT4',5126)
nodes.append(dict(name='QoriBot',mesh=0,skin=0));nodes.append(dict(name='Escena',children=[0,len(nodes)-1]))
anim=[]
for k,(t,Q,Tr) in AN.items():
    ti=buf(t.astype('f4'),'SCALAR',5126,None,True);sa=[];ch=[]
    for h in HU:
        q=Q[:,ID[h]]
        if np.abs(q-np.array([1,0,0,0])).max()<2e-4: continue
        o=np.c_[q[:,1],q[:,3],-q[:,2],q[:,0]];sa.append(dict(input=ti,output=buf(o.astype('f4'),'VEC4',5126),interpolation='LINEAR'));ch.append(dict(sampler=len(sa)-1,target=dict(node=ID[h],path='rotation')))
    r=G(POS[ID['pelvis']]-POS[0]);sa.append(dict(input=ti,output=buf((r+G(Tr)).astype('f4'),'VEC3',5126),interpolation='LINEAR'));ch.append(dict(sampler=len(sa)-1,target=dict(node=ID['pelvis'],path='translation')));anim.append(dict(name=k,samplers=sa,channels=ch))
ims=[]
for f in ('t_color.png','t_orm.png','t_emi.png'):
    d=open(f,'rb').read()
    while len(bin_)%4: bin_.append(0)
    bv.append(dict(buffer=0,byteOffset=len(bin_),byteLength=len(d)));bin_.extend(d);ims.append(dict(bufferView=len(bv)-1,mimeType='image/png',name=f[2:-4]))
j=dict(asset=dict(version='2.0',generator='QORI AI · tools/qoribot3d',copyright='QORI AI. Malla base generada con Tencent Hunyuan3D-2, modificada por QORI AI.'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=[dict(name='QoriBot',primitives=[dict(attributes=at,indices=ind,material=0)])],skins=[dict(joints=list(range(len(HU))),inverseBindMatrices=ib,skeleton=0)],
 materials=[dict(name='QoriBot',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1,roughnessFactor=1),occlusionTexture=dict(index=1,strength=.8),emissiveTexture=dict(index=2),emissiveFactor=[1,1,1],doubleSided=False)],textures=[dict(source=i,sampler=0) for i in range(3)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=ims,animations=anim,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=0)])
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((4-len(js)%4)%4)
open('qoribot_raw.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\0')+bytes(bin_));import os;print('GLB sin comprimir',os.path.getsize('qoribot_raw.glb')//1024,'KB')
