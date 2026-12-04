/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ardosia: { DEFAULT: '#3e4c62', escuro: '#222c3b', claro: '#e9ecf1' }, // mesmo azul acinzentado do site
        ouro: { DEFAULT: '#e0a93a', claro: '#f6d98a', escuro: '#8a5f0e' },    // dourado dos detalhes do site
        papel: '#eff1f4',   // fundo das telas
        tinta: '#1f2733',   // texto principal
      },
      fontFamily: {
        sans: ['Roboto', 'system-ui', 'Arial', 'sans-serif'],
        titulo: ['Archivo', 'Arial', 'Helvetica', 'sans-serif'],
        logo: ['Syne', 'Archivo', 'Arial', 'sans-serif'],
      },
      boxShadow: {
        cartao: '0 1px 2px rgba(16, 24, 40, 0.06), 0 6px 20px rgba(16, 24, 40, 0.06)',
      },
    },
  },
  plugins: [],
};
