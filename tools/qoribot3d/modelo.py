import pickle,numpy as np
from vista import *
COL=dict(oro=(.85,.62,.2),bronce=(.45,.3,.15),crema=(.93,.87,.78),base=(.93,.87,.78),oscuro=(.22,.21,.2),goma=(.33,.32,.31),tela=(.7,.22,.12),forro=(.35,.12,.08),fleco=(.6,.1,.08),borla=(.7,.12,.1),cuero=(.45,.33,.24),cuero2=(.38,.27,.18),lampara=(1,.8,.2),turquesa=(.1,.45,.5),azulb=(.08,.3,.42),pluma_roja1=(.8,.15,.12),pluma_roja2=(.8,.15,.12),pluma_amarilla=(.95,.7,.15),pluma_azul=(.1,.4,.7),pluma_verde=(.35,.65,.12))
def carga(f='p3.pkl',sin=()):
    O=pickle.load(open(f,'rb'));vs,fs,m,p,n=[],[],[],[],0
    for k,o in O.items():
        if any(k.startswith(s) for s in sin): continue
        vs.append(o['V']);fs.append(o['F']+n);n+=len(o['V']);m+=list(o['M']);p+=[k]*len(o['F'])
    return np.vstack(vs),np.vstack(fs),np.array(m),np.array(p),O
