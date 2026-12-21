/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        soc: {
          bg: '#0b1220',
          panel: '#111a2c',
          border: '#1e2a44',
          accent: '#22d3ee',
        },
      },
    },
  },
  plugins: [],
}
