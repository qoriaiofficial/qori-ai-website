# three.js dentro del repo

Genera los archivos de `assets/js/vendor/`: `three-qori` (compartido por el mapa y QoriBot), `gltf-qori` (lee el modelo) y `ktx2-qori` (lee sus texturas, solo escritorio).

```bash
npm i three@0.188.0 esbuild
```

```bash
node construir.mjs ../../assets/js/vendor
```

`basis/basis_transcoder.wasm.bin` es el `basis_transcoder.wasm` de three.js comprimido con gzip (245 KB en vez de 527); se abre en el navegador.
