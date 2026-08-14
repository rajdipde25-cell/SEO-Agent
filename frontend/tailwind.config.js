/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "sans-serif"
        ]
      },
      colors: {
        brand: {
          50: "#eff6ff",
          100: "#dbeafe",
          200: "#bfdbfe",
          300: "#93c5fd",
          400: "#60a5fa",
          500: "#3b82f6",
          600: "#2563eb",
          700: "#1d4ed8",
          800: "#1e40af",
          900: "#1e3a8a"
        },
        frost: {
          50: "#fbfdff",
          100: "#f5faff",
          200: "#e8f3fb",
          300: "#d8e8f2",
          400: "#bdd1dd",
          500: "#8aa6b4",
          600: "#5f7b8a",
          700: "#3f5966",
          800: "#263b46",
          900: "#152731"
        },
        aqua: {
          300: "#9bdddf",
          400: "#69c8ce",
          500: "#3aaeba",
          600: "#2f95a0",
          700: "#26757e"
        },
        obsidian: {
          50: "#f8fafc",
          100: "#f1f5f9",
          200: "#e2e8f0",
          300: "#cbd5e1",
          400: "#94a3b8",
          500: "#64748b",
          600: "#475569",
          700: "#334155",
          800: "#1e293b",
          900: "#0f172a"
        }
      },
      boxShadow: {
        glass: "0 20px 50px -12px rgba(99, 102, 241, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.9)",
        panel: "0 10px 30px -10px rgba(0, 0, 0, 0.05), 0 4px 12px -2px rgba(0, 0, 0, 0.03)",
        card: "0 10px 30px -10px rgba(37, 99, 235, 0.06), 0 1px 3px rgba(0, 0, 0, 0.02)",
        float: "0 14px 34px -10px rgba(37, 99, 235, 0.4)",
        glow: "0 0 25px -5px rgba(59, 130, 246, 0.5)"
      },
      borderRadius: {
        glass: "24px",
        card: "20px",
        "3xl": "24px"
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(6px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" }
        }
      },
      animation: {
        "fade-up": "fade-up 260ms ease both",
        shimmer: "shimmer 2.2s linear infinite"
      }
    }
  },
  plugins: []
};
