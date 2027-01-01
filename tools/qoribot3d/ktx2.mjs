import {encodeToKTX2} from 'ktx2-encoder';import sharp from 'sharp';import fs from 'fs';
// node ktx2.mjs mapa.png lado opciones salida.ktx2
const [,,f,lado,...o]=process.argv;const dec=async b=>{const {data,info}=await sharp(b).ensureAlpha().raw().toBuffer({resolveWithObject:true});return{data:new Uint8Array(data),width:info.width,height:info.height}};
const b=await sharp(f).resize(+lado,+lado,{kernel:'lanczos3'}).png().toBuffer();const op=Object.assign({generateMipmap:true,imageDecoder:dec},JSON.parse(o[0]||'{}'));const t=Date.now();const k=await encodeToKTX2(new Uint8Array(b),op);console.log(f.split("/").pop(),lado,(k.length/1024|0)+" KB");fs.writeFileSync(o[1],k)
