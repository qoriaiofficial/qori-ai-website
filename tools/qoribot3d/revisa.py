"""Mide el GLB: pies en el suelo sin patinar ni hundirse, bucles sin salto, 4 dedos por mano, pesos."""
import numpy as np,pickle,json,struct
d=pickle.load(open('p6.pkl','rb'));HU,POS,B,AN=d['HU'],d['POS'],d['B'],d['AN'];ID={h:i for i,h in enumerate(HU)}
b=open('qoribot_raw.glb','rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bi=b[28+n:]
def ac(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];t={5126:'f4',5121:'u1',5125:'u4'}[a['componentType']];return np.frombuffer(bi,t,a['count']*c,v['byteOffset']).reshape(-1,c)
at=j['meshes'][0]['primitives'][0]['attributes'];P=ac(at['POSITION']).astype(float);V=np.c_[P[:,0],-P[:,2],P[:,1]];J=ac(at['JOINTS_0']);W=ac(at['WEIGHTS_0'])
def q2R(q): w,x,y,z=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def pose(Q,T):
    R=np.zeros((len(HU),3,3));t=np.zeros((len(HU),3))
    for h in HU:
        i=ID[h];p=B[h][0];r=q2R(Q[i])
        if p is None: R[i]=r;t[i]=POS[i]
        else: k=ID[p];R[i]=R[k]@r;t[i]=t[k]+R[k]@(POS[i]-POS[k]+(T if h=='pelvis' else 0))
    return R,t
def piel(R,t,m): 
    o=np.zeros((m.sum(),3))
    for a in range(4): i=J[m,a];o+=W[m,a][:,None]*(np.einsum('nij,nj->ni',R[i],V[m]-POS[i])+t[i])
    return o
f={k:(J[np.arange(len(J)),W.argmax(1)]==ID['foot.'+k]) for k in 'LR'};print('suma de pesos',W.sum(1).min().round(4),W.sum(1).max().round(4))
FPS=dict(quieto=10,habla=14,saluda=24,camina=24,senala=20)
for a,(t,Q,T) in AN.items():
    mn=[];an={'L':[],'R':[]}
    for i in range(len(t)):
        R,tt=pose(Q[i],T[i]);z=[]
        for k in 'LR': o=piel(R,tt,f[k]);z.append(o[:,2].min()+1);an[k].append(np.r_[o.mean(0),o[:,2].min()+1])
        mn.append(min(z))
    mn=np.array(mn);sal=max(np.abs(np.abs((Q[0]*Q[-1]).sum(-1))-1).max(),np.abs(T[0]-T[-1]).max());v=np.degrees(2*np.arccos(np.clip(np.abs((Q[1:]*Q[:-1]).sum(-1)),0,1)));x=f'{a:8s} suelo: mín {mn.min():+.4f} máx {mn.max():+.4f} | salto del bucle {sal:.5f} | giro máx por cuadro {v.max():.1f}° ({HU[v.max(0).argmax()]})'
    if a!='camina': x+=' | pies quietos '+str(max(np.ptp(np.array(an[k])[:,:3],axis=0).max() for k in 'LR').round(5))
    else:
        for k in 'LR': q=np.array(an[k]);ap=q[:,3]<.004;dy=np.diff(q[:,1])*FPS[a];ok=ap[1:]&ap[:-1];x+=f' | {k} apoyado {ap.mean():.0%} velocidad {dy[ok].mean():.3f}±{dy[ok].std():.3f}'
    print(x)
print('dedos por mano',{k:sorted({h[:-3] for h in HU if h.endswith('1.'+k) and h[:-3] in('thumb','index','middle','ring','pinky','little')}) for k in 'LR'});print('animaciones',[x['name'] for x in j['animations']])
