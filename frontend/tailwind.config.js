/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 900: "#0b0e14", 800: "#11151d", 700: "#1a1f2b", 600: "#252b3a" },
        accent: { 400: "#7c9cff", 500: "#5b7cfa", 600: "#4560d6" },
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};