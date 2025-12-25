/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        magenta: {
          500: '#ff00ff',
          600: '#cc00cc',
        },
      },
    },
  },
  plugins: [],
};
