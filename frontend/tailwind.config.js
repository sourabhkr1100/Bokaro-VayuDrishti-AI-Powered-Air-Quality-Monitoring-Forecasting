/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        parchment: "#F7F5F0",
        sand: "#EFECE4",
        "sand-deep": "#E6E1D5",
        "sand-border": "#DCD6C8",
        forest: "#1E4D3B",
        "forest-hover": "#163B2D",
        terracotta: "#B85328",
        ochre: "#C48B28",
        ink: "#1C1F1D",
        "ink-muted": "#555B54",
        aqi: {
          good: "#2E7D32",
          satisfactory: "#689F38",
          moderate: "#D9A01C",
          poor: "#E66A1F",
          "very-poor": "#C62828",
          severe: "#7B1E26",
        },
      },
      fontFamily: {
        sans: [
          "Plus Jakarta Sans",
          "Noto Sans Devanagari",
          "Segoe UI",
          "system-ui",
          "sans-serif",
        ],
        mono: ["IBM Plex Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
