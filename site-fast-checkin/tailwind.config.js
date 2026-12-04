/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        fundo: '#e0e0e0',      // cinza claro das seções
        barra: '#e6e6e6',      // barra do topo
        ardosia: '#3e4c62',    // azul acinzentado das seções escuras
        tinta: '#222222',      // texto principal
        vinho: { DEFAULT: '#7a0c22', escuro: '#580818' }, // cabeçalho da página de planos (tapete da foto)
        ouro: { DEFAULT: '#e0a93a', claro: '#f6d98a' },   // detalhes dourados da foto
        creme: '#fbf1d6',      // texto sobre o vinho
      },
      fontFamily: {
        sans: ['Roboto', 'system-ui', 'Arial', 'sans-serif'],
        titulo: ['Archivo', 'Arial', 'Helvetica', 'sans-serif'],
        logo: ['Syne', 'Archivo', 'Arial', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
