/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        pg: {
          bg: "#0a0f1a",
          card: "#111827",
          border: "#1f2937",
          accent: "#06b6d4",
          warn: "#f59e0b",
          crit: "#ef4444",
          ok: "#10b981",
        },
      },
      fontFamily: {
        arabic: ["Segoe UI", "Tahoma", "Arial", "sans-serif"],
      },
    },
  },
  plugins: [],
};
