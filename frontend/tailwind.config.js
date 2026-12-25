/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans:  ['Inter', 'sans-serif'],
        mono:  ['JetBrains Mono', 'monospace'],
      },
      colors: {
        primary: {
          50: "#f5f3ff",
          100: "#ede9fe",
          200: "#ddd6fe",
          300: "#c4b5fd",
          400: "#a78bfa",
          500: "#7C3AED",
          600: "#6d28d9",
          700: "#5b21b6",
          800: "#4c1d95",
          900: "#2e1065",
        },
        accent: {
          violet: "#7C3AED",
          indigo: "#6366F1",
          cyan:   "#06B6D4",
          emerald:"#10B981",
          amber:  "#F59E0B",
          rose:   "#F43F5E",
        },
        swarm: {
          analyst:    "#3B82F6",
          critic:     "#EF4444",
          creative:   "#A855F7",
          expert:     "#F59E0B",
          moderator:  "#10B981",
          contrarian: "#F97316",
        },
      },
      animation: {
        "pulse-slow":   "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-in":      "aura-fade-in 0.4s ease both",
        "slide-up":     "aura-slide-up 0.7s ease both",
        "live-pulse":   "live-pulse 1.4s ease-in-out infinite",
        "spin-slow":    "spin 8s linear infinite",
        "shimmer":      "shimmer 1.6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
