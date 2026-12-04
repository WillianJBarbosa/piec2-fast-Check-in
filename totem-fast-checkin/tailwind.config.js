/** @type {import('tailwindcss').Config} */
// Mesmas cores e fontes do site de apresentação (vinho, ouro e creme), para o hóspede ver uma marca só.
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        vinho: { DEFAULT: '#7a0c22', escuro: '#580818', claro: '#9a1d37' },
        ouro: { DEFAULT: '#e0a93a', claro: '#f6d98a', escuro: '#8a5f0e' }, // escuro: texto dourado sobre fundo claro
        creme: '#fbf1d6',  // texto sobre o vinho
        papel: '#f7f3ed',  // fundo das telas
        tinta: '#2a1c20',  // texto principal
      },
      fontFamily: {
        sans: ['Roboto', 'system-ui', 'Arial', 'sans-serif'],
        titulo: ['Archivo', 'Arial', 'Helvetica', 'sans-serif'],
        logo: ['Syne', 'Archivo', 'Arial', 'sans-serif'],
      },
      boxShadow: {
        cartao: '0 1px 2px rgba(42, 28, 32, 0.06), 0 8px 24px rgba(42, 28, 32, 0.08)',
      },
    },
  },
  plugins: [],
};
