# Tailwind compilado

El sitio ya no carga `cdn.tailwindcss.com` (hacía lento el sitio y dejaba un aviso en la consola).
Las noticias nuevas **no** necesitan nada: su texto no usa clases de Tailwind.

Solo si agregas clases de Tailwind nuevas en `index.html`, `_layouts`, `_includes`, `noticias/`, `newsletter/` o `aprende/`, vuelve a generar el archivo desde la raíz del repo:

```bash
echo '@tailwind base;@tailwind components;@tailwind utilities;' | npx tailwindcss@3.4.17 -c tools/tailwind/tailwind.config.js -i - -o assets/css/tailwind.css --minify
```
