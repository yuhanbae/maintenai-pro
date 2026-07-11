"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "@/components/theme-provider";

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  return (
    <button
      onClick={toggle}
      aria-label="Toggle theme"
      className="flex h-8 w-8 items-center justify-center rounded border border-border dark:border-border text-ink-muted hover:text-ink dark:hover:text-ink hover:border-signal-cyan/50 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-signal-cyan"
    >
      {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}
