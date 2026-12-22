// Entrada de esbuild: solo lo que usa assets/js/mapa-3d.js.
//   npm i three@0.188.0 esbuild
//   npx esbuild three-entrada.js --bundle --minify --format=esm --target=es2020 --legal-comments=eof --outfile=assets/js/vendor/three-qori.min.js
export {
  WebGLRenderer, Scene, PerspectiveCamera, Mesh, BufferGeometry, BufferAttribute, ShaderMaterial, Vector3, Color,
  Texture, LinearFilter, LinearMipmapLinearFilter
} from 'three';
