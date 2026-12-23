"""Paso 4: coloca las piezas, normales con cantos, esqueleto, pesos, animaciones y GLB. Los huesos no llevan giro de reposo: cada giro de la animación es directamente el giro en los ejes
del personaje (x: su izquierda, y: atrás, z: arriba). Al escribir se pasa a glTF (Y arriba)."""
import numpy as np,pickle,json,struct,os
from geo2 import nz;from normales import norm_pieza
D=pickle.load(open('m2.pkl','rb'));PR,IN,EX=D['PR'],D['IN'],D['EX'];K_=1/435.;w_=lambda p:np.asarray(p,float)*K_-np.array([0,0,1.]);HT=62*K_
def ss(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
M0=EX['MN'];ES=np.array([-1.,1,1]);MN={'L':dict(w=w_(M0['w']),d=M0['d'],N=M0['N'],J={q:w_(j) for q,j in M0['J'].items()})};MN['R']=dict(w=MN['L']['w']*ES,d=M0['d']*ES,N=M0['N']*ES,J={q:j*ES for q,j in MN['L']['J'].items()})
# ================= huesos: nombre → (padre, posición)
B={};B['root']=(None,(0,0,-1.));t_=lambda *p:tuple(w_(p));B['pelvis']=('root',t_(0,-5,322));B['spine']=('pelvis',t_(0,-6,366));B['chest']=('spine',t_(0,-5,424));B['neck']=('chest',t_(0,0,512));B['head']=('neck',t_(0,2,548))
for k,h in (('ojo_L','ojo.L'),('ojo_R','ojo.R'),('boca','boca')): B[h]=('head',tuple(w_(EX['ojos'][k])))
for h,p in EX['PLU'].items(): B[h]=('head',tuple(w_(p)))
for k,l in (('L',1),('R',-1)):
    e=np.array([l,1,1.]);p_=lambda v:tuple(w_(np.asarray(v,float)*e));B['shoulder.'+k]=('chest',p_((44,2,474)));B['upperarm.'+k]=('shoulder.'+k,p_(EX['SHO']));B['forearm.'+k]=('upperarm.'+k,p_(EX['COD']));B['hand.'+k]=('forearm.'+k,tuple(MN[k]['w']))
    for q in ('thumb','index','middle','ring'):
        for i in range(3): B[f'{q}{i+1}.{k}']=('hand.'+k if i==0 else f'{q}{i}.{k}',tuple(MN[k]['J'][q][i]))
    B['thigh.'+k]=('pelvis',p_((68,-3,290)));B['shin.'+k]=('thigh.'+k,p_((81,1,177)));B['foot.'+k]=('shin.'+k,p_((98,9,62)))
    B['capa_f.'+k]=('chest',p_((62,-44,500)));B['capa_s.'+k]=('chest',p_(EX['SHO']));B['capa_b1.'+k]=('chest',p_((80,52,500)));B['capa_b2.'+k]=('capa_b1.'+k,p_((132,100,392)))
B['capa_c1']=('chest',t_(0,76,505));B['capa_c2']=('capa_c1',t_(0,112,392));A0,A1,A2=EX['cad'];B['cadena1']=('pelvis',tuple(w_(A0+[0,0,13])));B['cadena2']=('cadena1',tuple(w_(A0-[1,1,12])));B['brujula']=('cadena2',tuple(w_(A2-[1,0,10])))
HU=list(B);ID={h:i for i,h in enumerate(HU)};POS=np.array([B[h][1] for h in HU],float)
# ================= vértices finales
CP=EX['capa'];PES=dict(peto='chest',marco_g='chest',marco_g2='chest',gema='chest',abdomen='spine',costilla0='chest',costilla1='chest',costilla2='spine',costilla3='spine',cinto='pelvis',cinto_b='pelvis',tacha='pelvis',trabilla='pelvis',dorso='chest')
AL={'cadena0':'cadena1','cadena1':'cadena2','cadena2':'cadena2','codo.L':'upperarm.L','codo.R':'upperarm.R','embozo':'chest'}
def p_capa(u,t):
    W=np.zeros((len(u),len(HU)));ph=np.interp(u,CP['u'],CP['g']);ab=np.where(ph>180,360-ph,ph);L=ph<180;w0=1-ss(.05,.50,t);h_=np.stack([np.interp(ab,[0,48,88,132,180],np.eye(5)[i]) for i in range(5)],1);h_=h_*h_*(3-2*h_);h_/=h_.sum(1,keepdims=True);b2=ss(.45,.92,t);W[:,ID['chest']]=w0+(1-w0)*h_[:,0]
    for kk,m in (('L',L),('R',~L)): r=(1-w0)*m;W[:,ID['capa_f.'+kk]]+=r*h_[:,1];W[:,ID['capa_s.'+kk]]+=r*h_[:,2];W[:,ID['capa_b1.'+kk]]+=r*h_[:,3]*(1-b2);W[:,ID['capa_b2.'+kk]]+=r*h_[:,3]*b2
    W[:,ID['capa_c1']]=(1-w0)*h_[:,4]*(1-b2);W[:,ID['capa_c2']]=(1-w0)*h_[:,4]*b2;return W
def pesos(nm,h,V,q):
    n=len(V);W=np.zeros((n,len(HU)));h='torso' if h.startswith('torso') else h
    if h=='capa':
        if nm=='capa': W=p_capa(q[:,0],q[:,1])
        elif nm=='cordon': W=p_capa(q[:,0],np.ones(n))
        else:
            hm=CP['hem'];s=((V[:,None,:]-hm[None])**2).sum(-1).argmin(1) if nm=='flecos' else np.full(n,((V.mean(0)+[0,0,18]-hm)**2).sum(-1).argmin());W=p_capa(CP['u'][s],np.ones(n))
    elif h=='torso' and nm not in PES: z=V[:,2];a=ss(352,374,z);b=ss(394,428,z);W[:,ID['pelvis']]=1-a;W[:,ID['spine']]=a*(1-b);W[:,ID['chest']]=a*b
    else:
        h=PES.get(nm,h) if h=='torso' else h
        if h.startswith('rodilla.'): W[:,ID['thigh'+h[7:]]]=.5;W[:,ID['shin'+h[7:]]]=.5
        elif h.startswith('cadera.'): W[:,ID['thigh'+h[6:]]]=.5;W[:,ID['pelvis']]=.5
        else: W[:,ID[AL.get(h,h)]]=1
    i=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,i,1);return i,w/w.sum(1,keepdims=True)
CARA=('ojo_L','ojo_R','boca');LUZ=('lente','luz');G_={0:[],1:[],2:[],5:[]};n0={0:0,1:0,2:0,5:0}      # la cara va aparte: color puro, sin textura, luces ni recortes
# caras que nunca se ven: tapadas por piezas del mismo hueso (se mueven juntas, así que siguen tapadas en cualquier pose)
import trimesh;from trimesh.ray.ray_pyembree import RayMeshIntersector
GR={};DI=np.random.default_rng(3).normal(size=(72,3));DI/=np.linalg.norm(DI,axis=1,keepdims=True);OCU={}
for i,(nm,R,t,h) in enumerate(IN):
    hh=PES.get(nm,h) if h.startswith('torso') else AL.get(h,h)
    if nm in CARA or h=='capa' or h.startswith(('torso','cadera','rodilla')) and nm not in PES: continue
    GR.setdefault('pelvis' if hh in('pelvis',) else hh,[]).append(i)
for hh,L in GR.items():
    VV=[];FF=[];b=0;ini=[]
    for i in L: nm,R,t,h=IN[i];v=PR[nm]['V']@R.T+t;f=PR[nm]['F'];f=f if np.linalg.det(R)>0 else f[:,::-1];VV.append(v);FF.append(f+b);b+=len(v);ini.append(len(f))
    VV,FF=np.vstack(VV),np.vstack(FF);RI=RayMeshIntersector(trimesh.Trimesh(VV,FF,process=False));T3=VV[FF];n_=np.cross(T3[:,1]-T3[:,0],T3[:,2]-T3[:,0]);n_/=np.maximum(np.linalg.norm(n_,axis=1,keepdims=True),1e-9);ve=np.linalg.norm(np.cross(T3[:,1]-T3[:,0],T3[:,2]-T3[:,0]),axis=1)/2>110.      # las caras grandes se conservan siempre
    for ip,pb in enumerate([(1/3,1/3,1/3)]+[((i+.08)/7.24,(j_+.08)/7.24,(7-i-j_+.08)/7.24) for i in range(8) for j_ in range(8-i)]):
        o=(T3*np.array(pb)[None,:,None]).sum(1)+n_*.25
        for d in DI[:28 if ip else 72]:
            k=np.nonzero(~ve)[0]
            if not len(k): break
            dv=n_[k]*1.01+d;dv/=np.linalg.norm(dv,axis=1,keepdims=True);ve[k[~RI.intersects_any(o[k],dv)]]=True
    for i,a,b in zip(L,np.cumsum([0]+ini[:-1]),np.cumsum(ini)): OCU[i]=ve[a:b]
print('caras siempre tapadas que se quitan',sum((~v).sum() for v in OCU.values()))
for i_,(nm,R,t,h) in enumerate(IN):
    p=PR[nm];V=p['V']@R.T+t;F=p['F'] if np.linalg.det(R)>0 else p['F'][:,::-1];N,ok=norm_pieza(p,V,F,R);k_=OCU.get(i_,np.ones(len(F),bool));N=N[np.repeat(k_[ok],3)];F=F[ok&k_];g=1 if nm=='gema' else 2 if nm in LUZ else 5 if nm in CARA else 0;C=F.ravel();cl=np.c_[C,np.round(N*300)].astype(int);_,iu,iv=np.unique(cl,axis=0,return_index=True,return_inverse=True);j,w=pesos(nm,h,V,p['q']);G_[g].append((w_(V[C[iu]]),N[iu],p['uv'][C[iu]],j[C[iu]],w[C[iu]],iv.ravel().reshape(-1,3)+n0[g]));n0[g]+=len(iu)
G_={k:[np.vstack(x) for x in zip(*L)] for k,L in G_.items()};V,N,U,J,W,F=G_[0];print('caras',sum(len(g[5]) for g in G_.values()),'vértices',len(V),'huesos',len(HU))
# halos de ojos y boca, y brillo del cristal
def junta(pre):
    HV=[];HA=[];HF=[];HJ=[];b=0
    for k,o in EX.items():
        if k.startswith(pre): HV.append(w_(o['V']));HA.append(o['a']);HF.append(o['F']+b);HJ.append(np.full(len(o['V']),ID[o['h']]));b+=len(o['V'])
    return np.vstack(HV),np.concatenate(HA),np.vstack(HF),np.concatenate(HJ)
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
for k in 'LR': m_=(J[np.arange(len(J)),W.argmax(1)]==ID['foot.'+k])&(V[:,2]<-.985);q_=V[m_]-TOB[k];q_[:,2]=-HT;SUELA[k]=q_[np.random.default_rng(0).permutation(len(q_))]
def brazo(p,k,sube=0,adel=0,codo=0,codo_l=0,tor=0,hom=0,man=(0,0,0)):
    """sube: aparta/levanta de lado; adel: hacia adelante; codo: flexión al frente; codo_l: flexión hacia arriba de lado; tor: giro del antebrazo (+ palma hacia adentro)"""
    l=1 if k=='L' else -1;u=nz(EX['dA']*[l,1,1]);p.g('shoulder.'+k,0,-l*(sube*.14+hom),0);p.R['upperarm.'+k]=eu(-adel,0,0)@eu(0,-l*sube*.86,0)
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
    r=S_(tau*f*2+ph);q=S_(tau*f+ph);return dict(sube=-11+1.6*r*am,adel=4+1.8*q*am,codo=11+2.6*S_(tau*f*2+ph-.6)*am,tor=38+3*q*am,hom=.9*r*am,man=(2*q*am,0,0))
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
    brazo(p,'L',**{**D0,**mezcla({**D0,**suelto(p,'L',f)},{**D0,'sube':-6,'adel':6,'codo':22,'tor':44,'hom':1},e)})
    brazo(p,'R',**mezcla({**D0,**suelto(p,'R',f,.9)},{**D0,'sube':34,'adel':10,'codo':8,'codo_l':84+18*o,'tor':-4,'hom':3,'man':(0,-12*o2-2,0)},e));p.mano('L',1.);p.mano('R',.95*(1-e)-.10*e)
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
            y0=-a+2*a*u;pit=-12*(1-ss(0,.18,u))+21*ss(.60,1.06,u);R=eu(pit,0,0);pv=tal if pit<0 else pun;w=np.array([0,y0,0])+pv;A=w-R@pv;m=(SO@R.T)[:,2].min();return A[1],-m-HT,pit      # y del tobillo, altura extra, giro
        if q<st: return apoyo(q/st)
        u=(q-st)/(1-st);y1,z1,p1=apoyo(1.);y0,z0,p0=apoyo(0.);e=u*u*(3-2*u)*.62+u*.38;pit=p1*(1-ss(0,.80,u))+p0*ss(.40,1,u);m=(SO@eu(pit,0,0).T)[:,2].min();return y1+(y0-y1)*e,-m-HT+.040*S_(np.pi*u)**1.2,pit
    for k,ph in (('L',0),('R',.5)):
        y,zz,pit=pie((f+ph)%1.,k);ob[k]=TOB[k]+np.array([(-.030 if k=='L' else .030),y-.012,zz]);pu[k]=eu(pit,0,0)
    c1=np.cos(tau*f);s1=S_(tau*f);p.T['pelvis']=np.array([.020*S_(tau*f+.35),-.006,-.019+.010*np.cos(tau*2*f+2.2)]);p.g('pelvis',3,2.6*S_(tau*f+.35),-6.5*c1);p.g('spine',1.2,-2.0*S_(tau*f+.2),5.5*c1);p.g('chest',1.6+1.1*np.cos(tau*2*f+1.2),-2.2*S_(tau*f+.1),8.5*c1);p.g('neck',-2,.8*s1,-3.4*c1);p.g('head',-2.2+1.4*np.cos(tau*2*f+.4),1.6*S_(tau*f-.3),-4.0*c1)
    for k,l in (('L',1),('R',-1)): sw=np.cos(tau*f+(0 if k=='L' else np.pi));sl=np.cos(tau*f+(0 if k=='L' else np.pi)-.45);brazo(p,k,sube=-13+2*abs(sw),adel=-23*sw+1,codo=40-12*sl,tor=74,hom=.6,man=(-7*sl,0,0));p.mano(k,1.9+.15*sl)
    extras(p,f,.8,.6);p.g('capa_c1',5+2.2*np.cos(tau*2*f-.6),2.2*S_(tau*f-.5),0);p.g('capa_c2',4+3.2*np.cos(tau*2*f-1.5),3.*S_(tau*f-1.1),0)
    for k in 'LR': p.g('capa_b1.'+k,3.5+1.8*np.cos(tau*2*f-.8),1.6*S_(tau*f-.6),0);p.g('capa_b2.'+k,3+2.4*np.cos(tau*2*f-1.7),2.2*S_(tau*f-1.2),0)
    p.piernas(ob,pu);return p
def habla(t,T):
    f=t/T;p=Pose();base(p,f,.8);g=lambda c,w:np.exp(-(((f-c+.5)%1-.5)/w)**2)
    a=g(.18,.15);b=g(.52,.13);c=g(.82,.13);bt=S_(tau*f*5)*.5+S_(tau*f*3+1)*.5
    brazo(p,'R',sube=-7+10*a+5*c-2*b,adel=10+15*a+9*c+2*b,codo=48+22*a+20*c+6*b+4*bt,tor=6+18*b-16*a-10*c,hom=1+1.5*a,man=(-6*a-5*c+3*bt,0,8*a))
    brazo(p,'L',sube=-6+3*a+17*b+6*c,adel=11+3*a+14*b+9*c,codo=46+6*a+20*b+20*c-4*bt,tor=6+18*a-18*b-10*c,hom=1+1.8*b,man=(-7*b-5*c-3*bt,0,-10*b))
    p.mano('R',.75-.62*a-.5*c);p.mano('L',.75-.66*b-.5*c)
    for k,w in (('R',a),('L',b)): p.dedo(k,'index',0,0,0,(4 if k=='R' else -4)*w)
    p.g('spine',.6*c,-1.4*a+1.6*b,-2.4*a+3.0*b);p.g('chest',1.4*c-1.0*a,-1.6*a+1.8*b,-4.0*a+5.0*b);p.g('head',3.4*g(.30,.05)+3.0*g(.66,.05)-2.2*c,3.4*a-4.2*b,3.4*a-4.0*b+1.5*c);p.T['pelvis']=p.T['pelvis']+np.array([-.008*a+.012*b,-.006*c,0]);extras(p,f,1.1);planta(p);return p
def senala(t,T):
    f=t/T;p=Pose();base(p,f,.6);e=env(t,.05,.62,T-.62,T-.03);pk=(np.exp(-((t-1.05)/.13)**2)+np.exp(-((t-1.55)/.13)**2)+.8*np.exp(-((t-2.75)/.14)**2))*e;mi=env(t,.12,.55,1.75,2.15)*1.+.0
    brazo(p,'L',**mezcla({**D0,**suelto(p,'L',f)},{**D0,'sube':21+3*pk,'adel':20+4*pk,'codo':16-9*pk,'tor':66,'hom':2,'man':(-3,-6,0)},e));brazo(p,'R',**mezcla({**D0,**suelto(p,'R',f,.9)},{**D0,'sube':-4,'adel':6,'codo':36,'tor':46,'hom':1},e))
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
FPS=dict(quieto=10,habla=14,saluda=24,camina=24,senala=20);AN={k:muestrea(f,T,FPS[k]) for k,(f,T) in CL.items()};pickle.dump(dict(HU=HU,POS=POS,B=B,AN=AN),open('p6.pkl','wb'))
# ================= escribe GLB
G=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1);bin_=bytearray();bv=[];ac=[]
def buf(a,tipo,comp,tgt=None,mm=False):
    a=np.ascontiguousarray(a)
    while len(bin_)%4: bin_.append(0)
    v=dict(buffer=0,byteOffset=len(bin_),byteLength=a.nbytes)
    if tgt: v['target']=tgt
    bv.append(v);bin_.extend(a.tobytes());d=dict(bufferView=len(bv)-1,componentType=comp,count=len(a),type=tipo)
    if mm: d['min']=np.atleast_1d(a.min(0)).tolist();d['max']=np.atleast_1d(a.max(0)).tolist()
    ac.append(d);return len(ac)-1
pri=[]
for g in (0,1,2): V_,N_,U_,J_,W_,F_=G_[g];pri.append(dict(attributes=dict(POSITION=buf(G(V_).astype('f4'),'VEC3',5126,34962,True),NORMAL=buf(G(N_).astype('f4'),'VEC3',5126,34962),TEXCOORD_0=buf(U_.astype('f4'),'VEC2',5126,34962),JOINTS_0=buf(J_.astype('u1'),'VEC4',5121,34962),WEIGHTS_0=buf(W_.astype('f4'),'VEC4',5126,34962)),indices=buf(F_.astype('u4').ravel(),'SCALAR',5125,34963),material=g))
V_,N_,U_,J_,W_,F_=G_[5];pri.append(dict(attributes=dict(POSITION=buf(G(V_).astype('f4'),'VEC3',5126,34962,True),JOINTS_0=buf(J_.astype('u1'),'VEC4',5121,34962),WEIGHTS_0=buf(W_.astype('f4'),'VEC4',5126,34962)),indices=buf(F_.astype('u4').ravel(),'SCALAR',5125,34963),material=5))
for mt,pre in ((3,'halo_'),(4,'brillo_')):
    V_,a,HF,HJ=junta(pre);j_=np.zeros((len(V_),4),'u1');j_[:,0]=HJ;w4=np.zeros((len(V_),4),'f4');w4[:,0]=1;pri.append(dict(attributes=dict(POSITION=buf(G(V_).astype('f4'),'VEC3',5126,34962,True),COLOR_0=buf(np.c_[np.ones((len(a),3)),a].astype('f4'),'VEC4',5126,34962),JOINTS_0=buf(j_,'VEC4',5121,34962),WEIGHTS_0=buf(w4,'VEC4',5126,34962)),indices=buf(HF.astype('u4').ravel(),'SCALAR',5125,34963),material=mt))
nodes=[]
for h in HU: p,x=B[h];r=np.array(x)-(np.array(B[p][1]) if p else 0);nodes.append(dict(name=h,translation=G(r).tolist()))
nodes[0]['translation']=G(POS[0]-np.array([0,0,-1.])).tolist()     # los pies quedan en y = 0
for i,h in enumerate(HU):
    if B[h][0]: nodes[ID[B[h][0]]].setdefault('children',[]).append(i)
ibm=np.repeat(np.eye(4)[None],len(HU),0);ibm[:,3,:3]=-G(POS);ib=buf(ibm.astype('f4'),'MAT4',5126)
nodes.append(dict(name='QoriBot',mesh=0,skin=0));nodes.append(dict(name='Escena',children=[0,len(nodes)-1]));anim=[]
for k,(t,Q,Tr) in AN.items():
    ti=buf(t.astype('f4'),'SCALAR',5126,None,True);sa=[];ch=[]
    for h in HU:
        q=Q[:,ID[h]]
        if np.abs(q-np.array([1,0,0,0])).max()<6e-4: continue
        o=np.c_[q[:,1],q[:,3],-q[:,2],q[:,0]];sa.append(dict(input=ti,output=buf(o.astype('f4'),'VEC4',5126),interpolation='LINEAR'));ch.append(dict(sampler=len(sa)-1,target=dict(node=ID[h],path='rotation')))
    r=G(POS[ID['pelvis']]-POS[0]);sa.append(dict(input=ti,output=buf((r+G(Tr)).astype('f4'),'VEC3',5126),interpolation='LINEAR'));ch.append(dict(sampler=len(sa)-1,target=dict(node=ID['pelvis'],path='translation')));anim.append(dict(name=k,samplers=sa,channels=ch))
ims=[]
for f in ('t_color.png','t_orm.png','t_normal.png','t_emi.png'):
    d=open(f,'rb').read()
    while len(bin_)%4: bin_.append(0)
    bv.append(dict(buffer=0,byteOffset=len(bin_),byteLength=len(d)));bin_.extend(d);ims.append(dict(bufferView=len(bv)-1,mimeType='image/png',name=f[2:-4]))
lin=lambda s:[((int(s[i:i+2],16)/255)**2.2) for i in(0,2,4)]
j=dict(asset=dict(version='2.0',generator='QORI AI · tools/qoribot3d',copyright='© QORI AI. QoriBot: modelo original hecho a partir de los renders de QORI AI.'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=[dict(name='QoriBot',primitives=pri)],skins=[dict(joints=list(range(len(HU))),inverseBindMatrices=ib,skeleton=0)],
 materials=[dict(name='QoriBot',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1,roughnessFactor=1),occlusionTexture=dict(index=1,strength=.9),normalTexture=dict(index=2,scale=1.),emissiveTexture=dict(index=3),emissiveFactor=[1,1,1]),
  dict(name='Cristal',pbrMetallicRoughness=dict(baseColorFactor=lin('ffb32a')+[1],baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.06),emissiveTexture=dict(index=3),emissiveFactor=lin('ffa41c')),
  dict(name='Luz',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.18),normalTexture=dict(index=2,scale=1.),emissiveTexture=dict(index=3),emissiveFactor=[1,1,1]),
  dict(name='Halo',pbrMetallicRoughness=dict(baseColorFactor=[.0,.62,.90,1],metallicFactor=0,roughnessFactor=1),alphaMode='BLEND',extensions=dict(KHR_materials_unlit={})),
  dict(name='BrilloCristal',pbrMetallicRoughness=dict(baseColorFactor=[1,.45,.04,1],metallicFactor=0,roughnessFactor=1),alphaMode='BLEND',extensions=dict(KHR_materials_unlit={})),
  dict(name='Cara',pbrMetallicRoughness=dict(baseColorFactor=lin('1ce9ff')+[1],metallicFactor=0,roughnessFactor=1),extensions=dict(KHR_materials_unlit={}))],
 extensionsUsed=['KHR_materials_unlit'],textures=[dict(source=i,sampler=0) for i in range(4)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],images=ims,animations=anim,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=0)])
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_);js=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*((4-len(js)%4)%4)
open('qoribot_raw.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bin_))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bin_),b'BIN\0')+bytes(bin_));print('GLB sin comprimir',os.path.getsize('qoribot_raw.glb')//1024,'KB')
