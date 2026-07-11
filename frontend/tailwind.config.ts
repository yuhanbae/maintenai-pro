import type { Config } from "tailwindcss";

// Design tokens — "control room" direction: a data-dense instrumentation
// panel rather than a generic SaaS dashboard. Dark mode is primary (most
// engineers use this in a plant/control room); light mode is a genuine
// second pass, not an inverted afterthought.
const config: Config = {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        void: "#0B0E11",       // app background, dark mode — blue-black, not pure black
        panel: "#12161C",      // card/panel surface, dark mode
        "panel-raised": "#181D25",
        border: {
          DEFAULT: "#232933",
          light: "#E2E5EA",
        },
        ink: {
          DEFAULT: "#E6EDF3",  // primary text, dark
          muted: "#8B98A5",
          light: "#1A1F26",    // primary text, light mode
        },
        signal: {
          cyan: "#22D3EE",     // primary accent — data, links, active states
          amber: "#F5A623",    // warning / degraded — HMI annunciator amber
          red: "#EF4444",      // critical alarm
          green: "#3DDC84",    // healthy / operational
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        sm: "4px",
        DEFAULT: "6px",
        lg: "10px",
      },
      boxShadow: {
        panel: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.5)",
      },
    },
  },
  plugins: [],
};

export default config;
