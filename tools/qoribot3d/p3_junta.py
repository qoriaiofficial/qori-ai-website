"""Paso 3: aligera las partes del modelo base y junta todo en una sola lista de piezas."""
import numpy as np, pickle
from p2_piezas import *
import bpy
def aligera(V,F,n,sm=0,zona=None):
    if sm: W=suave(V,F,sm);V=W if zona is None else V+(W-V)*zona(V)[:,None]
    bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new('m');me.from_pydata(V.tolist(),[],F.tolist());me.update();o=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o
    w=o.modifiers.new('w','WELD');w.merge_threshold=.0006
    d=o.modifiers.new('d','DECIMATE');d.ratio=min(1,n/len(F));d.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();e.calc_loop_triangles();return np.array([v.co for v in e.vertices]),np.array([t.vertices for t in e.loop_triangles])
def zc(V):      # solo suaviza lo reconstruido: arriba del casco y el borde del mentón
    d=V-np.array([0,0,.47]);r=np.linalg.norm(d,axis=1);a=np.degrees(np.arctan2(d[:,2],-d[:,1]));e=np.degrees(np.arcsin(d[:,2]/r));b_=np.degrees(np.arcsin(np.clip(d[:,0]/r,-1,1)))
    up=(d[:,2]>.12)&(a>25)&(a<160)&(np.abs(b_)<84);fr=(np.abs(b_)>13)&(np.abs(b_)<24);w=np.where(up,np.where(fr,.0,1.),0);w=np.maximum(w,np.clip(1-np.abs(e+40)/9,0,1)*(np.abs(b_)<70));return w
OUT={}
for k,n,sm,z,h in (('casco',11000,60,zc,'head'),('botaI',3600,0,None,'shin.L'),('botaD',3600,0,None,'shin.R'),('torso_bruto',6500,4,None,'torso'),('bolsa',800,6,None,'pelvis')):
    V,F=aligera(Z[k+'_V'],Z[k+'_F'],n,sm,z);nom={'torso_bruto':'torso','botaI':'bota_L','botaD':'bota_R'}.get(k,k);OUT[nom]=dict(V=V,F=F,M=np.array(['base']*len(F)),H=np.array([h]*len(V)));print(nom,len(F))
for k,p in Pc.items():
    V,F,M,H=p.V,p.F,np.array(p.M),np.array(p.H)
    if k=='capa':      # el forro pesa la mitad
        o=M=='forro';keep=~o
    OUT[k]=dict(V=V,F=F,M=M,H=H)
print('caras',sum(len(o['F']) for o in OUT.values()),'vértices',sum(len(o['V']) for o in OUT.values()));pickle.dump(OUT,open('p3.pkl','wb'))
