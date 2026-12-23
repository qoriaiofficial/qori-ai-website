"""Paso 3: materiales. Cada detalle se dibuja con distancia exacta a sus trazos (color, relieve, brillo y metal), en coordenadas de los renders."""
import numpy as np,pickle,cv2,time,os,sys,numba as nb,trimesh,multiprocessing as mp
from scipy import ndimage as nd
from trimesh.ray.ray_pyembree import RayMeshIntersector
T=2048;D=pickle.load(open('m2.pkl','rb'));PR,IN,EX=D['PR'],D['IN'],D['EX'];tx=np.load('texel.npz');tid,bar=tx['t'],tx['b'].astype(float);t0=time.time()
ks=list(PR);off=np.r_[0,np.cumsum([len(PR[k]['V']) for k in ks])];cat=lambda c:np.vstack([PR[k][c] for k in ks]);VV,QQ,UU=cat('V'),cat('q'),cat('uv');FF=np.vstack([PR[k]['F']+off[i] for i,k in enumerate(ks)]);MM=np.concatenate([PR[k]['M'].astype(str) for k in ks]);WW=np.concatenate([PR[k]['W'] for k in ks]);PP=np.concatenate([[i]*len(PR[k]['F']) for i,k in enumerate(ks)])
fn=np.cross(VV[FF[:,1]]-VV[FF[:,0]],VV[FF[:,2]]-VV[FF[:,0]]);a3=np.linalg.norm(fn,axis=1);fn/=np.maximum(a3,1e-9)[:,None];uv=UU[FF]*T;a2=np.abs((uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,2,0]-uv[:,0,0])*(uv[:,1,1]-uv[:,0,1]))
ok=tid>=0;f=tid[ok];b=bar[ok][:,:,None];P=(VV[FF[f]]*b).sum(1);Q=(QQ[FF[f]]*b).sum(1);N=fn[f].copy();part=PP[f];mat=MM[f];can=WW[f]<.1;n=len(P)
col=np.zeros((n,3));met=np.zeros(n);rug=np.full(n,.6);emi=np.zeros((n,3));alt=np.zeros(n);S=lambda *c:np.array(c,float)/255
_k=part==ks.index('casco');N[_k]=(PR['casco']['NK'][f[_k]-np.nonzero(PP==ks.index('casco'))[0][0]]*b[_k]).sum(1);N[_k]/=np.linalg.norm(N[_k],axis=1,keepdims=True)
def ss(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
@nb.njit(cache=True,parallel=True)
def _rn(P,s):
    o=np.empty(P.shape[0])
    for q in nb.prange(P.shape[0]):
        v=0.;X=np.floor(P[q]);fr=P[q]-X;w=fr*fr*(3-2*fr)
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    k=(int(X[0])+a)*374761393+(int(X[1])+b)*668265263+(int(X[2])+c)*1274126177+s*982451653;k=(k^(k>>13))*1274126177;k=k^(k>>16);r=(k&0xffff)/65535.;v+=r*(w[0] if a else 1-w[0])*(w[1] if b else 1-w[1])*(w[2] if c else 1-w[2])
        o[q]=v
    return o
def rn(Q,s=0): Q=np.asarray(Q,float);Q=np.c_[Q,np.zeros((len(Q),3-Q.shape[1]))] if Q.shape[1]<3 else Q;return _rn(np.ascontiguousarray(Q+1000.),s)
def hs(a,b,s=0): k=(np.asarray(a,np.int64)*374761393+np.asarray(b,np.int64)*668265263+s*982451653);k=(k^(k>>13))*1274126177;return ((k^(k>>16))&0xffff)/65535.
@nb.njit(cache=True,parallel=True)
def _ds(U,V,s):
    o=np.empty(len(U))
    for i in nb.prange(len(U)):
        m=1e9;x,y=U[i],V[i]
        for j in range(len(s)):
            ax,ay,bx,by=s[j,0],s[j,1],s[j,2],s[j,3];dx,dy=bx-ax,by-ay;l=dx*dx+dy*dy+1e-12;t=min(1.,max(0.,((x-ax)*dx+(y-ay)*dy)/l));d=(x-ax-t*dx)**2+(y-ay-t*dy)**2
            if d<m: m=d
        o[i]=m**.5
    return o
def dist(U,V,L):
    s=np.array([[*a,*b] for l in L for a,b in zip(l[:-1],l[1:])],float);return _ds(np.ascontiguousarray(U,float),np.ascontiguousarray(V,float),s) if len(s) else np.full(len(U),1e9)
def pon(ix,c,a=1.,me=None,ru=None,al=None):
    a=np.broadcast_to(np.asarray(a,float),len(ix));A=a[:,None];col[ix]=col[ix]*(1-A)+np.asarray(c)*A
    if me is not None: met[ix]=met[ix]*(1-a)+me*a
    if ru is not None: rug[ix]=rug[ix]*(1-a)+ru*a
    if al is not None: alt[ix]+=al*a
sel=lambda *ns:np.nonzero(np.isin(part,[i for i,k in enumerate(ks) if k in ns]))[0]
C=dict(crema=S(217,187,155),oro=S(224,160,62),oro_o=S(132,82,26),bronce=S(168,108,44),oscuro=S(44,42,44),goma=S(70,68,67),negro=S(9,9,11),visor=S(7,8,11),cuero=S(92,64,42),cuero_c=S(112,80,54))
def trazo(ix,u,v,L,w,prof,oro=.85,som=.5,fino=.55):
    """surco con relleno de oro envejecido y sombra a los lados"""
    d=dist(u,v,L);k=d<w*4+2;i2=ix[k];d=d[k];p3=P[i2];w_=w*(.75+.5*rn(p3*.16,5));pon(i2,S(118,82,52),(1-ss(w_*.5,w_*2.1,d))*som);a=1-ss(w_*fino,w_*fino+.55,d);c=np.where((rn(p3*.10,6)<oro)[:,None],S(206,142,48),S(92,62,38));pon(i2,c,a*.95,None);g=(rn(p3*.10,6)<oro);met[i2]=np.maximum(met[i2],a*g*.85);rug[i2]=rug[i2]*(1-a*g)+.36*a*g;alt[i2]-=prof*(1-ss(w_*.35,w_*1.35,d))
def marcas(u0,u1,v0,v1,m,s,esc=1.):
    r=np.random.default_rng(s);o=[]
    for _ in range(m):
        x,y=r.uniform(u0,u1),r.uniform(v0,v1);a=r.choice([0,90,180,270])+r.normal()*9;l=r.uniform(3.5,9.5)*esc;d=np.array([np.cos(np.radians(a)),np.sin(np.radians(a))]);p=[(x,y),(x+d[0]*l,y+d[1]*l)]
        if r.random()<.55: e=np.array([-d[1],d[0]])*r.choice([-1,1])*l*r.uniform(.25,.55);p.append((p[-1][0]+e[0],p[-1][1]+e[1]))
        o.append(p)
    return o
def H(cx,cy,a,b,g=0):
    """emblema andino: dos ganchos enfrentados unidos por una barra"""
    L=[[(-.13,.30),(-.13,1),(-1,1),(-1,-1),(-.13,-1),(-.13,-.30)],[(-.40,.50),(-.68,.50),(-.68,-.50),(-.40,-.50),(-.40,-.12)],[(-.40,.10),(.40,.10)]];L+= [[(-x,-y) for x,y in l] for l in L[:2]]+[[(-.40,-.12),(.40,-.12)]];c,s=np.cos(np.radians(g)),np.sin(np.radians(g));return [[(cx+(x*a)*c-(y*b)*s,cy+(x*a)*s+(y*b)*c) for x,y in l] for l in L]
def chakana(cx,cy,r):
    p=[(1,3),(1,2),(2,2),(2,1),(3,1)];q=p+[(y,-x) for x,y in p]+[(-x,-y) for x,y in p]+[(-y,x) for x,y in p];o=[(cx+x*r/3,cy+y*r/3) for x,y in q];t=np.arange(13)/12*2*np.pi;return [o+[o[0]],[(cx+np.cos(a)*r*.27,cy+np.sin(a)*r*.27) for a in t]]
def escalera(x0,x1,y,h,k):
    """greca escalonada en banda"""
    o=[];d=(x1-x0)/k
    for i in range(k): a=x0+i*d;o.append([(a,y),(a,y+h*.34),(a+d*.17,y+h*.34),(a+d*.17,y+h*.67),(a+d*.34,y+h*.67),(a+d*.34,y+h),(a+d*.62,y+h),(a+d*.62,y+h*.67),(a+d*.79,y+h*.67),(a+d*.79,y+h*.34),(a+d*.96,y+h*.34),(a+d*.96,y)])
    return o
def grab(ix,u,v,L,w,prof,osc=.75):
    """grabado en metal: surco oscuro y borde pulido"""
    d=dist(u,v,L);k=d<w*3+2;i2=ix[k];d=d[k];a=1-ss(w*.5,w*.5+.6,d);pon(i2,C['oro_o'],a*osc,None,.5);b_=np.exp(-((d-w*1.25)/.5)**2);rug[i2]=rug[i2]*(1-.45*b_)+.14*.45*b_;alt[i2]-=prof*(1-ss(w*.3,w*1.15,d))
def tachas(ix,u,v,L,r,h):
    for x,y in L: d=np.hypot(u-x,v-y);k=d<r*1.7;i2=ix[k];d=d[k];alt[i2]+=h*np.sqrt(np.maximum(1-(d/r)**2,0));pon(i2,C['oro_o'],np.exp(-((d-r*1.12)/(.22*r))**2)*.75)
# ================================ materiales base
def base(m):
    ix=np.nonzero(mat==m)[0];p3=P[ix];return ix,p3
ix,p3=base('crema');v=(rn(p3*.018,40)-.5)*.045;gr=rn(p3*.05,42);pon(ix,C['crema']*(1+v)[:,None]*np.c_[1+0*v,1-.035*gr,1-.09*gr],1.,0.,.40);rug[ix]+=(rn(p3*.13,43)-.5)*.13;alt[ix]+=0
k=can[ix];pon(ix[k],S(236,212,184),.55,None,.32);d_=ix[k];a=ss(.60,.70,rn(P[d_]*.16,46));pon(d_,S(204,144,58),a*.85,.8,.35)
g=9.;c0=np.floor(p3/g);k1=hs(c0[:,0]*7+c0[:,2],c0[:,1],20);cen=(c0+.25+.5*np.stack([hs(c0[:,0]+c0[:,1]*13,c0[:,2],21+i) for i in range(3)],-1))*g;dd=np.linalg.norm(p3-cen,axis=1);rad=.45+.75*hs(c0[:,0],c0[:,2]+c0[:,1]*5,30);a=(k1>.72)*(1-ss(rad*.7,rad*1.35,dd));pon(ix,np.where((k1>.86)[:,None],S(196,138,52),S(126,92,64)),a*.85);alt[ix]-=a*.35
def oro(ix,t=1.):
    p3=P[ix];v=(rn(p3*.02,50)-.5)*.0;pon(ix,C['oro']*t*(1+v)[:,None],1.,1.,.235);rug[ix]+=(rn(p3*.045,52)-.5)*.13;alt[ix]+=0
    a=ss(.70,.82,rn(p3*.10,56))*ss(.42,.62,rn(p3*.35,57));pon(ix,C['bronce'],a*.0,None,.44);sc=ss(.90,.97,rn(p3*np.array([1.3,1.3,.10]),58))*ss(.5,.65,rn(p3*.03,59));rug[ix]+=.12*sc
    k=can[ix];pon(ix[k],S(248,196,98),.65,None,.15)
oro(np.nonzero(mat=='oro')[0]);oro(np.nonzero(mat=='bronce')[0],.62)
for m_,c_,me,ru,am in (('oscuro',C['oscuro'],.35,.42,.10),('goma',C['goma'],0,.58,.16),('negro',C['negro'],0,.5,.05),('visor',C['visor'],0.,.055,0),('esmalte',S(12,66,86),.25,.16,.22),('lente',S(8,62,86),.0,.07,.1),('forro',S(66,20,20),0,.95,.2),('fleco',S(124,28,26),0,.9,.25)):
    ix,p3=base(m_);v=(rn(p3*.03,3)-.5)*am+(rn(p3*.17,4)-.5)*am*.7;pon(ix,c_*(1+v)[:,None],1.,me,ru);k=can[ix];pon(ix[k],np.minimum(c_*1.5+.03,1),.5)
    if m_=='goma': alt[ix]+=(rn(p3*.7,7)-.5)*.22-(1-ss(.0,.03,np.abs(rn(p3*.05,8)-.5)))*.25
    pass
for m_ in ('cuero','cuero_c'):
    ix,p3=base(m_);v=(rn(p3*.025,60)-.5)*.26+(rn(p3*.12,61)-.5)*.16;pon(ix,C[m_]*(1+v)[:,None],1.,0.,.52);gr=rn(p3*.5,62);alt[ix]+=(gr-.5)*.26;rug[ix]+=(rn(p3*.1,63)-.5)*.16;a=ss(.66,.80,rn(p3*.07,64))*ss(.45,.6,rn(p3*.33,65));pon(ix,S(178,142,100),a*.45);k=can[ix];pon(ix[k],S(182,140,94),.50,None,.42)
ix,p3=base('cian');pon(ix,S(0,20,26),1.,0,.85);emi[ix]=S(0,232,255)
ix,p3=base('ambar');q_=Q[ix];pon(ix,S(110,60,10),1.,0,.3);l_=np.exp(-((np.abs(q_[:,0])-12.5)/9)**2-((q_[:,1]-399)/7)**2);emi[ix]=S(255,166,28)*(.45+.75*l_)[:,None]
# ================================ casco
Zy=lambda L:[[(x-X0,945.-y) for x,y in l] for l in L];X0=521.;ix=sel('casco');ix=ix[mat[ix]=='crema'];p3=P[ix];N_=N[ix];x,y,z=p3.T
ex=lambda e:[(e*np.cos(a),e*np.sin(a)) for a in np.linspace(0,2*np.pi,73)];t=np.linspace(0,2*np.pi,97);sup=lambda e:[((102+e)*np.sign(np.cos(a))*abs(np.cos(a))**(2/3.3),636+(59+e)*np.sign(np.sin(a))*abs(np.sin(a))**(2/3.3)) for a in t]
fr=y<-8;L=Zy([[(398,285),(408,284),(414,287)],[(405,283),(410,262),(420,250),(433,242),(452,238),(472,235)],[(463,398),(470,376)],[(418,366),(420,378),(431,386),(443,389)],[(497,386),(497,380),(549,380),(549,386)],[(497,386),(504,386)],[(549,386),(541,386)],[(575,398),(583,380),(597,374)],[(405,344),(408,352),(406,360)]]);X0=519.;L+=Zy([[(641,285),(631,284),(625,287)],[(636,283),(630,262),(620,250),(606,242),(588,238),(568,235)],[(634,344),(630,352)],[(601,366),(599,376)]])
k=fr;trazo(ix[k],x[k],z[k],L,1.25,.95,.55);e=(np.abs(x/102)**3.4+np.abs((z-636)/59)**3.4)**(1/3.4);kk=np.nonzero(fr&(e>1.0)&(e<1.5))[0];dl=np.abs((e[kk]-1.232)*66);pon(ix[kk],S(120,86,58),(1-ss(.4,2.2,dl))*.55);alt[ix[kk]]-=(1-ss(.5,1.6,dl))*.75;i2=ix[fr&(e<1.05)];pon(i2,S(60,46,38),.65)
rg=marcas(-112,112,552,745,14,3);rg=[l for l in rg if (abs(l[0][0]/128)**3+abs((l[0][1]-636)/82)**3)>1 and abs(l[0][0])>42];trazo(ix[fr],x[fr],z[fr],rg,1.0,.55,.9)
X0=545.;la=(np.abs(x)>52)&(y<80)&(y>-74);Ly=lambda L:[[(X0-a,945.-b) for a,b in l] for l in L];L=Ly([[(537,250),(539,232),(546,214)],[(562,214),(585,222),(602,234),(611,242)],[(484,300),(462,299),(440,300),(428,302)],[(431,352),(452,347),(468,362),(486,372),(506,378)],[(538,360),(541,374),(546,386)],[(575,374),(592,366),(612,362)],[(462,241),(470,247)],[(620,388),(638,382),(648,370)]]);trazo(ix[la],y[la],z[la],L,1.25,.95,.5)
rg=[l for l in marcas(-70,76,556,740,18,5) if np.hypot(l[0][0]-8,l[0][1]-634)>64];trazo(ix[la],y[la],z[la],rg,1.,.55,.9)
X0=512.;at=(y>28)&(np.abs(x)<86);Lb=lambda L:[[(-(a-X0),945.-b) for a,b in l] for l in L];L=Lb([[(440,206),(442,240),(443,264),(426,284),(421,300),(399,308)],[(583,206),(583,240),(582,262),(600,280),(606,290)],[(597,294),(604,304),(626,308)],[(436,392),(440,374),(446,350),(454,345),(515,344),(575,345),(582,352),(588,376),(592,390)],[(515,344),(515,362)],[(400,352),(418,376)]]);trazo(ix[at],x[at],z[at],L,1.3,1.,.4)
trazo(ix[at],x[at],z[at],[l for l in marcas(-82,82,560,735,13,9) if abs(l[0][0])>62 or l[0][1]<602],1.,.55,.9)
# audífonos, lentes e ícono
ix=sel('audi');q=Q[ix];an=q[:,0]/54.5;s_=q[:,1];r_=q[:,2];k=(s_>108)&(s_<126)&(r_>53);tt=np.abs(((an/(2*np.pi)*12+.5)%1)-.5)*2*np.pi*54.5/12;d=np.maximum(tt-1.1,np.abs(s_-115)-7);a=(1-ss(-.4,.7,d))*k;pon(ix,C['oro_o'],a*.8);alt[ix]-=a*1.;grab(ix[(s_>130.5)&(r_>40)],s_[(s_>130.5)&(r_>40)],0*s_[(s_>130.5)&(r_>40)],[[(134.5,0),(134.5,.1)]],1.,.6)
tt=np.abs(((an/(2*np.pi)*24+.5)%1)-.5)*2*np.pi*37/24;k=(r_<41)&(r_>32.5)&(s_>141);d=np.maximum(tt-.8,np.abs(r_-36.6)-2.6);a=(1-ss(-.3,.6,d))*k;pon(ix,C['oro_o'],a*.75);alt[ix]-=a*.6
ix=sel('lente');u,v=P[ix][:,1]-8,P[ix][:,2]-634;r_=np.hypot(u,v);gl=[[(0,25),(0,17)],[(0,18),(-6.5,7),(6.5,7),(0,18)],[(-21,2.5),(-13,-1.5),(-5,1),(0,2.5),(5,1),(13,-1.5),(21,2.5)],[(-21,2.5),(-18,-3.5),(-13,-1.5)],[(21,2.5),(18,-3.5),(13,-1.5)],[(-9.5,-5),(-12,-12.5),(0,-17.5),(12,-12.5),(9.5,-5)],[(0,2),(0,-24)]];d=dist(u,v,gl);pon(ix,S(5,44,64),ss(12,30,r_)*.8);a=1-ss(1.35,2.1,d);h_=np.exp(-np.maximum(d-1.4,0)/3.4);emi[ix]=S(14,206,246)[None]*np.maximum(a,h_*.42)[:,None]+S(2,52,78)[None]*(1-r_/34)[:,None]*.5
# banda, nuca, soporte
ix=sel('banda');u,v=Q[ix][:,0],Q[ix][:,1];G_=np.radians(1)*115;bo=[[(-36.5,25),(-41,42),(-44.5,70),(-48,100),(-48,144)],[(-33,140),(-33,344)],[(-34,22),(34,22)]];bo+=[[(-a,b) for a,b in l] for l in bo[:2]];v0=v.min();grab(ix,u,v,[[(a,max(b,v0+4.5)) for a,b in l] for l in bo],1.1,.8);
for s_ in (1,-1): grab(ix,s_*u,v,[[(41.5,y_),(41.5,y_+4),(44.2,y_+4),(44.2,y_+8),(41.5,y_+8),(41.5,y_+11)] for y_ in np.arange(74,128,15.)],.85,.6)
grab(ix,v,u,escalera(156,206,-26,9,4)+escalera(156,206,17,9,4),.95,.7);tachas(ix,u,v,[(s_*a,b_) for s_ in(1,-1) for a,b_ in((37.5,v0+10),(48.5,146))],2.6,1.7)
ix=sel('greca_f','greca_n','marco_f','marco_n','nuca2','emblema');pon(ix,S(238,182,84),.35)
for nm,(a0,b0,a1,b1) in dict(marco_f=(0,0,0,0)).items(): pass
ix=sel('banda');q=Q[ix];k=(np.abs(q[:,0])<31)&(q[:,2]>5.5);mf=PR['marco_f']['q'];mn=PR['marco_n']['q'];k=k&(((q[:,1]>mf[:,1].min()+3)&(q[:,1]<mf[:,1].max()-3))|((q[:,1]>mn[:,1].min()+3)&(q[:,1]<mn[:,1].max()-3)));pon(ix[k],C['oro_o']*1.15,.72,None,.42);rug[ix[k]]+=(rn(P[ix[k]]*.3,71)-.5)*.2
ix=sel('nuca');u,v=Q[ix][:,0],Q[ix][:,1];h1,h4=PR['nuca']['q'][:,1].min(),PR['nuca']['q'][:,1].max();grab(ix,np.abs(u),v,[[(52.5,h1+6),(52.5,h1+53),(24,h1+53)]],1.1,.8);tachas(ix,np.abs(u),v,[(52.5,h1+4)],2.2,1.4)
ix=sel('asa');u,v=Q[ix][:,0],Q[ix][:,1];tt=np.abs((u/30+.5)%1-.5)*30;a=(1-ss(.5,1.2,tt));pon(ix,C['oro_o'],a*.7);alt[ix]-=a*.7
# ================================ plumas
for i,(k_,c1,c2,cr) in enumerate((('pl_roja1',S(202,32,36),S(120,14,22),S(70,18,20)),('pl_amar',S(250,186,30),S(214,120,8),S(140,74,10)),('pl_azul',S(18,112,184),S(6,56,112),S(10,28,52)),('pl_verde',S(112,176,30),S(44,104,16),S(30,58,14)),('pl_roja2',S(206,36,40),S(120,14,22),S(70,18,20)))):
    ix=sel(k_);u,v,h_=Q[ix].T;L_=v.max();qz=np.char.endswith(mat[ix].astype(str),'_q');wm=np.abs(u[~qz]).max();j=v-np.abs(u)*.95;r1=rn(np.c_[j*.42,np.abs(u)*.02,(u>0)*7.],80+i);r2=rn(np.c_[j*.11,0*j,(u>0)*7.],90+i);e=np.abs(u)/wm;m_=np.clip(.12+.66*e+.55*(r2-.5)+.5*(r1-.5)+.25*(v/L_-.3),0,1);pon(ix,c2*(1-m_)[:,None]+c1*m_[:,None],1.,0,.52);ed=ss(.72,1.,e)*.28;pon(ix,np.minimum(c1*1.18+.05,1),ed);ba=np.abs((j/2.1)%1-.5)*2;alt[ix]+=.42*ba*ss(.8,2.5,np.abs(u))+.5*(r1-.5);hu=(rn(np.c_[j*.16,0*j,(u>0)*9.],95+i)>.80)*ss(.35,.8,e);pon(ix,c2*.7,hu*.5);alt[ix]-=hu*.5;pon(ix,cr,(1-ss(1.2,4.5,np.abs(u)))*.55*(~qz));pon(ix[qz],cr*.9+.02,.85,0,.38)
# ================================ torso
FY=lambda L,x0=521.:[[(a-x0,945.-b) for a,b in l] for l in L]
ix=sel('peto');u,v=Q[ix][:,0],Q[ix][:,1];L=FY([[(440,512),(452,516),(462,526)],[(602,512),(590,516),(580,526)],[(455,543),(466,541),(480,547)],[(587,543),(576,541),(562,547)],[(521,574),(521,580)]]);trazo(ix,u,v,L,1.15,.8,.5);trazo(ix,u,v,marcas(-70,70,385,436,7,12,.8)+FY([[(474,530),(480,537)],[(486,548),(492,541),(496,545)],[(500,556),(506,550)],[(544,553),(538,547)],[(556,540),(562,545),(566,538)],[(568,528),(574,533)]]),1.0,.55,.95);tachas(ix,np.abs(u),v,[(72,Zz) for Zz in (436,)],2.6,1.5)
ix=sel('abdomen');u,v=Q[ix][:,0],Q[ix][:,1];trazo(ix,u,v,[[(0,420),(0,372)],[(-40,412),(-46,388),(-58,376)],[(40,412),(46,388),(58,376)]]+marcas(-58,58,364,400,3,15,.8),1.05,.7,.6)
for i in range(4):
    ix=sel(f'costilla{i}')
    if not len(ix): continue
    u,v=Q[ix][:,0],Q[ix][:,1];u0,u1,v0,v1=u.min()+3,u.max()-3,v.min(),v.max();trazo(ix,u,v,[[(u0+7,v0+10),(u1-7,v0+8)]]+marcas(u0+6,u1-6,v0+8,v1-4,2,20+i,.8),1.,.65,.7);tachas(ix,u,v,[(u0+9,v1-8)],2.4,1.5)
ix=sel('marco_g');u,v=Q[ix][:,0],Q[ix][:,1];ro=lambda e:[(0,486+e*1.25),(52.5+e*1.15,443.5),(0,372-e*1.6),(-52.5-e*1.15,443.5),(0,486+e*1.25)];grab(ix,u,v,[ro(-4.3)],.95,.8);grab(ix,u,v,[[(0,486),(0,474)],[(0,372),(0,387)],[(52.5,443.5),(41,443.5)],[(-52.5,443.5),(-41,443.5)]],.8,.6)
tachas(ix,u,v,[(s_*26.2,y_) for s_ in(1,-1) for y_ in(466.6,405.6)],1.9,1.2)
# gema (neutra: el color lo pone el material)
ix=sel('gema');u,v,h_=Q[ix].T;hx=[(-19,464),(19,464),(33.5,444),(18.5,419),(-18.5,419),(-33.5,444)];r=[(0,474.5),(42,443.5),(0,386.7),(-42,443.5)];g2=[hx+[hx[0]]]+[[(0,444),p] for p in hx]+[[r[0],hx[0]],[r[0],hx[1]],[r[1],hx[1]],[r[1],hx[2]],[r[1],hx[3]],[r[2],hx[3]],[r[2],hx[4]],[r[3],hx[4]],[r[3],hx[5]],[r[3],hx[0]]];d=dist(u,v,g2);a=1-ss(.45,1.25,d);r_=np.hypot(u/42,(v-441)/46);fc=hs((f[ix]*0+np.round(N[ix][:,0]*40)).astype(int),np.round(N[ix][:,2]*40).astype(int),3);li=np.clip(1.05-.75*r_,.2,1)*(.80+.35*fc);pon(ix,np.repeat(np.clip(.55+.35*fc,0,1)[:,None],3,1),1.,0,.05);emi[ix]=np.clip(li[:,None]*.74+a[:,None]*.45,0,1);alt[ix]+=0
# cinturón, hebilla, arnés
ix=sel('cinto');u,v=Q[ix][:,0],Q[ix][:,1];tt=np.abs((u/5.2)%1-.5)*5.2
for zz in (345.4,362.4): d=np.maximum(np.abs(v-zz)-.55,1.6-tt);a=1-ss(-.2,.6,d);pon(ix,S(206,164,108),a*.9);alt[ix]+=.6*a;alt[ix]-=.5*np.exp(-((v-zz)/1.3)**2)
grab(ix,np.abs(u),v,[[(26+7*k_,354),(26.1+7*k_,354)] for k_ in range(0)],1.3,.8)
ix=sel('hebilla');u,v=Q[ix][:,0],945-Q[ix][:,1];J=[[(-6.5,580.4),(-22.8,580.4),(-22.8,596.7),(-12.5,596.7)],[(-15.4,592.4),(-15.4,587),(-6.8,587),(-6.8,592.4)],[(-24.5,606.3),(-7.3,606.3)],[(-16.8,612.5),(-16.8,624.4),(-6.6,624.4),(-6.6,617.8),(-11.4,617.8)]];J+=[[(-a,b_) for a,b_ in l] for l in J]+[[(-7.3,593.8),(7.3,593.8),(7.3,609.6),(-7.3,609.6),(-7.3,593.8)],[(-2.6,599),(2.6,599),(2.6,604.4),(-2.6,604.4),(-2.6,599)],[(0,576),(0,592)],[(0,611),(0,630)]];trazo(ix,u,v,J,1.45,1.35,1.2,.65)
for nm in ('arnes','arnes_o'):
    ix=sel(nm);ix=ix[mat[ix]!='oro'];u,v=Q[ix][:,0],Q[ix][:,1];w=np.abs(u).max()-2.6;tt=np.abs((v/4.4)%1-.5)*4.4;d=np.maximum(np.abs(np.abs(u)-w)-.45,1.4-tt);a=1-ss(-.2,.6,d);pon(ix,S(208,168,112),a*.8);alt[ix]+=.5*a
ix=sel('arnes_o');ix=ix[mat[ix]=='oro'];u,v=Q[ix][:,0],Q[ix][:,1];grab(ix,u,v,[[(-7,-4),(-7,4),(-3,4),(-3,0),(3,0),(3,4),(7,4),(7,-4)]],.9,.75)
ix=sel('broche');u,v=P[ix][:,0],P[ix][:,2]-508;r_=np.hypot(u,v);k=mat[ix]=='esmalte';pon(ix[k],S(4,34,48),ss(8,15,r_[k])*.7);ix=ix[~k];u,v=u[~k],v[~k];an=np.arctan2(v,u);tt=np.abs((an/(2*np.pi)*16)%1-.5)*2*np.pi*20/16;r_=r_[~k];d=np.maximum(tt-.7,np.abs(r_-20.3)-1.7);a=1-ss(-.3,.6,d);pon(ix,C['oro_o'],a*.7);alt[ix]-=.6*a
# pelvis
ix=sel('pelvis_f');u,v=Q[ix][:,0],Q[ix][:,1];trazo(ix,u,v,[[(0,300),(0,276)],[(-3,276),(3,276)],[(-60,328),(-48,317),(-40,319)],[(60,328),(48,317),(40,319)]]+marcas(-44,44,284,330,4,31,.8),1.05,.65,.8)
ix=sel('bolsa');u,v=Q[ix][:,0],Q[ix][:,1];k=mat[ix]!='oro';c_=78*1.35;tt=np.abs((v/4.4)%1-.5)*4.4;d=np.maximum(np.abs(np.abs(u-c_+1)-14.2)-.45,1.4-tt);a=(1-ss(-.2,.6,d))*k;pon(ix,S(208,168,112),a*.8);alt[ix]+=.5*a
# ================================ piernas
ix=sel('muslo');u,v=Q[ix][:,0],Q[ix][:,1];cx=6.;L=[[(cx-12,281),(cx+13,281),(cx+13,227),(cx-12,227),(cx-12,281)],[(cx-8,275),(cx+9,275),(cx+9,270),(cx-8,270)],[(cx-6,239),(cx-6,234),(cx+8,234),(cx+8,239)],[(cx-12,262),(cx-27,262),(cx-33,274)],[(-70,208),(-46,212),(-30,207)],[(70,240),(52,236),(38,240),(24,236)],[(56,215),(56,236)],[(cx,227),(cx,206)],[(-60,246),(-60,226),(-46,226)],[(96,250),(96,214)],[(150,262),(150,232),(178,232)],[(120,240),(136,240),(136,216)]];trazo(ix,u,v,L[:3],1.35,1.05,1.1,.6);trazo(ix,u,v,L[3:],1.15,.8,.35);t=np.linspace(np.pi*.05,np.pi*.95,14);trazo(ix,u,v,[[(81.6+15*np.cos(a),189+15*np.sin(a)) for a in t]],1.1,.8,.6);trazo(ix,u,v,marcas(-100,190,175,285,13,41,.85),1.,.55,.95)
ix=sel('caña');u,v=Q[ix][:,0]*1.12,Q[ix][:,1];L=H(0,118,25,17)+H(92*1.12,127,23,16)+H(180*1.12,125,26,18)+H(-92*1.12,127,23,16);trazo(ix,u,v,L,1.5,1.25,1.2,.65)
trazo(ix,u,v,[[(0,148),(0,136)],[(0,100),(0,95)],[(103,158),(103,145)],[(103,110),(103,96)],[(202,174),(202,144)],[(202,106),(202,86)],[(-103,158),(-103,145)],[(54,150),(54,132),(62,124),(62,100)],[(-54,150),(-54,132),(-62,124),(-62,100)],[(150,166),(150,128),(158,118),(158,92)],[(-148,166),(-148,128)]],1.15,.85,.35);trazo(ix,u,v,marcas(-150,240,75,160,13,51,.85),1.,.55,.95)
ix=sel('pie');p3=P[ix];x_=p3[:,0]-101;y_=-p3[:,1];z_=p3[:,2];t=np.linspace(-1,1,17);trazo(ix,x_,y_,[[(58*a,-2+22*(1-a*a)) for a in t],[(38*a,48+14*(1-a*a)) for a in t],[(0,20),(0,100)],[(-20,58),(-20,46),(-6,46)],[(20,58),(20,46),(6,46)],[(-52,40),(-42,52),(-40,80)],[(52,40),(42,52),(40,80)]],1.2,.85,.55);trazo(ix,x_,y_,marcas(-46,46,20,98,5,61,.8),1.,.55,.95)
ix=sel('suela');x_,y_,z_=P[ix].T;th=np.degrees(np.arctan2(x_-101,-(y_+15)));k=np.abs(N[ix][:,2])<.4;alt[ix[k]]+=0;a=(1-ss(.5,1.2,np.abs(z_-23.5)))*k;pon(ix,C['oro_o'],a*.6);alt[ix]-=.6*a
for a0,w in ((20,1.),(-20,1.),(62,1.),(-62,1.),(118,1.),(-118,1.),(165,1.),(-165,1.)): d=np.abs(th-a0)*1.35;a=(1-ss(.5,1.3,d))*k*(z_>18);pon(ix,C['oro_o'],a*.75);alt[ix]-=.9*a
a=(1-ss(0,9,z_))*k;pon(ix,S(84,58,34),a*.16*rn(P[ix]*.12,66),None,.4)
ix=sel('puntera');u,v=Q[ix][:,0],Q[ix][:,1];grab(ix,u,v,escalera(-26,26,34.5,6,6),.85,.65)
ix=sel('rodillera');x_,y_,z_=Q[ix].T;k=(N[ix][:,1]<-.35)&(np.abs(x_)<27.5);grab(ix[k],x_[k],z_[k],[[(-21,-22),(21,-22),(21,9),(-21,9),(-21,-22)]],1.1,.85);grab(ix[k],x_[k],z_[k],chakana(0,-6.5,11.5),1.15,1.);tachas(ix[k],np.abs(x_[k]),z_[k],[(17.4,-18.4),(17.4,5.4)],1.9,1.2)
# ================================ brazos y manos
g0=EX['guante_a0'];ix=sel('guante');ix=ix[mat[ix]=='crema'];an=Q[ix][:,0]/46.6;s_=Q[ix][:,1];L=[];LS=[]
for i,a0 in enumerate([g0[0],g0[1],g0[2],g0[0]+180]):
    d=(np.degrees(an)-a0+180)%360-180;u=np.radians(d)*40;trazo(ix,u,s_,H(0,50,20.5,14.5),1.45,1.2,1.2,.65);trazo(ix,u,s_,[[(0,24),(0,33)],[(0,67),(0,77)]]+marcas(-30,30,29,74,2,71+i,.7),1.05,.65,.85);trazo(ix,u,s_,[[(31,26),(31,40),(33,44),(33,75)]],1.05,.8,.4);trazo(ix,u,s_,[[(-24,17),(-24,20)],[(8,17),(8,20)],[(20,17),(20,20)]],1.,.6,.5)
ix=sel('guante');ix=ix[mat[ix]=='oro'];s_=Q[ix][:,1];r_=Q[ix][:,2];k=r_>45;grab(ix[k],s_[k],0*s_[k],[[(82.2,0),(82.2,.1)],[(86.4,0),(86.4,.1)]],.85,.7);an=Q[ix][:,0]/46.6;tt=np.abs((an/(2*np.pi)*20)%1-.5)*2*np.pi*46/20;d=np.maximum(np.abs(tt)-1.4,np.abs(s_-84.3)-1.3);a=(1-ss(-.4,.5,d))*k;pon(ix,C['oro_o'],a*.8);alt[ix]-=.7*a
ix=sel('dorso_m');u,v=Q[ix][:,0],Q[ix][:,1];trazo(ix,u,v,[[(-12,-16),(-12,-9),(12,-9),(12,-16)],[(0,-9),(0,4)],[(-24,12),(-12,12)],[(24,12),(12,12)]],1.05,.7,.8)
ix=sel('brazo');an=Q[ix][:,0];s_=Q[ix][:,1];trazo(ix,an,s_,[[(k_*24.,34),(k_*24.,44)] for k_ in range(8)]+marcas(0,190,33,50,5,83,.7),1.,.6,.7)
# ================================ brújula y mochila
Rb=[k for k in IN if k[0]=='brujula'][0];ix=sel('brujula');nb_=np.array([-.62,-.78,.03]);nb_/=np.linalg.norm(nb_);d3=P[ix]-EX['CB'];s_=d3@nb_;pe=d3-np.outer(s_,nb_);r_=np.linalg.norm(pe,axis=1);xb=np.cross([0,0,1.],nb_);xb/=np.linalg.norm(xb);yb=np.cross(nb_,xb);an=np.arctan2(pe@yb,pe@xb);k=mat[ix]=='esmalte';v=rn(P[ix]*.09,85);pon(ix[k],S(16,88,112),(v[k]*.6));pon(ix[k],S(3,26,40),ss(22,31,r_[k])*.7);tt=np.abs((an/(2*np.pi)*16+.5)%1-.5)*2*np.pi*27/16;d=np.maximum(tt-.6,np.abs(r_-27)-1.8);a=(1-ss(-.3,.6,d))*k;pass
k=(~k)&(r_>33)&(r_<43)&(s_>5);tt=np.abs((an/(2*np.pi)*32+.5)%1-.5)*2*np.pi*38/32;d=np.maximum(tt-.75,np.abs(r_-37.4)-2.1);a=(1-ss(-.3,.6,d))*k;pon(ix,C['oro_o'],a*.8);alt[ix]-=.8*a
rq=lambda x,z,cx,cz,w,h_,r:np.hypot(np.maximum(np.abs(x-cx)-w/2+r,0),np.maximum(np.abs(z-cz)-h_/2+r,0))+np.minimum(np.maximum(np.abs(x-cx)-w/2+r,np.abs(z-cz)-h_/2+r),0)-r
ix=sel('moch_t');u,v=Q[ix][:,0],Q[ix][:,1];d=rq(u,v,0,434.5,144,173,22);tt=np.abs(((u+v)/5.4)%1-.5)*5.4;a=(1-ss(-.2,.6,np.maximum(np.abs(d+7.5)-.55,1.7-tt)));pon(ix,S(214,176,120),a*.85);alt[ix]+=.6*a-.45*np.exp(-((d+7.5)/1.4)**2);a=np.exp(-((v-(945-432.))/1.)**2)*(np.abs(u)<40);alt[ix]-=.9*a;pon(ix,S(70,48,30),a*.7)
ix=sel('moch');d=np.abs(P[ix][:,1]-134);k=np.abs(N[ix][:,1])<.6;a=np.exp(-(d/1.3)**2)*k;alt[ix]-=1.1*a;pon(ix,S(58,38,24),a*.8)
ix=sel('riel');u,v=np.abs(Q[ix][:,0]),Q[ix][:,1];grab(ix,u,v,[[(53.5,398),(53.5,404),(50.5,404),(50.5,410),(56.5,410),(56.5,416)],[(53.5,470),(53.5,476),(50.5,476),(50.5,482),(56.5,482),(56.5,488)]],.9,.7);tachas(ix,u,v,[(54,504),(54,436)],2.2,1.4)
ix=sel('pestillo');u,v=Q[ix][:,0],Q[ix][:,1];grab(ix,u,v,escalera(-20,20,339,11,4),1.,.8)
ix=sel('luz_m');u,v=Q[ix][:,0],Q[ix][:,1];tachas(ix,np.abs(u),v,[(26.6,409),(26.6,389)],1.3,.9)
# ================================ tejidos: punto por punto
RO,NA,AM,OL,PI_,OS=S(168,36,24),S(214,88,28),S(230,170,44),S(92,84,44),S(52,78,92),S(48,40,40)
def telar(s,v,A,B,sem,w=3.1,hh=2.7,cx=None):
    """color por punto de tejido: rombos anidados de bordes dentados sobre fondo rojo con manchas"""
    i,j=np.floor(s/w),np.floor(v/hh);sc,vc=(i+.5)*w,(j+.5)*hh;wx=(rn(np.c_[sc*.028,vc*.028],sem)-.5)*15;wy=(rn(np.c_[sc*.028,vc*.028],sem+1)-.5)*13;x,y=(sc+wx)/A,(vc+wy)/B;je=(hs(i,j,sem+2)-.5)*.055
    a1,b1=np.floor(x+.5),np.floor(y+.5);d1=np.abs(x-a1)+np.abs(y-b1)*1.02;a2,b2=np.floor(x)+.5,np.floor(y)+.5;d2=np.abs(x-a2)+np.abs(y-b2)*1.02;m=d1<=d2;d=np.where(m,d1,d2)+je;h1=np.where(m,hs(a1,b1,sem+3),hs(a2*2,b2*2,sem+4));h2=np.where(m,hs(a1,b1,sem+5),hs(a2*2,b2*2,sem+6));nz_=rn(np.c_[sc*.06,vc*.06],sem+7);nz2=rn(np.c_[sc*.05,vc*.07],sem+8)
    c=np.where((nz_>.56)[:,None],PI_,np.where((nz_<.38)[:,None],OL,RO));c=np.where(((nz2>.68)&(nz_<=.56))[:,None],NA,c);c=np.where(((nz2<.24))[:,None],OS,c);c=np.where((np.abs(nz2-.68)<.022)[:,None],AM,c)
    pal1=np.stack([NA,RO,OL,AM,RO]);pal2=np.stack([OS,PI_,AM,RO,RO]);pal3=np.stack([AM,RO,OS,AM,PI_]);P_=np.where((h1<.42)[:,None,None],pal1,np.where((h1<.76)[:,None,None],pal2,pal3));e=.90+.22*h2
    for k_,li in zip((4,3,2,1,0),(.44,.35,.285,.175,.085)): c=np.where((d<li*e)[:,None],P_[:,k_],c)
    v_=.82+.34*hs(i,j,sem+9);c=c*v_[:,None]*[.90,.84,.84]
    a=(s/w-i)*2-1;f_=np.abs(a);bb=(v/hh+.55*f_)%1;h_=np.sqrt(np.maximum(1-(2*f_-1)**2,0))*np.sin(np.pi*bb)**.6;return np.clip(c*(.66+.44*h_)[:,None],0,1),h_
ix=sel('capa');u,tq,c_=Q[ix].T;cp=EX['capa'];s=np.interp(u,cp['u'],cp['lc']);Lg=np.interp(u,cp['u'],cp['lt'][:,-1]);sm=nd.gaussian_filter1d(Lg,1) if 0 else Lg;vq=tq*Lg;Lt=cp['lc'][-1];k=mat[ix]=='tela';s0=s-Lt/2
c,h_=telar(s0[k],(vq-Lg)[k]-9,76.,64.,100);i2=ix[k];col[i2]=c;alt[i2]+=h_*.95;rug[i2]=.88;met[i2]=0
r=(Lg-vq)[k];st=np.floor(r/2.7)
for lo,hi,co_ in ((0,4,S(110,24,24)),(4,7,S(150,34,24)),(7,10,S(232,142,40)),(10,12.7,S(150,34,24)),(12.7,14.6,S(58,44,46))): a=((r>=lo)&(r<hi));i3=i2[a];col[i3]=co_*(.70+.42*h_[a])[:,None]*(.86+.28*hs(np.floor(s0[k][a]/3.1),st[a],7))[:,None]
i2=ix[~k];s1,v1=s0[~k],vq[~k];a=np.sin(s1/3.1*np.pi)*.5+.5;pon(i2,S(74,22,22)*(.8+.4*rn(np.c_[s1*.03,v1*.03],8))[:,None],.8);alt[i2]+=a*.3
ix=sel('embozo');s,v,k_=Q[ix].T;c,h_=telar(s*1.+v*.35,v*1.2,64.,44.,140,2.9,2.5);col[ix]=c;alt[ix]+=h_*.85;rug[ix]=.9;met[ix]=0;pon(ix,S(40,14,14),(1-ss(.05,.42,k_))*.72)
ix=sel('cordon');u,v=Q[ix][:,0]*Lt,Q[ix][:,1];w=(u/7.+v*2)%1;h_=np.sin(np.pi*w)**.7;col[ix]=(S(164,36,28)*(.55+.55*h_)[:,None])*(.85+.3*rn(np.c_[u*.6,v*20],9))[:,None];alt[ix]+=1.1*h_;rug[ix]=.88
ix=sel('borla');an=np.arctan2(P[ix][:,1],P[ix][:,0]);z_=P[ix][:,2];hi=np.abs(np.sin(an*18+rn(np.c_[z_*.12,an*3],10)*2.4));h2=rn(np.c_[an*9,z_*.05,0*z_],11);col[ix]=S(176,32,28)*(.50+.45*hi+.25*(h2-.5))[:,None];alt[ix]+=.75*hi*(z_<-12.6);k=(z_>-12.6)&(z_<-9);w=(an/(2*np.pi)*14+(z_+12)/3.4)%1;hq=np.sin(np.pi*w);col[ix[k]]=S(140,24,24)*(.55+.5*hq[k])[:,None];alt[ix[k]]+=.7*hq[k];k=z_>-9;hq=np.abs(np.sin(an*8+z_*.35));col[ix[k]]=S(184,36,30)*(.6+.45*hq[k])[:,None];alt[ix[k]]+=.6*hq[k];rug[ix]=.8
ix=sel('flecos');v=Q[ix][:,1];col[ix]=S(150,36,30)*(.62+.5*v)[:,None]
print('pintado',round(time.time()-t0,1),'s')
# ================================ oclusión: rayos de verdad sobre el conjunto
PRI={}
for nm,R,t,h in IN: PRI.setdefault(nm,(R,t,h))
AV=[];AF=[];nO=0
for nm,R,t,h in IN:
    if nm in('flecos','ojo_L','ojo_R','boca'): continue
    p=PR[nm];v=p['V']@R.T+t;AV.append(v);AF.append(p['F']+nO);nO+=len(v)
AV,AF=np.vstack(AV),np.vstack(AF);im=np.full((T,T),-1);im[ok]=np.arange(n);su=im[::2,::2];su=su[su>=0];PW=np.zeros((len(su),3));NW=np.zeros((len(su),3));ps=part[su]
for i,k in enumerate(ks):
    m=ps==i
    if m.any(): R,t,_=PRI[k];PW[m]=P[su[m]]@R.T+t;NW[m]=(N[su[m]]@np.linalg.inv(R))*1.;NW[m]/=np.linalg.norm(NW[m],axis=1,keepdims=True)
nf=[];NR=40;rgn=np.random.default_rng(2);DI=rgn.normal(size=(NR,3));DI/=np.linalg.norm(DI,axis=1,keepdims=True)
def _ao(rn_):
    a,b=rn_;R=RayMeshIntersector(trimesh.Trimesh(AV,AF,process=False));o=np.zeros(b-a);CF=AV[AF].mean(1)
    for d in DI: dv=NW[a:b]*1.02+d;dv/=np.linalg.norm(dv,axis=1,keepdims=True);h=R.intersects_first(PW[a:b]+NW[a:b]*.9,dv);l=np.linalg.norm(CF[np.maximum(h,0)]-PW[a:b],axis=1);o+=(h>=0)*np.clip(1.15-l/95,0,1)
    return 1-o/NR
cs=np.linspace(0,len(su),17).astype(int)
with mp.get_context('fork').Pool(4) as po: ao_=np.concatenate(po.map(_ao,list(zip(cs[:-1],cs[1:]))))
A=np.full((T//2,T//2),np.nan);A[im[::2,::2]>=0]=ao_;m=np.isnan(A);id_=nd.distance_transform_edt(m,return_distances=False,return_indices=True);A=A[tuple(id_)];w=cv2.GaussianBlur((~m).astype('f4'),(0,0),1.1);A=np.where(m,A,cv2.GaussianBlur(np.where(m,0,A).astype('f4'),(0,0),1.1)/np.maximum(w,1e-3));A=cv2.resize(A.astype('f4'),(T,T),interpolation=cv2.INTER_LINEAR);ao=np.clip(A[ok],0,1)**1.05;print('oclusión',round(time.time()-t0,1),'s')
lum=emi.max(1)>.05
# el cristal refleja en los bordes, pero no detrás de los ojos ni de la sonrisa
_v=sel('visor');_e=(np.abs(P[_v][:,0]/92)**3+np.abs((P[_v][:,2]-628)/44)**3)**(1/3);ao[_v]=.10+.90*ss(.92,1.12,_e)
k_=np.where(met>.5,.42+.58*ss(.12,.85,ao),.50+.50*ss(.08,.90,ao));k_=np.where(lum,1,k_);tn=np.where((met>.5)[:,None],np.stack([k_**.8,k_,k_**1.35],1),np.stack([k_**.78,k_,k_**1.16],1));col*=tn;rug=np.clip(rug+(met>.5)*(1-ss(.1,.6,ao))*.22,.04,1)
# ================================ normales desde el relieve
Hm=np.zeros((T,T),'f4');Hm[ok]=alt;Hm=np.where(ok,Hm,0);sc=np.sqrt(a2/np.maximum(a3,1e-9));se=np.zeros((T,T),'f4');se[ok]=np.clip(sc[f],.2,6);lab=np.where(ok,1,0)
def der(ax):
    a=np.roll(Hm,-1,ax);b=np.roll(Hm,1,ax);oa=np.roll(ok,-1,ax);ob=np.roll(ok,1,ax);d=np.where(oa&ob,(a-b)/2,np.where(oa,a-Hm,np.where(ob,Hm-b,0)));return d
gx,gy=der(1)*se,der(0)*se;gx=np.clip(gx,-1.6,1.6);gy=np.clip(gy,-1.6,1.6);NM=np.dstack([-gx,gy,np.ones_like(gx)]);NM/=np.linalg.norm(NM,axis=2,keepdims=True)
id_=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True)
def ll(a,fondo=None): o=np.zeros((T,T)+a.shape[1:],'f4');o[ok]=a;return o[tuple(id_)]
NM=NM[tuple(id_)];g8=lambda a:(np.clip(a,0,1)*255+.5).astype('u1')
cv2.imwrite('t_color.png',g8(ll(col))[...,::-1]);cv2.imwrite('t_orm.png',cv2.resize(g8(np.dstack([ll(ao),ll(rug),ll(met)])),(T//2,T//2),interpolation=cv2.INTER_AREA)[...,::-1]);cv2.imwrite('t_normal.png',g8(NM*.5+.5)[...,::-1]);cv2.imwrite('t_emi.png',cv2.resize(g8(ll(emi)),(T//2,T//2),interpolation=cv2.INTER_AREA)[...,::-1]);print('listo',round(time.time()-t0,1),'s')
