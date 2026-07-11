"use client";

import { Bell, Search } from "lucide-react";
import { ThemeToggle } from "@/components/theme-toggle";

export function TopBar({ userName, orgName }: { userName: string; orgName: string }) {
  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-white px-5 dark:bg-void dark:border-border">
      <div className="flex items-center gap-2 text-sm text-ink-muted">
        <Search size={15} />
        <span className="font-mono text-xs">Search equipment, tags, alarms…</span>
      </div>

      <div className="flex items-center gap-3">
        <button
          aria-label="Notifications"
          className="relative flex h-8 w-8 items-center justify-center rounded border border-border text-ink-muted hover:text-ink-light dark:hover:text-ink hover:border-signal-cyan/50 transition-colors"
        >
          <Bell size={15} />
          <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-signal-red" />
        </button>
        <ThemeToggle />
        <div className="flex items-center gap-2 border-l border-border pl-3">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-signal-cyan/15 text-xs font-medium text-signal-cyan">
            {userName.slice(0, 1).toUpperCase()}
          </div>
          <div className="leading-tight">
            <div className="text-xs font-medium text-ink-light dark:text-ink">{userName}</div>
            <div className="text-[11px] text-ink-muted">{orgName}</div>
          </div>
        </div>
      </div>
    </header>
  );
}
