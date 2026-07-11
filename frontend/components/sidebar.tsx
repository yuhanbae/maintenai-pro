"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  Calendar,
  ClipboardList,
  FileStack,
  Gauge,
  LayoutDashboard,
  Settings,
} from "lucide-react";

const NAV_ITEMS = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "Equipment", href: "/dashboard#equipment", icon: Gauge },
  { label: "Alarms", href: "/dashboard#alarms", icon: AlertTriangle },
  { label: "Documents", href: "/documents", icon: FileStack },
  { label: "Maintenance", href: "/dashboard#maintenance", icon: Calendar },
  { label: "Reports", href: "/reports", icon: ClipboardList },
  { label: "System Health", href: "/dashboard#health", icon: Activity },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-56 shrink-0 flex-col border-r border-border bg-white dark:bg-panel dark:border-border md:flex">
      <div className="flex h-14 items-center gap-2 border-b border-border px-4">
        <div className="flex h-6 w-6 items-center justify-center rounded bg-signal-cyan/15 text-signal-cyan font-mono text-xs font-semibold">
          M
        </div>
        <span className="font-semibold tracking-tight text-ink-light dark:text-ink">MaintenAI Pro</span>
      </div>

      <nav className="flex-1 space-y-0.5 p-2">
        {NAV_ITEMS.map(({ label, href, icon: Icon }) => {
          const active = href.split("#")[0] === pathname;
          return (
            <Link
              key={label}
              href={href}
              className={`flex w-full items-center gap-2.5 rounded px-2.5 py-2 text-sm transition-colors ${
                active
                  ? "bg-signal-cyan/10 text-signal-cyan"
                  : "text-ink-muted hover:bg-black/[.03] dark:hover:bg-white/[.04] hover:text-ink-light dark:hover:text-ink"
              }`}
            >
              <Icon size={16} strokeWidth={2} />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border p-2">
        <Link
          href="/settings/notifications"
          className={`flex w-full items-center gap-2.5 rounded px-2.5 py-2 text-sm transition-colors ${
            pathname === "/settings/notifications"
              ? "bg-signal-cyan/10 text-signal-cyan"
              : "text-ink-muted hover:bg-black/[.03] dark:hover:bg-white/[.04] hover:text-ink-light dark:hover:text-ink"
          }`}
        >
          <Settings size={16} strokeWidth={2} />
          Notification settings
        </Link>
      </div>

      <div className="border-t border-border p-3 text-[11px] text-ink-muted">
        <div className="font-mono">v0.4.0 · Phase 4</div>
      </div>
    </aside>
  );
}
