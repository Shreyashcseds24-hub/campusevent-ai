/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cream: '#F2EBDD',
        bauRed: '#D7263D',
        bauYellow: '#F4B400',
        bauBlue: '#1E4CA1',
        bauBlack: '#111111',
      },
      fontFamily: {
        display: ['"Archivo Black"', 'sans-serif'],
        heading: ['"Josefin Sans"', 'sans-serif'],
        body: ['"DM Sans"', '"Futura PT"', 'Avenir', 'Montserrat', 'sans-serif'],
      },
      boxShadow: {
        hard: '6px 6px 0px #111111',
        hardSm: '4px 4px 0px #111111',
      }
    },
  },
  plugins: [],
}
