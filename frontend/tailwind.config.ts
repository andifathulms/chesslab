import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        board: {
          cream: "#F0D9B5",
          dark: "#B58863",
        },
        surface: {
          DEFAULT: "#FEFCF8",
          muted: "#F5EFE0",
        },
        line: "#DDD0B8",
        win: { white: "#4A9E4A", draw: "#A89060", black: "#C0392B" },
        trend: { up: "#2196F3", down: "#FF5722", stable: "#9E9E9E" },
        text: {
          primary: "#1A1008",
          secondary: "#6B5B40",
          muted: "#9A8A70",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["DM Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
