import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#080B12",
        panel: "#101622",
        elevated: "#151E2D",
        line: "#222D3E",
        muted: "#8B98AB",
        brand: "#7C8CFF",
        mint: "#6EE7C1",
      },
      boxShadow: {
        glow: "0 0 60px rgba(124, 140, 255, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
