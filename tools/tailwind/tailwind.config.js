// Misma configuración que antes iba en el <script> de cdn.tailwindcss.com.
module.exports = {
  content: ['index.html', '_layouts/*.html', '_includes/**/*.html', 'noticias/*.html', 'newsletter/*.html', 'aprende/*.html', 'assets/js/qori.js', 'assets/js/aprende.js'],
  theme: { extend: { colors: {
    'bg-primary': '#050505', 'bg-secondary': '#0D0D0D', 'gold-primary': '#D4AF37', 'gold-highlight': '#F4D35E',
    'text-primary': '#FFFFFF', 'text-secondary': '#B8B8B8', 'ai-blue': '#33CFFF', 'auto-green': '#3DDC84'
  } } }
};
