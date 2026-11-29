export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: { extend: { colors: { noite: '#12303a', latao: '#b8893b', marmore: '#f4f1ec', tinta: '#1d2a30' }, fontFamily: { sans: ['Manrope', 'system-ui', 'sans-serif'] },
    keyframes: { varrer: { '0%': { top: '4%' }, '100%': { top: '94%' } } },
    animation: { varrer: 'varrer 2.2s ease-in-out infinite alternate' } } },
};
