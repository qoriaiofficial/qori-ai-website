// node construir.mjs <carpeta vendor> : genera three-qori (compartido), gltf-qori y ktx2-qori
import {build} from 'esbuild';import {writeFileSync,readFileSync} from 'fs';import {gzipSync} from 'zlib';
const sal=process.argv[2],V='3',usados=new Set(('WebGLRenderer,Scene,PerspectiveCamera,Mesh,BufferGeometry,BufferAttribute,ShaderMaterial,Vector3,Color,Texture,LinearFilter,LinearMipmapLinearFilter,'+
 'AnimationMixer,Euler,Quaternion,DirectionalLight,MeshBasicMaterial,PlaneGeometry,SphereGeometry,CanvasTexture,PMREMGenerator,ACESFilmicToneMapping,PCFShadowMap,BackSide,DoubleSide,AdditiveBlending,LoadingManager,LinearSRGBColorSpace').split(','));
const fuera={name:'fuera',setup(b){b.onResolve({filter:/^three$/},()=>({path:`./three-qori.min.js?v=${V}`,external:true}))}};
// Las texturas van en ETC1S: no hace falta el descompresor zstd que trae KTX2Loader (solo sirve para UASTC).
const sinZstd={name:'sin-zstd',setup(b){b.onResolve({filter:/zstddec\.module\.js$/},()=>({path:'zstd',namespace:'vacio'}));b.onLoad({filter:/.*/,namespace:'vacio'},()=>({contents:'export class ZSTDDecoder{init(){return Promise.resolve()}decode(){throw new Error("zstd")}}'}))}};
const op={bundle:true,minify:true,format:'esm',target:'es2020',legalComments:'eof',plugins:[fuera,sinZstd]};
for(const n of ['gltf','ktx2']){await build({...op,entryPoints:[`${n}-entrada.js`],outfile:`${sal}/${n}-qori.min.js`});for(const m of readFileSync(`${sal}/${n}-qori.min.js`,'utf8').matchAll(/import\s*\{([^}]*)\}\s*from\s*"\.\/three-qori/g))m[1].split(',').forEach(x=>usados.add(x.trim().split(/\s+as\s+/)[0]))}
writeFileSync('three-entrada.js',`// Entrada de esbuild: solo lo que usan el mapa y QoriBot. Se genera con construir.mjs.\nexport {\n  ${[...usados].filter(Boolean).sort().join(', ')}\n} from 'three';\n`);
await build({bundle:true,minify:true,format:'esm',target:'es2020',legalComments:'eof',entryPoints:['three-entrada.js'],outfile:`${sal}/three-qori.min.js`});
for(const n of ['three','gltf','ktx2']){const b=readFileSync(`${sal}/${n}-qori.min.js`);console.log(n,(b.length/1024|0)+' KB, gzip',(gzipSync(b).length/1024|0)+' KB')}
