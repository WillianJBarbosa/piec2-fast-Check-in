/** @type {import('tailwindcss').Config} */
// Mesmas cores e fontes do site e do painel (azul e amarelo/dourado), para o hóspede ver uma marca só.
// Quer outro azul? Troque só o `azul` abaixo (DEFAULT é o azul principal; escuro e claro são as variações).
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        azul: { DEFAULT: '#3e4c62', escuro: '#222c3b', claro: '#566783' }, // o azul acinzentado do site
        ouro: { DEFAULT: '#e0a93a', claro: '#f6d98a', escuro: '#8a5f0e' }, // o amarelo/dourado; escuro: texto sobre fundo claro
        creme: '#fbf1d6',  // texto sobre o azul
        papel: '#eff1f4',  // fundo das telas
        tinta: '#1f2733',  // texto principal
      },
      fontFamily: {
        sans: ['Roboto', 'system-ui', 'Arial', 'sans-serif'],
        titulo: ['Archivo', 'Arial', 'Helvetica', 'sans-serif'],
        logo: ['Syne', 'Archivo', 'Arial', 'sans-serif'],
      },
      boxShadow: {
        cartao: '0 1px 2px rgba(16, 24, 40, 0.06), 0 8px 24px rgba(16, 24, 40, 0.08)',
      },
    },
  },
  plugins: [],
};
