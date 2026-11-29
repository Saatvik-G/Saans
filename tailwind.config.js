/** @type {import('tailwindcss').Config} */
export default {
  content: ["./frontend/index.html", "./frontend/src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: "#F6F3EC",
          warm: "#EDE8DC",
          card: "#FAF8F3",
          border: "#D5CEC0",
        },
        ink: {
          DEFAULT: "#161816",
          muted: "#444945",
          subtle: "#5E645F",
        },
        night: {
          DEFAULT: "#111413",
          surface: "#1A1F1D",
          border: "#2F3835",
          text: "#ECE9E1",
          muted: "#B5B0A4",
        },
        verdigris: {
          DEFAULT: "#1B5E4B",
          dark: "#134637",
          light: "#E4EFEA",
        },
      },
      fontFamily: {
        serif: [
          "Georgia",
          "Cambria",
          "'Times New Roman'",
          "'Saans Almanac Serif'",
          "'Noto Serif Devanagari'",
          "serif",
        ],
        sans: [
          "'Segoe UI'",
          "Calibri",
          "'Trebuchet MS'",
          "'Saans Field Sans'",
          "'Noto Sans Devanagari'",
          "sans-serif",
        ],
        mono: [
          "Consolas",
          "'Courier New'",
          "'Saans Metric Mono'",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};
