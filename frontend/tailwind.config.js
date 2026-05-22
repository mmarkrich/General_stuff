/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        heco: {
          blue: "#003DA5",
          bluedark: "#002F7F",
          orange: "#F7941D",
          green: "#6CBE45",
        },
      },
      fontFamily: {
        sans: ['"Open Sans"', '"Segoe UI"', "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
