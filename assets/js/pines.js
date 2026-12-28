---
layout: null
---
/* QORI AI: datos de los pines del mapa. No se edita: sale de _data/pines.yml al armar el sitio. */
export const WHATSAPP = {{ site.whatsapp | split: "?" | first | jsonify }}, VIDEO = 'https://www.tiktok.com/@universo_qori_ia/video/';
export const PINES = [{% for p in site.data.pines %}
{lugar:{{ p.lugar | jsonify }},region:{{ p.region | jsonify }},mapa:{{ p.mapa | jsonify }},pieza:{{ p.pieza | jsonify }},fecha:{{ p.fecha | jsonify }},idea:{{ p.idea | jsonify }},servicio:{{ p.servicio | jsonify }},video:{{ p.video | append: "" | jsonify }}}{% unless forloop.last %},{% endunless %}{% endfor %}
];
