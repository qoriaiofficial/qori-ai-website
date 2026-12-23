"""Paso 1: todas las piezas de QoriBot, modeladas desde cero con las medidas tomadas de los 4 renders."""
from geo2 import *;import pickle,manifold3d as mf
KU=dict(costilla0=[1.05,1]);PR={};IN=[];EX={};ESP=np.diag([-1.,1,1]);I3=np.eye(3)
def pon(n,m,hueso,par=False,ang=55,esc=1.):
    PR[n]=dict(V=m.V,F=m.F,M=m.M,W=m.W,q=m.q,ang=ang,esc=esc,uvp=m.uvp*KU.get(n,1.))
    if par: IN.append((n,I3,np.zeros(3),hueso+'.L'));IN.append((n,ESP,np.zeros(3),hueso+'.R'))
    elif hueso: IN.append((n,I3,np.zeros(3),hueso))
def inst(n,R,t,hueso): IN.append((n,np.asarray(R,float),np.asarray(t,float),hueso))
def ambos(n,R,t,h): inst(n,R,t,h+'.L');inst(n,ESP@R,ESP@np.asarray(t,float),h+'.R')
Z=lambda y:945.-y
# ============================================================ CASCO
cas=[(191.4,.6,548,546),(192.4,26,574,518),(196,54,592,497),(203,75,604,481),(212,90,613,467),(225,102,625,455),(240,110.5,634,445),(260,117.5,644,436),(280,121,650,431),(300,122,654,428),(320,121.5,656,428),(340,119.5,656.5,432),(358,114.5,655,439),(372,106,650,450),(383,94,641,465),(391,78,627,485),(396,57,604,510),(398.2,30,582,535),(398.8,.6,560,558)]
CA=Cuerpo([(Z(y)*1.0+(2.5 if y<220 else 0),a*(1.012+.03*min(max((y-300)/90,0),1)),(545-f)*1.035-1,(545-b)*1.04+1,0,2.35) for y,a,f,b in cas]);CC=np.array([0,4.,645])
R=CA.malla(36,92);oo=mf.Manifold(mf.Mesh(np.asarray(R.V,'f4'),np.asarray(R.F,'u4')))
def vis(e,n=72): t=np.arange(n)/n*2*np.pi;p=2/3.5;return np.c_[(102+e)*np.sign(np.cos(t))*np.abs(np.cos(t))**p,636+(59+e)*np.sign(np.sin(t))*np.abs(np.sin(t))**p]
def fre(xz,d): P=CA.rayo(np.c_[xz[:,0]*.0,np.full(len(xz),4.),xz[:,1]*0+645],np.c_[xz[:,0],np.full(len(xz),-95.),xz[:,1]-645]);z=xz[:,1];a,b,yc,xc,n=CA.sec(z);y=yc-b*np.maximum(1-np.abs(xz[:,0]/a)**n,0)**(1/n);return np.c_[xz[:,0],y+d,z]
def cubre(anillos):
    n=len(anillos[0]);V=np.vstack(anillos);F=[];j=np.arange(n);k=(j+1)%n
    for i in range(len(anillos)-1): F+=[np.c_[i*n+j,i*n+k,(i+1)*n+k],np.c_[i*n+j,(i+1)*n+k,(i+1)*n+j]]
    c=len(V);V=np.r_[V,[anillos[0].mean(0)],[anillos[-1].mean(0)]];F+=[np.c_[np.full(n,c),k,j],np.c_[np.full(n,c+1),(len(anillos)-1)*n+j,(len(anillos)-1)*n+k]];return Ma(V,np.vstack(F)).fuera()
ex=vis(16.5);fu=ex.copy();r0=np.c_[fu[:,0],np.full(72,-190.),fu[:,1]];r1=fre(ex,-3.2);r2=fre(vis(3.2),7.);r3=fre(vis(0),9.5);r4=np.c_[vis(-1)[:,0],np.full(72,-18.),vis(-1)[:,1]];r4[:,1]=np.maximum(r3[:,1]+16,-40)
c=cubre([r0,r1,r2,r3,r4]);c=mf.Manifold(mf.Mesh(np.asarray(c.V,'f4'),np.asarray(c.F,'u4')));m=(oo-c).to_mesh();V=np.asarray(m.vert_properties[:,:3],float);F=np.asarray(m.tri_verts,int);ce=V[F].mean(1);fu=CA.f(ce);nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
dentro=fu<.990;dep=(V[:,1]-fre(V[:,[0,2]],0)[:,1])[F].max(1);hondo=dentro&(dep>11)&(ce[:,1]<0);print('casco',len(F),'hondo',hondo.sum())
pon('casco',Ma(V,F,np.where(hondo,'negro','crema').astype(object),np.where(dentro&~hondo,.3,1.)),'head',ang=38,esc=1.08);NC=CA.nor(V,1.2)
# normales exactas: cáscara analítica, chaflán del visor suavizado a lo largo del borde
from scipy.spatial import cKDTree
ar_=np.linalg.norm(nn,axis=1);fnn=nn/np.maximum(ar_,1e-9)[:,None];chf=dentro&~hondo;NK=np.repeat(fnn[:,None],3,1);NK[~dentro]=NC[F[~dentro]]
cc_=ce[chf];tr=cKDTree(cc_);wv=np.unique(F[chf]);sm={}
for v_ in wv: k_=tr.query_ball_point(V[v_],20.);d2=((cc_[k_]-V[v_])**2).sum(1);sm[v_]=nz((fnn[chf][k_]*(ar_[chf][k_]*np.exp(-d2/72.))[:,None]).sum(0))
for f_ in np.nonzero(chf)[0]: NK[f_]=[sm[v_] for v_ in F[f_]]
PR['casco'].update(NK=NK)
# cristal del visor
def crist(x,z): e=(np.abs(x/102)**3.5+np.abs((z-636)/59)**3.5)**(1/3.5);return fre(np.c_[x,z],0)[:,1]+2.2+4.6*e**5
n=9;t=np.arange(56)/56*2*np.pi;p=2/3.5;Vx=[(0,636)];
for i in range(1,n+1): r=(i/n)**.8*1.02;Vx+=[(102*r*np.sign(np.cos(a))*abs(np.cos(a))**p,636+59*r*np.sign(np.sin(a))*abs(np.sin(a))**p) for a in t]
Vx=np.array(Vx);F=[(0,1+j,1+(j+1)%56) for j in range(56)]
for i in range(n-1):
    for j in range(56): a,b=1+i*56+j,1+i*56+(j+1)%56;F+=[(a,a+56,b+56),(a,b+56,b)]
V=np.c_[Vx[:,0],crist(Vx[:,0],Vx[:,1]),Vx[:,1]];m=Ma(V,F,'visor');nn=np.cross(V[F[0][1]]-V[0],V[F[0][2]]-V[0]);m.F=m.F if nn[1]<0 else m.F[:,::-1];pon('visor',m,'head',ang=80,esc=.55)
def cinta(P,w,nom,h,cer=7):
    """trazo luminoso de ancho w con puntas redondas sobre el cristal"""
    P=np.asarray(P,float);T=nz(np.gradient(P,axis=0));N=np.c_[-T[:,1],T[:,0]];o=np.r_[P+N*w/2,[P[-1]+w/2*(T[-1]*np.sin(a)+N[-1]*np.cos(a)) for a in np.linspace(0,np.pi,cer+2)[1:-1]],(P-N*w/2)[::-1],[P[0]-w/2*(T[0]*np.sin(a)+N[0]*np.cos(a)) for a in np.linspace(0,np.pi,cer+2)[1:-1]]]
    S=lambda a,b,h:np.c_[a,crist(a,b)-h,b];m=placa(o,S,1.6,3.6,.7,5.5,'cian');pon(nom,m,h,ang=60,esc=.6)
    # halo suave: contornos paralelos al trazo que se apagan hacia afuera
    V=[];A=[]
    for r_,al in ((.4,.60),(w/2,.60),(w/2+1.6,.40),(w/2+4.2,.19),(w/2+7.4,.07),(w/2+12,0.)):
        q=np.r_[P+N*r_,[P[-1]+r_*(T[-1]*np.sin(a)+N[-1]*np.cos(a)) for a in np.linspace(0,np.pi,cer+2)[1:-1]],(P-N*r_)[::-1],[P[0]-r_*(T[0]*np.sin(a)+N[0]*np.cos(a)) for a in np.linspace(0,np.pi,cer+2)[1:-1]]];V.append(np.c_[q[:,0],crist(q[:,0],q[:,1])-2.6,q[:,1]]);A.append(np.full(len(q),al))
    k=len(q);jj=np.arange(k);kk=(jj+1)%k;F=np.vstack([np.r_[np.c_[i*k+jj,i*k+kk,(i+1)*k+kk],np.c_[i*k+jj,(i+1)*k+kk,(i+1)*k+jj]] for i in range(5)]);V=np.vstack(V);nn_=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]).sum(0);F=F if nn_[1]<0 else F[:,::-1];EX['halo_'+nom]=dict(V=V,F=F,a=np.concatenate(A),h=h)
for s,k in ((1,'L'),(-1,'R')): t=np.linspace(np.pi,0,15);cinta(np.r_[[(s*55-20,622),(s*55-20,627)],np.c_[s*55-20*np.cos(t)*-1,630+18.5*np.sin(t)],[(s*55+20,627),(s*55+20,622)]],8.6,'ojo_'+k,'ojo.'+k)
u=np.linspace(-1,1,15);cinta(np.c_[u*20.5,596.2+7.6*np.abs(u)**2.1],6.8,'boca','boca')
# banda dorada: frente, corona y nuca
def Sb(a,b,h):
    a,b,h=np.broadcast_arrays(*(np.asarray(v,float) for v in (a,b,h)));f=b/115;P=CA.rayo(np.c_[a,np.full(len(a),4.),np.full(len(a),645.)],np.c_[0*a,-np.cos(f),np.sin(f)]);N=CA.nor(P,1.5);N[:,0]*=.45;return P+nz(N)*np.asarray(h)[:,None]
def bz(y,atras=False): z=Z(y);a,b,yc,xc,n_=CA.sec(z);Y=yc+(b if atras else -b);return np.arctan2(z-645,-(Y-4))*115 if not atras else (np.pi-np.arctan2(z-645,Y-4))*115
G=lambda g:np.radians(g)*115
fr=[(-34,bz(273)),(34,bz(273)),(41.5,bz(266)),(45,bz(246)),(49,bz(222)),(53,bz(200)),(53,G(74)),(46,G(80)),(37,G(84)),(37,G(104)),(37.5,bz(230,1)),(36,bz(262,1)),(36,bz(299,1))];Pf=np.array(fr+[(-a,b) for a,b in fr[::-1][:-2]]+[]);Pf=np.array(fr+[(-a,b) for a,b in fr[:1:-1]])
pon('banda',placa(Pf,Sb,-3,6.5,2.2,10,'oro'),'head',esc=1.1)
mar=lambda x0,x1,y0,y1:[(-x0,y0),(x0,y0),(x1,y1),(-x1,y1)]
f0,f1=bz(261),bz(196);pon('marco_f',placa(np.array(mar(33,38,f0,f1)),Sb,6,11,1.6,10,'oro',huecos=[np.array(mar(28,32.5,f0+5,f1-5))]),'head',esc=1.2)
def motivo(cu,cv,eu,ev):
    q=[[(.95,-1.45),(4.55,-1.45),(4.55,-5.1),(.95,-5.1),(.95,-2.75),(3.15,-2.75),(3.15,-3.9),(2.2,-3.9)],[(.95,3.2),(.95,5.1),(4.55,5.1),(4.55,1.55),(2.3,1.55),(2.3,3.6),(3.35,3.6)],[(1.7,0),(5.,0)],[(0,-.95),(.95,-.95),(.95,.95),(0,.95)]];o=[]
    for l in q:
        for s in (1,-1): o.append([(cu(s*a*eu,b*ev),cv+b*ev) for a,b in l])
    o+=[[(0,cv+1.0*ev),(0,cv+2.4*ev)],[(0,cv-1.*ev),(0,cv-5.*ev)]];return o
cv=(f0+f1)/2;an=lambda x,v:x*(1+.13*v/((f1-f0)/2));pon('greca_f',greca(motivo(an,cv,5.45,(f1-f0-13)/11.4),3.3,Sb,6,10.2,1.1),'head',esc=1.2)
n0,n1=bz(208,1),bz(291,1);pon('marco_n',placa(np.array(mar(32,32,n0,n1)),Sb,6,10.5,1.6,10,'oro',huecos=[np.array(mar(27.5,27.5,n0+4.5,n1-4.5))]),'head',esc=1.1)
cn=(n0+n1)/2;pon('greca_n',greca(motivo(lambda x,v:x,cn,4.9,(n1-n0-12)/11.4),3.0,Sb,6,9.8,1.),'head',esc=1.1)
# soporte escalonado de la nuca
h1,h2,h3,h4=(bz(y,1) for y in (246,258,284,308));k1,k2=bz(322,1),bz(338,1)
esq=[(45,h1),(60,h1),(60,h4),(30,h4),(30,k2),(-30,k2),(-30,h4),(-60,h4),(-60,h1),(-45,h1),(-45,h3),(-38,h3),(-38,h3+9),(38,h3+9),(38,h3),(45,h3)];pon('nuca',placa(np.array(esq),Sb,-2,7.5,2.2,10,'oro'),'head');pon('nuca2',placa(np.array([(21,h4-4),(21,k1+4),(-21,k1+4),(-21,h4-4),(-12,h4-4),(-12,k1-5),(12,k1-5),(12,h4-4)]),Sb,7,10.5,1.2,12,'oro'),'head')
# soporte de plumas
Pt=Sb([0.],[G(92)],[0.])[0];pon('soporte',cajab((41,31,17),3.6,Pt+[0,2,10],rot((1,0,0),-6),'oro',.05)+cajab((29,21,11),2.4,Pt+[0,2,20],rot((1,0,0),-6),'oro',.06),'head')
# audífonos: lado izquierdo, espejo a la derecha
E0=np.array([0,8.,634]);pon('audi',torno([(92,0),(92,54.5),(118,54.5,1,'oro'),(125,54.5,3.4),(130,49,2.),(130,45,1.),(127,44.5,.6,'bronce'),(127,42.6,.6),(131,42.6,1.,'oro'),(138,42.6,3.),(146,37,2.6),(147.5,32,1.6),(143,29.2,1.)],E0,(1,0,0),44,'oro',ref=(0,0,1)),'head',esc=1.05);PR['audi'];IN.append(('audi',ESP,np.zeros(3),'head'))
pon('lente',torno([(142.5,30),(146,27.6),(149.5,22.5),(152,15.5),(153.3,8),(153.8,0)],E0,(1,0,0),36,'lente',ref=(0,0,1),liso=True),'head',ang=80,esc=1.25);IN.append(('lente',ESP,np.zeros(3),'head'))
# asa del casco (su derecha)
pa=np.array([-94.,96,702]);pa=CA.rayo(CC,(pa-CC)[None])[0];na=CA.nor(pa[None])[0]
H=curva([(-24,2,764),(-42,16,779),(-68,34,788),(-92,60,783),(-110,84,762),pa+na*24+[0,0,20],pa+na*9],5,False);pon('asa',barrido(H,20,16,lambda i:H-np.array([-62,46,700.]),'oro'),'head')
ka=pa+na*13;pon('asa_b',torno([(-4,0),(-4,23),(4,23,2.2),(7,17.5,2),(13,16,1.4),(13,0)],pa,na,20,'oro')+torno([(-14,0),(-14,14,2.4),(16,16.5,3.4),(21,11,2.4),(21,0)],ka+nz((-.3,.9,-.15))*13,nz((-.42,.90,-.06)),16,'oro'),'head')
# ============================================================ PLUMAS
def pluma(nom,base,punta,atras,anch,mat,hu,mella,gira=0):
    base,punta=np.array(base,float),np.array(punta,float);L=np.linalg.norm(punta-base);e=(punta-base)/L;fr=rot(e,gira)@nz(np.array([0,-1.,.10]));u=nz(np.cross(fr,e));fr=np.cross(e,u);cu=lambda s:-fr[None]*0+np.outer(4*s*(1-s)*atras,fr)
    def an(s): return anch/2*np.interp(s,[0,.05,.16,.34,.55,.75,.88,.96,1.],[.10,.16,.52,.90,1.,.86,.56,.25,.03])
    s=np.linspace(0,1,34);ld=[];
    for sg in (1,-1):
        w=an(s).copy();p=[(sg*wi,si) for wi,si in zip(w,s)]
        for (sd,s0) in mella:
            if sd==sg: p=[q for q in p if not(s0-.012<q[1]<s0+.034)];w0=an(s0);p+=[(sg*w0,s0-.012),(sg*w0*.68,s0-.045),(sg*an(s0+.03)*.98,s0+.034)]
        p=[q for q in p];ld.append(p)
    # orden: borde derecho subiendo (las mellas van en su sitio), punta, borde izquierdo bajando
    def orden(p):
        nor=[q for q in p];o=[];us=set();b=sorted([q for q in nor],key=lambda q:q[1]);o=[];i=0;nt={round(s0-.045,4):s0 for _,s0 in mella};salt=[q for q in b if round(q[1],4) in nt and any(abs(q[1]-(s0-.045))<1e-9 for _,s0 in mella)];b=[q for q in b if q not in salt]
        for q in b:
            o.append(q)
            for z_ in salt:
                if abs(q[1]-(z_[1]+.045-.012))<1e-9: o.append(z_)
        return o
    a=orden(ld[0]);b=orden(ld[1])[::-1];Q=np.array(a+b[1:]);Q=np.c_[Q[:,0],Q[:,1]*L];S=lambda sg:(lambda x,y,h:base+np.outer(x,u)+np.outer(y,e)+cu(y/L)+np.outer(sg*h-(x/anch*2)**2*6.5,fr))
    m=placa(Q,S(1),-.2,1.5,.8,8,mat,area=34)+placa(Q,S(-1),-.2,1.5,.8,8,mat,area=60);rq=np.array([base+e*L*s_+cu(np.array([s_]))[0] for s_ in np.linspace(-.02,.93,9)]);r=np.linspace(4.4,1.2,9);c=barrido(rq,r,r*1.25,fr,mat+'_q',SEC8);c.q=np.c_[c.q[:,1],c.q[:,0],np.full(len(c.q),9.)];pon(nom,m+c,hu,ang=50,esc=.92)
ME=[(1,.34),(-1,.46),(1,.58),(-1,.70),(1,.80)]
pon_pl=[('pl_roja1',(-13,2,770),(-84,80,848),11,55,'p_rojo',[(1,.40),(-1,.52),(1,.64),(-1,.76)]),('pl_amar',(4,-10,776),(10,30,868),17,56,'p_amar',[(-1,.42),(1,.55),(-1,.68),(1,.78)]),('pl_azul',(17,-1,771),(112,24,843),9,46,'p_azul',[(1,.36),(-1,.50),(1,.62),(-1,.74)]),('pl_verde',(24,2,763),(163,18,787),7,47,'p_verde',[(1,.33),(-1,.45),(1,.55),(-1,.66),(1,.76)]),('pl_roja2',(27,5,750),(176,12,731),7,41,'p_rojo',[(1,.40),(-1,.52),(1,.62),(-1,.74)])]
for i,(n_,b,p_,at,an_,mt,me) in enumerate(pon_pl): pluma(n_,b,p_,at,an_*1.08,mt,f'pluma{i+1}',me,(-44,-24,14,20,26)[i]);EX.setdefault('PLU',{})[f'pluma{i+1}']=b
# ============================================================ CUELLO, TORSO
pon('cuello',torno([(498,0),(498,46),(520,46,2),(522,41,1),(527,41,1),(529,44,1.5),(536,44,1.5),(538,39,1),(543,39,1),(545,42,1.5),(556,42,1),(556,0)],(0,2,0),(0,0,1),30,'oscuro'),'neck',esc=.5)
TO=Cuerpo([(Z(610),70,-84,66,0,2.7),(Z(590),71,-86,66,0,2.7),(Z(565),75,-89,68,0,2.7),(Z(540),80,-91,70,0,2.7),(Z(510),85,-90,72,0,2.7),(Z(480),86,-86,72,0,2.6),(Z(455),82,-78,70,0,2.5),(Z(435),70,-62,62,0,2.4),(Z(420),50,-44,48,0,2.2)])
pon('nucleo',TO.malla(12,56,'oscuro'),'torso',ang=60,esc=.5);ST,LT,_=TO.arco(430)
def aX(x,z,cu=TO,S=ST):
    """arco (px) del punto del frente con abscisa x a la altura z"""
    a=np.linspace(-150,150,1201);P=S(a,np.full(1201,float(z)),np.zeros(1201));k=np.abs(P[:,0]).argmax() if x>0 else 0;m=P[:,1]<cu.sec(np.array([float(z)]))[2][0]+6;return np.interp(x,P[m][:,0],a[m])
def con(L,**k): return np.array([(aX(x,Z(y),**k),Z(y)) for x,y in L])
sim=lambda L:L+[(-a,b) for a,b in L[::-1] if a>.01]
# abdomen (placa de abajo) y peto ancho (placa de arriba)
pon('abdomen',placa(curva(con(sim([(0,585),(40,585),(66,584),(70,572),(71,552),(64,540),(30,534),(0,532)][::-1])),2),ST,-1,7.5,2.6,11,'crema'),'torso')
pe=con([(-79,524),(-70,547),(-46,556),(-24,566),(0,577),(24,566),(46,556),(70,547),(79,524),(83,500),(80,476),(66,455),(44,444),(22,451),(0,456),(-22,451),(-44,444),(-66,455),(-80,476),(-83,500)]);pon('peto',placa(pe,ST,1,14,3.4,10,'crema'),'torso',esc=1.05)
# costillas apiladas
g=lambda g_:np.interp(np.radians(g_),np.linspace(-np.pi,np.pi,721),np.linspace(-1,1,721))
def Sg(a,b,h): return TO.az(np.radians(a/1.35),b,h)
for i,(y0,y1,a0,a1) in enumerate(((452,489,64,126),(486,523,61,130),(520,556,62,128),(553,578,66,124))):
    P=np.array([(a0*1.35,Z(y1)+3),(a0*1.35+8,Z(y1)),(a1*1.35-8,Z(y1)-5),(a1*1.35,Z(y1)),(a1*1.35,Z(y0)-2),(a1*1.35-8,Z(y0)+3),(a0*1.35+8,Z(y0)+7),(a0*1.35,Z(y0)+3)]);pon(f'costilla{i}',placa(P,Sg,0,11.5-i*.9,2.6,10,'crema'),'torso',True)
pon('dorso',placa(np.array([(133*1.35,372),(227*1.35,372),(231*1.35,470),(216*1.35,500),(144*1.35,500),(129*1.35,470)]),Sg,0,8,2.5,16,'crema'),'torso',esc=.4)
# marco y cristal del pecho
Yp=-91.;Sg_=lambda a,b,h:np.c_[a,Yp-h+.0016*a*a,b]
ro=lambda e:np.array([(0,486+e*1.25),(-52.5-e*1.15,443.5),(0,372-e*1.6),(52.5+e*1.15,443.5)])[::-1]
pon('marco_g',placa(ro(0),Sg_,8,21.5,3.2,12,'oro',huecos=[ro(-8.6)]),'torso',ang=40,esc=1.15);pon('marco_g2',placa(ro(-6.2),Sg_,14,18,1.2,12,'oro',huecos=[ro(-9.6)]),'torso',ang=40)
r=ro(-9.2);hx=np.array([(-19,464),(19,464),(33.5,444),(18.5,419),(-18.5,419),(-33.5,444)]);PG=np.r_[np.c_[r,np.full(4,15.)],np.c_[hx,np.full(6,25.)],[[0,444,28.5]],np.c_[r,np.full(4,6.)]];PG=np.c_[PG[:,0],Yp-PG[:,2],PG[:,1]];m=casco_convexo(PG,'gema');m.q=np.c_[m.V[:,0],m.V[:,2],m.V[:,1]];m.W[:]=1;pon('gema',m,'torso',ang=4,esc=1.3)
V=[];A=[];F=[]
for e,al_,y_ in ((-10,.50,-24.),(-3,.40,-23.),(6,.17,-19.),(17,.05,-14.),(30,0.,-9.)): p=dens(ro(0),13);n_=len(p);k_=1+e/np.linalg.norm(p-[0,440],axis=1).clip(20);p=(p-[0,440])*k_[:,None]+[0,440];V.append(np.c_[p[:,0],np.full(n_,Yp+y_),p[:,1]]);A.append(np.full(n_,al_))
for i in range(4): j=np.arange(n_);k=(j+1)%n_;F+=[np.c_[i*n_+j,i*n_+k,(i+1)*n_+k],np.c_[i*n_+j,(i+1)*n_+k,(i+1)*n_+j]]
V=np.vstack(V);F=np.vstack(F);nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]).sum(0);EX['brillo_gema']=dict(V=V,F=F if nn[1]<0 else F[:,::-1],a=np.concatenate(A),h='chest')
# ============================================================ CINTURÓN
pon('cinto',anillo(TO,Z(605),Z(577.5),3,15,2.4,88,'cuero'),'torso',esc=1.)
pon('cinto_b',anillo(TO,Z(580.6),Z(578),10,16.4,.8,72,'oro')+anillo(TO,Z(604.4),Z(601.8),10,16.4,.8,72,'oro'),'torso',esc=.6)
Sh=lambda a,b,h:np.c_[a,-101.5-h+.0022*a*a,b];T_=[(-30,572),(30,572),(30.5,574),(30.5,608),(27,612),(23.5,612),(23.5,630),(20,634.5),(-20,634.5),(-23.5,630),(-23.5,612),(-27,612),(-30.5,608),(-30.5,574)]
pon('hebilla',placa(np.array([(a,Z(b)) for a,b in T_]),Sh,-6,12,2.6,9,'crema'),'pelvis',ang=50,esc=1.35)
pon('tacha',torno([(0,0),(0,7.2),(3.4,7.2,1.8),(5.6,3.6,1),(5.6,0)],(0,0,0),(0,0,1),14,'oro'),None,esc=.9)
def sobre(cu,S,a,b,h,n,ro_=0):
    P=S(np.array([a]),np.array([b]),np.array([h]))[0];Q=S(np.array([a]),np.array([b]),np.array([h+1.]))[0];d=nz(Q-P);x,y,z=marco(d,(0,0,1));return np.c_[x,y,z],P
for x in (-46.5,46.5,): R_,P=sobre(TO,ST,aX(x,354),Z(591),14.6,1);inst('tacha',R_,P,'torso')
for x in (-108,108): R_,P=sobre(TO,ST,x,Z(591),14.6,1);inst('tacha',R_,P,'torso')
La=lambda a,w,y0,y1,h0,h1,b,mt:placa(rrect(a-w/2,Z(y1),a+w/2,Z(y0),2.5,2),ST,h0,h1,b,9,mt)
pon('trabilla',La(aX(70,354),11,574,608,13,20,1.8,'oro'),'torso',True)
# ============================================================ ARNÉS: tramos con placas
def tira(P,w,S,h0,h1,b,mt,g_=1.4,tramos=5,sal=0):
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];c=CS(t,P);o=[];n_=tramos;
    for i in range(n_):
        a0,a1=t[-1]*i/n_+g_/2,t[-1]*(i+1)/n_-g_/2;s=np.linspace(a0,a1,4);Q=c(s);T=nz(c(s,1));N=np.c_[-T[:,1],T[:,0]];ww=w[i%len(w)] if isinstance(w,(list,tuple)) else w;po=np.r_[Q+N*ww/2,(Q-N*ww/2)[::-1]];hh=h1[i%len(h1)] if isinstance(h1,(list,tuple)) else h1;mm=mt[i%len(mt)] if isinstance(mt,(list,tuple)) else mt;m=placa(po,S,h0,hh,b,9,mm);
        u=np.linalg.norm(m.q[:,None,:2]-c(np.linspace(a0,a1,30))[None],axis=2).argmin(1);si=np.linspace(a0,a1,30)[u];qn=c(si);tn=nz(c(si,1));m.q=np.c_[((m.q[:,:2]-qn)*np.c_[-tn[:,1],tn[:,0]]).sum(1),si-(a0+a1)/2,m.q[:,2]];o.append(m)
    r_=o[0]
    for m in o[1:]: r_=r_+m
    return r_
ar=con([(47,474),(56,488),(67,505),(78,532),(85,558),(87,579)]);pon('arnes',tira(ar,19.5,ST,8,18.5,2.,'cuero',.6,5),'torso',True);pon('arnes_o',tira(ar,[13.5,22],ST,14,[21.5,22],1.8,['cuero_c','oro'],3.2,7),'torso',True)
# broche
pon('broche',torno([(-6,0),(-6,23),(4,23,1),(11,22.5,3),(14.5,17.5,1.4),(11,15.4,.8,'esmalte'),(11.6,8),(12,0)],(0,-97,508),(0,-1,.03),36,'oro',ref=(0,0,1)),'chest',ang=45,esc=1.35)
hj=np.array([(0,10.5),(5.6,4),(6,-2.5),(2.4,-7.5),(0,-10.5),(-2.4,-7.5),(-6,-2.5),(-5.6,4)]);b0=np.array([0,-109.,508]);m=casco_convexo(np.r_[np.c_[hj[:,0],np.zeros(8),hj[:,1]],np.c_[hj[:,0]*.35,np.full(8,-4.),hj[:,1]*.5]]+b0,'oro');pon('broche_h',m,'chest',ang=20)
# ============================================================ PELVIS
PE=Cuerpo([(Z(684),30,-52,44,0,2.4),(Z(672),42,-64,54,0,2.4),(Z(655),58,-77,62,0,2.5),(Z(635),71,-86,67,0,2.6),(Z(612),75,-89,68,0,2.7),(Z(600),74,-88,67,0,2.7)]);SP,_,_=PE.arco(320)
pon('pelvis0',PE.malla(8,40,'oscuro'),'pelvis',ang=60,esc=.4);kP=dict(cu=PE,S=SP)
hal=[(0,603),(72,603),(74,611),(66,620),(52,631),(39,645),(29,660),(22,670),(16,675.5),(0,676.5)];P=con(hal[::-1],**kP);P=np.r_[P,(P*[-1,1])[::-1][1:-1]] if True else P;pon('pelvis_f',placa(P,SP,-1,11,3.,10,'crema'),'pelvis')
def Sd(a,b,h): return PE.az(np.pi+np.radians(a/1.2),b,h)
P=np.array([(0,268),(14,269),(26,276),(40,290),(58,306),(76,322),(84,334),(84,343),(0,343)]);P=np.r_[P,(P*[-1,1])[::-1][1:-1]];pon('pelvis_t',placa(P,Sd,-1,10,3.,12,'crema'),'pelvis',esc=.6)
pon('cadera',torno([(-30,0),(-30,30),(-24,41,2),(-14,46,2),(-9,43,1),(-5,43,1),(0,48,2),(8,48,2),(12,45,1),(16,45,1),(22,47,2),(34,42,2),(44,30,1),(44,0)],(66,-4,286),nz((.62,-.10,-.78)),30,'oscuro',esc=lambda s:(1,1.12)),'cadera',True,esc=.6)
# bolsa de cuero en su cadera izquierda
def Sc(a,b,h): return TO.az(np.radians(a/1.35),b,h)
c0=78*1.35;pon('bolsa',placa(rrect(c0-19,Z(612),c0+17,Z(571),4),Sc,9,30,4.2,9,'cuero')+placa(rrect(c0-19.5,Z(586),c0+17.5,Z(570),3),Sc,18,34,2.6,9,'cuero_c')+placa(np.array([(c0-7,Z(599)),(c0-1,Z(603)),(c0+5,Z(599)),(c0+5,Z(580)),(c0-7,Z(580))]),Sc,30,37,1.8,9,'oro'),'pelvis')
co=[(101,-34,338),(106,-38,318),(111,-41,299),(115,-43,281)];Pc=np.array(co,float);m=None
for i,(w,mt) in enumerate(((23,'oro'),(20,'cuero_c'),(19,'oro'))):
    a,b=Pc[i],Pc[i+1];d=nz(b-a);nn=nz(np.array([.72,-.69,.12])-d*(np.array([.72,-.69,.12])@d));x=np.cross(nn,d);c_=cajab((w,np.linalg.norm(b-a)-1.4,9),2.2,(a+b)/2,np.c_[x,-d,np.cross(x,-d)],mt);m=c_ if m is None else m+c_
d=nz(Pc[3]-Pc[2]);nn=nz(np.array([.72,-.69,.12])-d*(np.array([.72,-.69,.12])@d));x=np.cross(nn,d);tp=casco_convexo(np.array([Pc[3]+x*sx*10+nn*sn*5 for sx in(-1,1) for sn in(-1,1)]+[Pc[3]+d*9+x*sx*10.5+nn*sn*5.5 for sx in(-1,1) for sn in(-1,1)]+[Pc[3]+d*20+nn*sn*3 for sn in(-1,1)]),'oro');pon('correa_b',m+tp,'pelvis')
# ============================================================ MUSLO, RODILLA
MU=Cuerpo([(155,46,-49,50,79),(170,48,-52,54,79),(200,49.5,-56,57,78),(235,49.5,-57,57,76),(262,48,-56,56,73),(290,43,-52,52,70),(312,38,-47,48,68)])
def tubo(cu,k=1.): return lambda a,b,h:cu.az(np.radians(a/k),b,h)
SM=tubo(MU,.85);tm=PC([-130,-90,-45,0,45,90,140,180,230],[262,249,268,293,305,307,303,291,262]);sup=np.linspace(230,-130,41);abj=[(-130,167),(-110,161.5),(-90,160),(-66,163),(-48,172),(-40,186),(-36.5,199),(36.5,199),(40,186),(48,172),(66,163),(90,160),(110,161.5),(130,167),(143,178),(148,192),(151,200),(209,200),(212,192),(217,178),(230,167)]
P=np.array(abj+[(a,tm(a)) for a in sup])*[.85,1];pon('muslo',placa(P,SM,-10,0,2.6,9,'crema'),'thigh',True)
t=np.radians(np.linspace(-180,180,49)[:-1]);tz=PC(np.radians([-220,-180,-130,-90,-45,0,45,90,140,180,230]),[303,291,262,249,268,293,305,307,303,291,262]);P=MU.az(t,tz(t),1.);O=np.c_[MU.az(t,tz(t),9.)]-P;pon('muslo_o',barrido(P,12,11,lambda i:O+[0,0,3.],'oro',cerrado=True),'thigh',True)
pon('muslo_i',torno([(0,0),(0,34),(60,40,2),(130,38,2),(130,0)],(76,1,168),(-.04,0,1),24,'oscuro'),'thigh',True,esc=.3)
pon('rodilla',torno([(-37,0),(-37,31,2),(-26,34,2),(-22,31,1),(-14,31,1),(-10,35,1.5),(10,35,1.5),(14,31,1),(22,31,1),(26,34,2),(37,31,2),(37,0)],(81,2,176),(1,0,0),26,'oscuro',ref=(0,0,1)),'rodilla',True,esc=.6)
pk=[(-31,-2),(-26,-24),(-10,-31),(8,-29),(24,-17),(29,2),(18,24),(-14,26)] # contorno (z,y) de la rodillera: facetas
K=np.array([(-30,8),(-27,22),(-8,29),(12,27),(27,13),(28,-6),(20,-14),(-24,-14)],float)
pon('rodillera',extru(np.c_[-K[:,1],K[:,0]],-27,27,4.2,'oro',I3,(87.5,-42,173))+cajab((60,13,17),3,(87.5,-40,170),I3,'oro'),'rodilla',True,ang=30,esc=1.2)
R_,P=sobre(MU,SM,96*.85,184,0,1);pon('perno',torno([(-3,0),(-3,9.5),(2.2,9.5,1.6),(2.2,6.6,.6),(4.4,6,1.2),(4.4,0)],(0,0,0),(0,0,1),16,'oro'),None);ambos('perno',R_,P,'thigh')
# ============================================================ BOTA
CÑ=Cuerpo([(36,55,-50,83,99),(60,57,-52,85,97.5),(85,57.5,-53,83,95.5),(110,56,-53,76,91.5),(140,53.5,-53,67,87),(165,52,-53,60,84),(184,51,-53,58,83)]);SC=tubo(CÑ,1.);kc=[-220,-180,-130,-90,-45,0,45,90,130,180,220]
tt=PC(kc,[170,177,171,161,153,150,153,161,171,177,170]);tb=PC([-255,-232,-180,-135,-105,-75,-40,0,40,75,105,135,180,228],[52,59,83,65,52,61,84,93,84,61,52,65,83,62]);an_=np.linspace(-140,220,57);P=np.r_[np.c_[an_,tb(an_)],np.c_[an_[::-1],tt(an_[::-1])]];pon('caña',placa(P,SC,-9,0,2.8,10,'crema'),'shin',True,esc=1.05)
pon('caña_i',CÑ.malla(7,40,'oscuro',filas=np.array([44,60,85,110,140,150,156.])),'shin',True,ang=60,esc=.35);PR['caña_i']['V'][:,:2]=(PR['caña_i']['V'][:,:2]-[90,10])*.85+[90,10]
t=np.radians(np.linspace(-180,180,65)[:-1]);dg=np.degrees(t);P=CÑ.az(t,tb(dg)+1.5,1.5);O=CÑ.az(t,tb(dg),12.)-CÑ.az(t,tb(dg),0.);pon('bota_o',barrido(P,14,13,lambda i:O,'oro',cerrado=True),'shin',True,esc=.95)
pon('perno_b',torno([(-6,0),(-6,16.5),(3.6,16.5,2.2),(5.4,12.4,1.),(3.8,11,.8),(3.8,9.8,.6),(6.8,8.6,2),(6.8,0)],(0,0,0),(0,0,1),24,'oro'),None,esc=1.1)
for a in (105,-105): R_,P=sobre(CÑ,SC,a,63,3,1);ambos('perno_b',R_,P,'shin')
PI=Cuerpo([(28,60,-111,83,101),(37,61,-111,83,101),(47,59,-101,80,101),(57,54,-87,76,101),(67,45,-70,70,101),(75,32,-53,52,101),(80.5,15,-34,20,101),(81.5,.6,-14,-12,101)]);pon('pie',PI.malla(14,44,'crema'),'foot',True,ang=60)
def D(e=0,n_=96): t=np.arange(n_)/n_*2*np.pi;s,c=np.sin(t),-np.cos(t);r=(np.abs(s/(68+e))**3.1+np.abs(c/(103+e))**3.1)**(-1/3.1);return np.c_[101+r*s*(1-.05*(c>0)*c),-15+r*c]
def ranuras(P,ang,w,pr):
    g=Polygon(P);c=np.array([101,-15.])
    for a,ww,pp in ang: d=np.array([np.sin(np.radians(a)),-np.cos(np.radians(a))]);h=[np.linalg.norm(q-c) for q in P[[np.abs((np.degrees(np.arctan2(P[:,0]-c[0],-(P[:,1]-c[1])))-a+180)%360-180).argmin()]]][0];n_=np.array([-d[1],d[0]]);g=g.difference(Polygon([c+d*(h-pp)+n_*ww/2,c+d*(h+20)+n_*ww/2,c+d*(h+20)-n_*ww/2,c+d*(h-pp)-n_*ww/2]))
    return np.array(g.simplify(.05).exterior.coords)[:-1]
Su=lambda a,b,h:np.c_[a,b,h];Ra=[(a,7,5) for a in (0,28,-28,52,-52,72,-72,-91,109,-109,130,-130,152,-152,180)]+[(91,20,6)]
pon('suela',placa(ranuras(D(-1.5),Ra,7,5),Su,0,18,1.6,14,'oro')+placa(D(0),Su,16,31,3.4,12,'oro'),'foot',True,ang=48,esc=.95);pon('suela_b',placa(D(-3,40),lambda a,b,h:np.c_[a,b,-h],-1,.5,.4,20,'oscuro'),'foot',True,esc=.2)
SI=tubo(PI,.9);P=np.array([(-50,30),(50,30),(47,36),(36,42),(18,46),(0,47.5),(-18,46),(-36,42),(-47,36)])*[.9,1];pon('puntera',placa(P,SI,-2,6,2.4,9,'oro'),'foot',True)
# ============================================================ BRAZO, GUANTELETE
SHO=np.array([97.,6,462]);COD=np.array([156.,28,419]);dA=nz((.56,-.10,-.82));WR=COD+dA*88
pon('hombro',torno([(-34,0),(-33,14),(-24,24,2),(-12,29,2),(-8,27,1),(-2,27,1),(2,30.5,2),(12,30.5,2),(16,28,1),(22,28,2),(32,20,1),(36,0)],SHO,nz(COD-SHO),20,'oscuro'),'upperarm',True,esc=.5)
pon('hombrera',torno([(2,35),(-3,35.5,1),(-6,37,1.6),(8,36,1.6),(20,28,2),(27,16,3),(29,0)],SHO+[2,0,0],nz((.80,-.10,.60)),30,'crema'),'upperarm',True,esc=.6)
u=nz(COD-SHO);LB=np.linalg.norm(COD-SHO);pon('brazo',torno([(24,0),(24,27),(24,30.5,1.8),(30,30.5,1.8),(32,28.5,1),(LB-24,27.5,2.4),(LB-24,0)],SHO,u,28,'crema'),'upperarm',True)
pon('codo',torno([(-26,0),(-25,13),(-17,23,1.5),(-10,26,1.5),(-7,24,1),(-3,24,1),(0,27,1.5),(7,27,1.5),(10,25,1),(14,25,1),(24,22,1),(24,0)],COD-dA*2,nz(u+dA),24,'oscuro'),'codo',True,esc=.55)
GA=[(14,0),(14,30),(12,33.5,1.5),(12,37.4,2.2),(20,38,1.2),(21.4,36.6,.8),(23.2,36.6,.8),(24.6,38.2,1.2),(77,41.6,1),(77,44.2,1.4,'oro'),(79.5,46.6,2.4),(89,46.6,3.2),(92,42.5,1.8),(92,37,1.2),(82,34,1,'oscuro'),(80,0)]
pon('guante',torno(GA,COD,dA,40,'crema',ref=(0,-1,0)),'forearm',True,ang=50,esc=1.1)
x,y,z_=marco(dA,(0,-1,0))
def SG(a,b,h): r=np.interp(b,[12,24,77],[37.6,38.2,41.6])+h;t=a/40;return COD+np.outer(b,z_)+x*(np.cos(t)*r)[:,None]+y*(np.sin(t)*r)[:,None]
EX['guante_a0']=[np.degrees(np.arctan2(v@y,v@x)) for v in (np.array([0,-1.,0]),np.array([1,0,0.]),np.array([0,1.,0]))]
af=np.radians(EX['guante_a0'][0])*40;pon('lengua',placa(rrect(af-15,9,af+13,19,2.5,2),SG,-1,5,1.5,9,'oro'),'forearm',True)
# ============================================================ MANO: 3 dedos y 1 pulgar
MC=np.array([225.,16,316]);dH=nz((.16,-.05,-.98));Np=nz(np.array([0,-1.,0])-dH*(-dH[1]));uH=nz(np.cross(dH,Np))
if uH[0]<0: uH=-uH
RH=np.c_[uH,np.cross(dH,uH),dH];Np=RH[:,1] if RH[1,1]<0 else -RH[:,1];Rh=np.c_[uH,Np,dH]              # columnas: hacia el pulgar, palma, dedos
loc=lambda a,n_,l:MC+uH*a+Np*n_+dH*l
pl=np.array([(-30,-17),(-26,-27),(-12,-31),(14,-31),(27,-25),(31,-12),(29,10),(22,24),(6,29),(-10,29),(-24,24),(-31,8)],float)*[1.16,1.13];Q=np.r_[np.c_[pl[:,0]*.86,np.full(12,-13.),pl[:,1]*.88],np.c_[pl[:,0],np.full(12,-8.),pl[:,1]],np.c_[pl[:,0],np.full(12,8.),pl[:,1]],np.c_[pl[:,0]*.86,np.full(12,12.5),pl[:,1]*.88]]
m=casco_convexo(Q,'oscuro');m.q=m.V.copy();m=m.mueve(Rh,MC);mu=torno([(-28,0),(-28,22),(-10,22,2),(-6,18,1),(-3,17,1),(4,11,1),(4,0)],COD+dA*88,nz(MC-COD-dA*88),22,'oscuro');pon('palma',m+mu,'hand',True,esc=.8)
SPa=lambda a,b,h:MC+np.outer(a,uH)+np.outer(b,dH)+np.outer(h,Np);al=None
for q_ in ([(-25,-24),(-2,-27),(-2,-3),(-27,-3)],[(1.5,-27),(23,-23),(27,-3),(1.5,-3)],[(-27,.5),(-11,.5),(-11,22),(-22,20)],[(-7.5,.5),(8,.5),(6,25),(-7.5,25)],[(11.5,.5),(27,.5),(22,20),(9.5,24)]):
    q_=np.array(q_,float);g_=q_.mean(0);q_=(g_+(q_-g_)*1.085)*[1.15,1.12];m=placa(q_,SPa,9.5,14.4,2.6,9,'goma');al=m if al is None else al+m
pon('almohadillas',al,'hand',True,esc=.8)
Sm=lambda a,b,h:MC+np.outer(a,uH)+np.outer(b,dH)-np.outer(h,Np)
pon('dorso_m',placa(np.array([(-26,-27),(-20,-31),(20,-31),(26,-27),(29,-8),(25,20),(20,24),(-20,24),(-25,20),(-29,-8)],float)*[1.13,1.10],Sm,8,19.5,3.4,9,'crema'),'hand',True)
# dedo tipo (eje z local; y = palma)
rd=11.6
fa1=torno([(-7,0),(-6,7.5),(0,10,1.),(4,9.6,.8),(4,12.6,1.,'oro'),(11.6,12.9,1.6),(12.4,rd,.6,'crema'),(26,rd,1.6),(27.2,8.8,.8,'oscuro'),(31,8.4,.5),(31,0)],(0,0,0),(0,0,1),14,'oscuro',ref=(0,1,0))+torno([(-12.2,0),(-12.2,3.4,1.),(12.2,3.4,1.),(12.2,0)],(0,0,29.2),(1,0,0),10,'oro')
fa2=torno([(-2,0),(-2,7.6),(1.8,8.8,.5,'crema'),(2.6,rd,1.4),(13.8,rd*.985,1.5),(15,8.6,.8,'oscuro'),(18,8.2,.5),(18,0)],(0,0,0),(0,0,1),14,'oscuro',ref=(0,1,0))+torno([(-11.9,0),(-11.9,3.2,1.),(11.9,3.2,1.),(11.9,0)],(0,0,16.4),(1,0,0),10,'oro')
fa3=torno([(-2,0),(-2,7.4),(1.6,8.6,.5,'crema'),(2.4,rd*.975,1.4),(10,rd*.96),(14.5,rd*.86),(17.8,rd*.62),(19.6,rd*.32),(20.2,0)],(0,0,0),(0,0,1),14,'oscuro',ref=(0,1,0))
for n_,f_ in (('fal1',fa1),('fal2',fa2),('fal3',fa3)): pon(n_,f_,None,esc=1.15)
tu1=torno([(-9,0),(-8,8),(0,11,1),(6,10.4,.8),(6,13.4,1.,'oro'),(14,13.6,1.6),(14.8,12.2,.6,'crema'),(27,12.2,1.6),(28.2,9.2,.8,'oscuro'),(32,8.8,.5),(32,0)],(0,0,0),(0,0,1),14,'oscuro',ref=(0,1,0))+torno([(-12.8,0),(-12.8,3.5,1.),(12.8,3.5,1.),(12.8,0)],(0,0,30.2),(1,0,0),10,'oro')
tu2=torno([(-2,0),(-2,8),(1.6,9,.5,'crema'),(2.4,12,1.4),(12,11.7),(17,10.3),(20.6,7.4),(22.6,3.8),(23.2,0)],(0,0,0),(0,0,1),14,'oscuro',ref=(0,1,0));pon('tfal1',tu1,None,esc=1.15);pon('tfal2',tu2,None,esc=1.15)
MN={'w':COD+dA*90,'d':dH,'N':Np,'J':{}}
for q_,b_,p_,es in (('index',loc(20,0,25),(284,1,250),.97),('middle',loc(-2,0,32),(236,-1,223),1.02),('ring',loc(-24,0,25),(180,1,233),1.)):
    d=nz(np.array(p_,float)-b_);n_=nz(Np-d*(Np@d));x_=np.cross(n_,d);R_=np.c_[x_,n_,d*es];J=[b_,b_+d*es*29.2,b_+d*es*(29.2+16.4)];MN['J'][q_]=np.array(J)
    for i in range(3): ambos(f'fal{i+1}',R_,J[i],'%s%d'%(q_,i+1))
b_=loc(31,1,-14);d=nz(np.array([294.,3,331])-b_);n_=nz(Np-d*(Np@d));x_=np.cross(n_,d);R_=np.c_[x_,n_,d];MN['J']['thumb']=np.array([b_-d*6,b_,b_+d*30.2]);ambos('tfal1',R_,b_,'thumb2');ambos('tfal2',R_,b_+d*30.2,'thumb3')
# ============================================================ BRÚJULA Y CADENA
CB=np.array([-119.,-76,254]);nb_=nz((-.62,-.78,.03));xb,yb,_=marco(nb_,(0,0,1));m=torno([(-12,0),(-12,31,2),(-9,38,2),(-4,44,2),(4,44,2),(8.5,40.5,2),(10.5,34,1.4),(8.5,31.4,.8),(4.2,30.6,.6,'esmalte'),(4.6,13.5,.5,'oro'),(7.4,12.6,1.),(7.4,9.6,.8),(5.4,8.8,.5,'esmalte'),(5.4,0)],CB,nb_,40,'oro',ref=(0,0,1));Rb=np.c_[xb,yb,nb_]
hx=np.array([(np.cos(a)*7.4,np.sin(a)*7.4) for a in np.arange(6)*np.pi/3+np.pi/6]);m=m+casco_convexo(np.r_[np.c_[hx,np.full(6,4.)],np.c_[hx*.72,np.full(6,9.6)]],'oro').mueve(Rb,CB)
for i in range(8): a=i*np.pi/4;m=m+cajab((2.6,12.5,2.6),.7,CB+Rb@np.array([np.cos(a+np.pi/2)*21.5,np.sin(a+np.pi/2)*21.5,5.4]),Rb@rot((0,0,1),np.degrees(a)),'oro')
up=nz(np.array([0,0,1.])-nb_*nb_[2]);
for a in (0,90,180,270): v=Rb@np.array([np.cos(np.radians(a)),np.sin(np.radians(a)),0]);m=m+cajab((13,8,19),2.2,CB+v*44.5,np.c_[np.cross(nb_,v),v,nb_],'oro')
pon('brujula',m,'brujula',esc=1.25);tpb=CB+up*50
A0=np.array([-103.,-66,361]);A1=np.array([-108,-71,336]);A2=np.array([-113.,-74,315]);pon('cad0',ojal(A0,nz((-.35,-.9,.05)),14.5,4.4,22),'cadena0',esc=.8);pon('cad1',ojal(A1,nz((-.92,.36,.1)),8.5,3.3,18,ov=(1.65,.95)),'cadena1',esc=.7);pon('cad2',ojal(A2,nz((-.45,-.88,.05)),11.5,3.9,20),'cadena2',esc=.8)
pon('gancho',cajab((12,17,22),2.6,(-90,-52,356),rot((0,0,1),-38),'oro'),'pelvis')
# ============================================================ MOCHILA
MO=np.array([0,95.,438]);Sk=lambda a,b,h:np.c_[a,101+h-.0011*a*a,b];rr=lambda w,y0,y1,r,n=5:rrect(-w/2,Z(y1),w/2,Z(y0),r,n)
pon('moch',placa(rr(158,414,604,27,6),Sk,-4,70,7,13,'cuero'),'chest',ang=60,esc=.85);pon('moch_t',placa(rr(144,424,597,22,6),Sk,68,82,4.5,13,'cuero_c'),'chest',ang=60,esc=.95)
W0=82
ri=lambda s:placa(np.array([(s*a,Z(b)) for a,b in [(44,434),(59,434),(59,552),(48,552),(48,447),(44,447)]]),Sk,W0-3,W0+6,1.8,12,'oro')
pon('riel',ri(1),'chest');IN.append(('riel',ESP,np.zeros(3),'chest'))
pon('bola_m',torno([(-3,0),(-3,9.6),(4,9.6,2),(8,6.4,1.6),(8,0)],(0,0,0),(0,0,1),18,'oro'),None);Ry=np.c_[[1,0,0],[0,0,-1],[0,1,0]].T;Ry=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
for x_,y_ in ((53,549),(-53,549),(57,576),(-57,576)): inst('bola_m',Ry,(x_,101+W0+3,Z(y_)),'chest')
pon('barra',cajab((104,8,8),2,(0,101+W0+2,Z(576)),I3,'oro'),'chest')
hexa=lambda r,e=0:np.array([(r*np.sin(a),Z(492)+r*np.cos(a)) for a in np.arange(6)*np.pi/3+e]);m=placa(hexa(29),Sk,W0-2,W0+5,1.4,14,'oro',huecos=[hexa(24)])+placa(hexa(18.5),Sk,W0-2,W0+5,1.4,14,'oro',huecos=[hexa(13.8)])+placa(hexa(8.6),Sk,W0-2,W0+6.5,2.,14,'oro')
for s in (1,-1): m=m+cajab((5,8,14),1.2,(s*25.5,101+W0+1,Z(470)),I3,'oro')
pon('emblema',m,'chest',ang=40,esc=1.1);R_=Ry;inst('bola_m',R_*.62,(0,101+W0+1,Z(456)),'chest')
pon('luz_m',placa(rr(58,533,559,4,2),Sk,W0-2,W0+6,2,12,'oro',huecos=[rrect(-24,Z(554),-1.6,Z(538),2,2),rrect(1.6,Z(554),24,Z(538),2,2)]),'chest');pon('luz',placa(rr(50,537,555,2,2),Sk,W0-3,W0+2,.6,14,'ambar'),'chest')
pon('pestillo',placa(rr(53,588,611,3,2),Sk,W0-14,W0+6,2.4,12,'oro'),'chest')
m=None
for y_,h_ in ((459,42),(543,44)):
    c_=cajab((12,26,h_),2.6,(82,136,Z(y_)),I3,'oro')+cajab((7,15,h_*.5),1.8,(89,136,Z(y_)),I3,'cuero_c');m=c_ if m is None else m+c_
pon('hebilla_m',m+cajab((8,30,92),2.2,(80,161,Z(478)),I3,'oro'),'chest');IN.append(('hebilla_m',ESP,np.zeros(3),'chest'))
pon('rollo',torno([(-62,0),(-62,17,3),(-44,19,1.5),(-44,21,1,'oro'),(-32,21,1.4),(-32,18.5,.8,'cuero_c'),(32,18.5,.8),(32,21,1,'oro'),(44,21,1.4),(44,19,1,'cuero_c'),(62,17,3),(62,0)],(0,140,Z(411)),(1,0,0),22,'cuero_c',ref=(0,0,1)),'chest',esc=.85)
P=curva([(-42,142,540),(-41,142,554),(-31,142,565),(0,142,568),(31,142,565),(41,142,554),(42,142,540)],4,False);pon('asa_m',barrido(P,13,9,lambda i:P-np.array([0,142,532.]),'cuero_c'),'chest',esc=.8)
# ============================================================ CAPA
K=np.array([(0,-104,487),(25,-99,482),(51,-85,475),(81,-62,464),(121,-27,447),(171,7,430),(207,31,416),(217,50,411),(206,73,407),(178,82,399),(153,82,384),(143,87,352),(154,97,311),(161,114,298),(124,146,289),(62,160,281),(0,164,277)],float)
al=np.radians([0,14,27,39,54,70,83,91,99,107,115,122,131,139,151,165,180]);NE=np.c_[76*np.sin(al),2-80*np.cos(al),np.interp(np.degrees(al),[0,40,90,180],[506,516,524,524])]
co=np.r_[K,(K*[-1,1,1])[::-1][1:]];ne=np.r_[NE,(NE*[-1,1,1])[::-1][1:]];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(co,axis=0),axis=1)**.8)];L/=L[-1];ch=CS(L,co,bc_type='periodic' if np.allclose(co[0],co[-1]) else 'natural') if 0 else PC(L,co);cn=PC(L,ne)
NF,NT=132,16;u=np.arange(NF+1)/NF;tq=np.linspace(0,1,NT);uL=L[:17]*2;ev=PC(uL,[1.05,1.05,1.1,1.2,1.42,1.6,1.62,1.55,1.45,1.35,1.25,1.12,1.05,1.0,1.,1.,1.]);eh=PC(uL,[1.,1.,.95,.86,.78,.72,.70,.72,.76,.82,.9,1.,1.,1.,1.,1.,1.]);ab=np.minimum(u,1-u)*2;Hh,Nn=ch(u),cn(u);Vv,Eh=ev(ab)[:,None],eh(ab)[:,None];T=tq[None];P=np.zeros((NF+1,NT,3));P[...,:2]=Nn[:,None,:2]+(Hh-Nn)[:,None,:2]*(T**Eh)[...,None];P[...,2]=Nn[:,None,2]+(Hh-Nn)[:,None,2]*T**Vv
# pliegues
dg_=PC(uL,np.degrees(al));g_=dg_(ab);Lh=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Hh,axis=0),axis=1))];back=np.clip((g_-124)/14,0,1);back=back*back*(3-2*back);fren=np.clip((78-g_)/20,0,1)*np.clip((g_-12)/14,0,1)
sg_=np.where(u<.5,1,-1);pl_=lambda f,s:np.sign(np.sin(f))*np.abs(np.sin(f))**s
am=(back*7.2*pl_(np.radians((g_-180)*9.2),.8))[:,None]*T**1.1+(fren*3.4*np.sin(np.radians(g_*9)+T.T.T*2.2))*(T**.8) if False else (back*7.2*pl_(np.radians((g_-180)*9.2),.8))[:,None]*T**1.1+(fren[:,None]*3.6*np.sin(np.radians(g_*9)[:,None]+T*2.4))*T**.8
lat=np.clip(1-np.abs(g_-96)/26,0,1)[:,None]*3.*np.sin(np.radians(g_*14)[:,None]+T*1.5)*T;am=am+lat
du=np.roll(P[:-1],-1,0)-np.roll(P[:-1],1,0);dt=np.gradient(P[:-1],axis=1);N=nz(np.cross(du,dt));N=np.r_[N,N[:1]]
if (N[NF//4,NT//2]@np.array([1,0,0]))<0: N=-N
am[-1]=am[0];P=P+N*am[...,None]
# la tela descansa sobre el cuerpo: se aparta de peto, hombros y brazos
def aparta(P):
    z=np.clip(P[...,2],342,522).ravel();X=P.reshape(-1,3);a,b,yc,xc,n_=TO.sec(z);rf=(np.abs((X[:,0]-xc)/a)**n_+np.abs((X[:,1]-yc)/b)**n_)**(1/n_);h=np.where(X[:,1]<20,19.,9.);esc_=(a+h)/a;k=np.maximum(esc_/np.maximum(rf,1e-3),1);k=np.where(X[:,2]>524,1,k);X=X.copy();X[:,0]=xc+(X[:,0]-xc)*k;X[:,1]=yc+(X[:,1]-yc)*k
    for s_ in (1,-1):
        e=np.array([s_,1,1.]);A_,B_=SHO*e,COD*e;d_=B_-A_;t_=np.clip(((X-A_)@d_)/(d_@d_),0,1.);C_=A_+t_[:,None]*d_;v=X-C_;l=np.linalg.norm(v,axis=1);r_=np.interp(t_,[0,.25,1],[42,36,33]);k=np.maximum(r_/np.maximum(l,1e-6),1)[:,None];X=C_+v*k
    return X.reshape(P.shape)
for _ in range(3):
    P=aparta(P);Q_=P.copy();w_s=np.linspace(0,1,NT)[None,:,None]*.55;Q_[:-1]=P[:-1]*(1-w_s)+w_s*(np.roll(P[:-1],1,0)+np.roll(P[:-1],-1,0))/2;Q_[-1]=Q_[0];P=np.where(back[:,None,None]>.5,P,Q_)
P=aparta(P);du=np.roll(P[:-1],-1,0)-np.roll(P[:-1],1,0);dt=np.gradient(P[:-1],axis=1);N2=nz(np.cross(du,dt));N2=np.r_[N2,N2[:1]];N2=N2 if (N2*N).sum()>0 else -N2
lc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,-1],axis=0),axis=1))];lt=np.cumsum(np.linalg.norm(np.diff(P,axis=1,prepend=P[:,:1]),axis=2),axis=1);V=[];q=[];F=[];M=[]
for c_,(of,mt) in enumerate(((2.4,'tela'),(-2.4,'forro'))):
    b=len(V)*((NF+1)*NT);V.append((P+N2*of).reshape(-1,3));q.append(np.stack([np.repeat(u[:,None],NT,1),np.repeat(T,NF+1,0),np.full((NF+1,NT),float(c_))],-1).reshape(-1,3))
    for i in range(NF):
        for j in range(NT-1): a=c_*(NF+1)*NT+i*NT+j;d=a+NT;f=[(a,a+1,d+1),(a,d+1,d)];F+=f;M+=[mt]*2
n1=(NF+1)*NT;F=np.array(F);V=np.vstack(V);k=(NF//4)*2*(NT-1)+12;nn=np.cross(V[F[k,1]]-V[F[k,0]],V[F[k,2]]-V[F[k,0]]);m0=np.array(M)=='tela';s=1 if nn@N2[NF//4,6]>0 else -1;F[m0 if s<0 else ~m0]=F[m0 if s<0 else ~m0][:,::-1]
PR['capa']=dict(V=V,F=F,M=np.array(M,dtype=object),W=np.ones(len(F)),q=np.vstack(q),ang=85,esc=1.);IN.append(('capa',I3,np.zeros(3),'capa'));EX['capa']=dict(hem=P[:,-1],g=np.where(u<=.5,g_,360-g_),u=u,Nf=NF,Nt=NT,lc=lc,lt=lt,N=N2[:,-1],largo=lt[:,-1].max())
# cordón trenzado del borde y flecos cortos
P_=P[:-1,-1]-np.array([0,0,1.2]);O_=N2[:-1,-1];b_=barrido(P_[::2],9.5,8.5,lambda i:O_[::2],'cordon',sec=np.array([(np.cos(a),np.sin(a)) for a in np.arange(8)/8*2*np.pi]),cerrado=True,wb=());b_.q[:,0]=np.repeat(np.arange(len(P_[::2]))/len(P_[::2]),8);b_.q[:,1]=np.tile(np.arange(8)/8,len(P_[::2]));pon('cordon',b_,'capa',ang=85,esc=.6)
rg=np.random.default_rng(4);V=[];F=[];q=[];n_=300;uu=(np.arange(n_)+.5)/n_;gt=np.interp(uu,u,np.where(u<=.5,g_,360-g_));ga=np.minimum(gt,360-gt);k_=ga<121
Pi=np.stack([np.interp(uu,u,P[:,-1,i]) for i in range(3)],1);Ni=np.stack([np.interp(uu,u,N2[:,-1,i]) for i in range(3)],1);Ti=nz(np.gradient(Pi,axis=0))
for i in np.nonzero(k_)[0]:
    p0=Pi[i]-np.array([0,0,4.]);w=2.1;l=9+3.5*rg.random();dn=nz(np.array([0,0,-1.])+Ni[i]*(.25+.3*rg.random())+Ti[i]*rg.normal()*.18);b=len(V);V+=[p0-Ti[i]*w,p0+Ti[i]*w,p0+Ni[i]*2.2,p0-Ni[i]*1.6,p0+dn*l];q+=[(-1,0,0),(1,0,0),(0,0,1),(0,0,-1),(0,1,0)];F+=[(b,b+2,b+4),(b+2,b+1,b+4),(b+1,b+3,b+4),(b+3,b,b+4)]
m=Ma(V,F,'fleco',None,q);vv=m.V;f=m.F.reshape(-1,4,3);ok=[];
for i in range(len(f)):
    c_=vv[f[i].ravel()].mean(0);a_=vv[f[i]];vol=np.einsum('ij,ij->',a_[:,0]-c_,np.cross(a_[:,1]-c_,a_[:,2]-c_));ok.append(f[i] if vol>0 else f[i][:,::-1])
m.F=np.vstack(ok);PR['flecos']=dict(V=m.V,F=m.F,M=m.M,W=m.W,q=m.q,ang=80,esc=.3);IN.append(('flecos',I3,np.zeros(3),'capa'))
# borlas
pon('borla',torno([(6,0),(3.6,4.4),(-2,6.4),(-8.6,4.4),(-9.4,5.9),(-12.4,5.9),(-12.8,4.8),(-18,7.7),(-27,9.2),(-36,9.6),(-35,0)],(0,0,0),(0,0,1),18,'borla',liso=True),None,ang=50,esc=.95)
v=PR['borla'];a=np.arctan2(v['V'][:,1],v['V'][:,0]);k_=v['V'][:,2]<-12.4;r=1+.11*np.where(k_,np.cos(a*9),0);v['V'][:,:2]*=r[:,None]
mid=(np.interp(uu,u,np.where(u<=.5,g_,360-g_))>121.5)&(np.interp(uu,u,np.where(u<=.5,g_,360-g_))<238.5);la=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Pi,axis=0),axis=1))];lo,hi=la[mid][0],la[mid][-1]
for l in np.linspace(lo+5,hi-5,18): p0=np.array([np.interp(l,la,Pi[:,i]) for i in range(3)]);n_=nz(np.array([np.interp(l,la,Ni[:,i]) for i in range(3)]));z_=nz(np.array([0,0,1.])-n_*np.array([1,1,0])*.10);x_=nz(np.cross([0,1.,0],z_));inst('borla',np.c_[x_,np.cross(z_,x_),z_],p0-z_*8.5+n_*1.,'capa')
# embozo: rollo de tela recogido en el broche
ns,nf=88,18;t=np.arange(ns)/ns*2*np.pi;f=np.arange(nf+1)/nf*2*np.pi;V=[];q=[];ab_=np.degrees(np.minimum(t,2*np.pi-t));Rx,Ry_=84,86;cx=np.c_[Rx*np.sin(t),-1-Ry_*np.cos(t),np.interp(ab_,[0,25,60,110,180],[508,512,521,527,529])];hv=np.interp(ab_,[0,10,26,55,90,140,180],[9,11.5,18,25,28,29,28]);hh=np.interp(ab_,[0,10,26,55,90,180],[7,9,14,19.5,21.5,21])
ra=nz(np.c_[np.sin(t),-np.cos(t),0*t]);tw=np.where(t<np.pi,1,-1)*np.interp(ab_,[0,180],[0,2.6])
for i in range(ns):
    for j,a in enumerate(f):
        k=np.abs(np.sin(1.5*(a+tw[i]*.55)+.35*np.sin(3*t[i])));r=1+.21*(k**.55-.72);V.append(cx[i]+ra[i]*np.cos(a)*hh[i]*r+np.array([0,0,1])*np.sin(a)*hv[i]*r);q.append((t[i]*86,a*24,k))
F=[]
for i in range(ns):
    for j in range(nf): a,b=i*(nf+1)+j,((i+1)%ns)*(nf+1)+j;F+=[(a,b,b+1),(a,b+1,a+1)]
V=np.array(V);q=np.array(q);F=np.array(F);
m=Ma(V,F,'embozo',None,q);k=[(V[F[:,0]]-np.repeat(cx,2*nf,0))*np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])];m.F=F if k[0].sum()>0 else F[:,::-1];pon('embozo',m,'embozo',ang=50,esc=.92)
# ============================================================ guarda
def suma(t): return sum(len(PR[n]['F']) for n,*_ in IN)
EX.update(MN=MN,SHO=SHO,COD=COD,dA=dA,CB=CB,cad=(A0,A1,A2),tpb=tpb,TO=TO,MU=MU,CÑ=CÑ,CA=CA,ojos={k:PR[k]['V'].mean(0) for k in ('ojo_L','ojo_R','boca')})
pickle.dump(dict(PR=PR,IN=IN,EX={k:v for k,v in EX.items() if k not in('TO','MU','CÑ','CA')}),open('m1.pkl','wb'));print('protos',len(PR),'piezas',len(IN),'caras',suma(0),'| únicas',sum(len(p['F']) for p in PR.values()));T={}
for n,*_ in IN: T[n]=T.get(n,0)+len(PR[n]['F'])
print(sorted(T.items(),key=lambda x:-x[1])[:22])
