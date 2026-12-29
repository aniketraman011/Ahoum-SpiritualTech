/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,jsx,mdx}",
    "./src/components/**/*.{js,jsx,mdx}",
    "./src/app/**/*.{js,jsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ivory: "#FAF7F2",
        sand: "#E7E0D5",
        sage: {
          50: "#EEF3EF",
          100: "#DCE6DF",
          500: "#3B6B5C",
          700: "#1E3F35",
          800: "#163028",
          900: "#0F221C",
        },
        clay: {
          50: "#F8ECE5",
          100: "#EED6C8",
          500: "#B56542",
          600: "#9C5232",
        },
        ink: {
          DEFAULT: "#1D1C1A",
          muted: "#615B53",
          subtle: "#8B847A",
        },
      },
      fontFamily: {
        serif: ['"Cormorant Garamond"', "Georgia", "Cambria", "serif"],
        sans: ['"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
      },
      boxShadow: {
        soft: "0 12px 32px -12px rgba(30, 63, 53, 0.10)",
        card: "0 4px 20px -8px rgba(29, 28, 26, 0.08)",
      },
    },
  },
  plugins: [],
};
