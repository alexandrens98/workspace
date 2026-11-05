/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#07080c",
          900: "#0c0e14",
          800: "#141824",
          700: "#1c2233",
          600: "#2a3348",
        },
        flame: {
          400: "#ff8a4c",
          500: "#ff5a1f",
          600: "#e03d08",
        },
        mint: {
          400: "#3ee0c0",
          500: "#14c9a8",
        },
      },
      fontFamily: {
        display: ['"Barlow Condensed"', "Impact", "sans-serif"],
        sans: ['"DM Sans"', "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 40px rgba(255, 90, 31, 0.25)",
      },
    },
  },
  plugins: [],
};
