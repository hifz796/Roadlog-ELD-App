/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        display: ["Geologica", "sans-serif"],
        body: ["Nunito", "sans-serif"],
      },
      colors: {
        navy: {
          DEFAULT: "#0B1F3A",
          light: "#132B52",
          dark: "#071527",
        },
        blue: {
          DEFAULT: "#1E4B8F",
          light: "#5AA9E6",
          pale: "#EAF3FC",
        },
        surface: {
          DEFAULT: "#F7FAFC",
          card: "#FFFFFF",
        },
        hc: {
          bg: "#000000",
          fg: "#FFFFFF",
          accent: "#FFD700",
        },
      },
      borderRadius: {
        pill: "999px",
      },
      boxShadow: {
        soft: "0 8px 24px -8px rgba(11,31,58,0.25)",
        glow: "0 0 0 4px rgba(90,169,230,0.35)",
      },
      keyframes: {
        "btn-pop": {
          "0%": { transform: "scale(1)" },
          "50%": { transform: "scale(0.92)" },
          "100%": { transform: "scale(1)" },
        },
      },
      animation: {
        "btn-pop": "btn-pop 220ms ease-out",
      },
    },
  },
  plugins: [],
};
