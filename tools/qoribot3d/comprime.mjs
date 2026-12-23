// node comprime2.mjs entrada.glb salida.glb proporcion carpetaTexturas [movil]
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,KHRTextureBasisu,EXTTextureWebP} from '@gltf-transform/extensions';import {resample,prune,dedup,meshopt,simplifyPrimitive,weldPrimitive} from '@gltf-transform/functions';import {MeshoptEncoder,MeshoptDecoder,MeshoptSimplifier} from 'meshoptimizer';import {readFileSync,statSync,existsSync} from 'fs';
const [,,ent,sal,ratio='1',tex,movil='',webp='']=process.argv;await MeshoptEncoder.ready;await MeshoptDecoder.ready;await MeshoptSimplifier.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const d=await io.read(ent);const res=[];
await d.transform(prune({keepLeaves:true}),dedup());
if(+ratio<1)for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives()){if(p.getMaterial().getName()!=='QoriBot')continue;const A=n=>p.getAttribute(n).getArray(),P=A('POSITION'),N=A('NORMAL'),U=A('TEXCOORD_0'),J=A('JOINTS_0'),W=A('WEIGHTS_0'),I=new Uint32Array(p.getIndices().getArray()),n=P.length/3;
  // atributos que se cuidan al simplificar: normal, textura y hueso principal
  const at=new Float32Array(n*6);for(let i=0;i<n;i++){at.set([N[i*3],N[i*3+1],N[i*3+2],U[i*2],U[i*2+1],0],i*6)}
  const [r,e]=MeshoptSimplifier.simplifyWithAttributes(I,new Float32Array(P),3,at,6,[.35,.35,.35,2.2,2.2,0],null,Math.floor(I.length*+ratio/3)*3,.004,[]);p.getIndices().setArray(new Uint32Array(r));res.push('simplificado a '+r.length/3+' caras, error '+e.toFixed(5))}
await d.transform(prune({keepLeaves:true,keepAttributes:true}));
let kt=0;if(webp){d.createExtension(EXTTextureWebP).setRequired(true);const sharp=(await import('sharp')).default,L={color:[1024,74],normal:[768,76],orm:[512,70],emi:[512,76]};for(const t of d.getRoot().listTextures()){const [l,q]=L[t.getName()];const b=await sharp(`${tex}/t_${t.getName()}.png`).resize(l,l,{kernel:'lanczos3'}).webp({quality:q,effort:6,smartSubsample:true}).toBuffer();kt+=b.length;res.push(t.getName()+' '+(b.length/1024|0)+' KB');t.setImage(new Uint8Array(b)).setMimeType('image/webp')}}
else{d.createExtension(KHRTextureBasisu).setRequired(true)}
if(!webp)for(const t of d.getRoot().listTextures()){const b=readFileSync(`${tex}/${t.getName()}${movil}.ktx2`);kt+=b.length;res.push(t.getName()+' '+(b.length/1024|0)+' KB');t.setImage(new Uint8Array(b)).setMimeType('image/ktx2')}
await d.transform(meshopt({encoder:MeshoptEncoder,level:'high',quantizePosition:13,quantizeNormal:8,quantizeTexcoord:12,quantizeWeight:8}));await io.write(sal,d);
let c=0;for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())c+=p.getIndices().getCount()/3;const kb=statSync(sal).size/1024;console.log(sal.split('/').pop(),kb.toFixed(0)+' KB | caras',c,'| texturas',(kt/1024).toFixed(0)+' KB, malla y animación',(kb-kt/1024).toFixed(0)+' KB |',res.join(', '))
