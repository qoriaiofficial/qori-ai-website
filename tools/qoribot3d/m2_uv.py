"""Paso 2: reparte la textura. Cada pieza repetida o en espejo comparte su trozo, así hay más detalle por píxel. Empaquetador propio sobre un atlas de 2048."""
import numpy as np,pickle,xatlas,time,numba as nb,sys
from ras import _ras
from scipy.sparse.csgraph import connected_components;from scipy.sparse import coo_matrix
T=2048;ALTO=404;H1=344;D=pickle.load(open('m1.pkl','rb'));PR,IN,EX=D['PR'],D['IN'],D['EX'];t0=time.time()
at=xatlas.Atlas();K=[k for k in PR if k!='capa']
ESC=dict(nucleo=.22,pelvis0=.22,muslo_i=.2,suela=.72,moch=.62,moch_t=.95,suela_b=.15,cuello=.35,embozo=.85,hombro=.35,hombrera=.4,bolsa=.8,rodilla=.45,cadera=.45,codo=.4,dorso=.25,pelvis_t=.4,rollo=.6,hebilla_m=.75,perno_b=.9,cinto_b=.45,visor=.35,flecos=.2,cordon=.55,asa_m=.6)
ESC['caña_i']=.25
for k in K: PR[k]['esc']=ESC.get(k,PR[k]['esc'])
GF={};
for k in K:
    p=PR[k];p.setdefault('uvp',np.full((len(p['V']),2),np.nan));fi=np.isfinite(p['uvp'][:,0])[p['F']].all(1);GF[k]=fi
    if (~fi).any(): vm=np.unique(p['F'][~fi]);r=np.full(len(p['V']),0);r[vm]=np.arange(len(vm));p['vx']=vm;at.add_mesh((p['V'][vm]*p['esc']).astype('f4'),r[p['F'][~fi]].astype('u4'))
co=xatlas.ChartOptions();co.max_cost=9.;co.normal_deviation_weight=.35;co.normal_seam_weight=.4;co.straightness_weight=2.;co.max_iterations=2;po=xatlas.PackOptions();po.padding=1;po.create_image=False;po.texels_per_unit=1.;po.resolution=0;at.generate(co,po);print('área px²',round(sum(np.abs(np.cross(np.c_[x[f[:,1]]-x[f[:,0]],0*f[:,0]],np.c_[x[f[:,2]]-x[f[:,0]],0*f[:,0]])[:,2]).sum()/2 for _,_,x,f in [])),'xatlas',at.chart_count,'islas',round(time.time()-t0,1),'s')
IS=[];i=0
for k in K:
    p=PR[k];fi=GF[k];VM=[];F2=[];UV=[];of=[]
    if fi.any(): vm=np.unique(p['F'][fi]);r=np.full(len(p['V']),0);r[vm]=np.arange(len(vm));VM.append(vm);F2.append(r[p['F'][fi]]);UV.append(p['uvp'][vm]*p['esc']);of.append(np.nonzero(fi)[0])
    if (~fi).any(): vm,f,uv=at[i];i+=1;b=sum(map(len,VM));VM.append(p['vx'][vm]);F2.append(f.astype(int)+b);UV.append(uv*[at.width,at.height]);of.append(np.nonzero(~fi)[0])
    p['VM'],p['F2'],p['uv'],of=np.concatenate(VM),np.vstack(F2),np.vstack(UV),np.concatenate(of);p['M'],p['W']=p['M'][of],p['W'][of]
    if 'NK' in p: p['NK']=p['NK'][of]
    f=p['F2'];n=len(p['VM']);g=coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(n,n));c=connected_components(g,False)[1]
    for u in np.unique(c[f[:,0]]): v=np.nonzero(c==u)[0];x=p['uv'][v];IS.append([k,v,x-x.min(0),f[c[f[:,0]]==u]])
print('islas',len(IS))
@nb.njit(cache=True)
def _raspa(P,F,w,h):
    m=np.zeros((h,w),nb.b1)
    for a,b,c in F:
        ax,ay,bx,by,cx,cy=P[a,0],P[a,1],P[b,0],P[b,1],P[c,0],P[c,1];ar=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        x0=max(int(np.floor(min(ax,bx,cx)-1)),0);x1=min(int(np.ceil(max(ax,bx,cx)+1)),w-1);y0=max(int(np.floor(min(ay,by,cy)-1)),0);y1=min(int(np.ceil(max(ay,by,cy)+1)),h-1);s=1. if ar>0 else -1.;l1=np.hypot(bx-ax,by-ay)+1e-9;l2=np.hypot(cx-bx,cy-by)+1e-9;l3=np.hypot(ax-cx,ay-cy)+1e-9
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px,py=x+.5,y+.5
                if s*((bx-ax)*(py-ay)-(px-ax)*(by-ay))/l1>-.75 and s*((cx-bx)*(py-by)-(px-bx)*(cy-by))/l2>-.75 and s*((ax-cx)*(py-cy)-(px-cx)*(ay-cy))/l3>-.75: m[y,x]=True
    return m
@nb.njit(cache=True)
def _cabe(oc,cy,cx,ys,xs,h,w,y0):
    H,W=oc.shape
    for y in range(y0,H-h+1):
        x=0
        while x<=W-w:
            ok=True
            for i in range(len(ys)):
                if oc[y+ys[i],x+xs[i]]: ok=False;break
            if ok: return y,x
            x+=1
    return -1,-1
def empaca(t):
    C=2;W,H=T//C,(T-ALTO)//C;oc=np.zeros((H,W),bool);L=[]
    for i,(k,v,x,f) in enumerate(IS):
        q=x*t/C;d=q.max(0)
        if d[1]>d[0]: q=np.c_[q[:,1],d[0]-q[:,0]];ro=1;d=d[::-1]
        else: ro=0
        L.append((i,q+1.,int(np.ceil(d[0]+2)),int(np.ceil(d[1]+2)),ro))
    L.sort(key=lambda a:(-a[3],-a[2]));o={};yb=hb=wb=0
    for i,q,w,h,ro in L:
        k,v,x,f=IS[i];ix=np.full(v.max()+1,-1);ix[v]=np.arange(len(v));m=_raspa(q,ix[f],w,h);ys,xs=np.nonzero(m);rg=np.random.default_rng(1).permutation(len(ys));y,xx=_cabe(oc,0,0,ys[rg],xs[rg],h,w,max(yb-8,0) if (h==hb and w<=wb) else 0)
        if y<0: return None
        yb,hb,wb=y,h,w
        oc[y+ys,xx+xs]=True;o[i]=(q+[xx,y])*C
    return o,oc.mean()
lo,hi,be=1.2,2.4,None
for _ in range(7):
    t=(lo+hi)/2;r=empaca(t)
    print(round(t,3),'cabe' if r else 'no cabe',round(time.time()-t0,1))
    if r: lo=t;be=(t,r)
    else: hi=t
t,(o,oc)=be;print('densidad',round(t,3),'texeles por px de render · ocupación',round(oc,3),round(time.time()-t0,1),'s')
for k in K: PR[k]['uv2']=np.zeros((len(PR[k]['VM']),2))
for i,q in o.items(): k,v,x,f=IS[i];PR[k]['uv2'][v]=(q+[0,ALTO])/T
for k in K: p=PR[k];p['V'],p['q'],p['F'],p['uv']=p['V'][p['VM']],p['q'][p['VM']],p['F2'],p['uv2'];_=[p.pop(x,0) for x in('VM','F2','uv2','uvp','vx')];
p=PR['capa'];u,tt,c=p['q'].T;p['uv']=np.c_[(3+(T-6)*u)/T,np.where(c<.5,2+(H1-4)*tt,H1+2+(ALTO-H1-5)*tt)/T]
# mapa por texel
ks=list(PR);off=np.r_[0,np.cumsum([len(PR[k]['V']) for k in ks])];FF=np.vstack([PR[k]['F']+off[i] for i,k in enumerate(ks)]);UU=np.vstack([PR[k]['uv'] for k in ks]);t_,z_,b_=_ras(np.c_[UU*T-.5,np.zeros(len(UU))],FF.astype(np.int64),T,T);print('cobertura',(t_>=0).mean().round(3))
np.savez('texel.npz',t=t_,b=b_.astype('f4'));pickle.dump(D,open('m2.pkl','wb'))
