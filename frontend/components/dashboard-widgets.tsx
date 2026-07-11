"use client";

import { CalendarDays, FileText, ServerCog } from "lucide-react";

export function SystemHealth() {
  const rows = [
    { label: "API", value: "Operational", color: "text-signal-green" },
    { label: "AI Copilot (Claude)", value: "Operational", color: "text-signal-green" },
    { label: "Document indexing", value: "Phase 2", color: "text-ink-muted" },
    { label: "Protocol adapters", value: "Phase 3", color: "text-ink-muted" },
  ];
  return (
    <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <ServerCog size={14} className="text-signal-cyan" />
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">System health</h2>
      </div>
      <div className="divide-y divide-border">
        {rows.map((r) => (
          <div key={r.label} className="flex items-center justify-between px-4 py-2.5 text-sm">
            <span className="text-ink-light dark:text-ink">{r.label}</span>
            <span className={`font-mono text-[11px] ${r.color}`}>{r.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function MaintenanceCalendarWidget() {
  const upcoming = [
    { date: "Jul 11", title: "Booster Compressor — quarterly inspection" },
    { date: "Jul 14", title: "Feed Water VFD — firmware check" },
    { date: "Jul 18", title: "MCC Panel A — thermal scan" },
  ];
  return (
    <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <CalendarDays size={14} className="text-signal-cyan" />
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Maintenance calendar</h2>
      </div>
      <div className="divide-y divide-border">
        {upcoming.map((u) => (
          <div key={u.title} className="flex items-center gap-3 px-4 py-2.5 text-sm">
            <span className="font-mono text-[11px] text-signal-cyan w-12 shrink-0">{u.date}</span>
            <span className="text-ink-light dark:text-ink">{u.title}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function RecentReports() {
  const reports = [
    { title: "Weekly ops summary — Jul 1–7", kind: "Weekly" },
    { title: "RCA — Feed Water VFD overcurrent", kind: "Root cause" },
    { title: "Inspection — Jack Pump 12", kind: "Inspection" },
  ];
  return (
    <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <FileText size={14} className="text-signal-cyan" />
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Recent reports</h2>
      </div>
      <div className="divide-y divide-border">
        {reports.map((r) => (
          <div key={r.title} className="flex items-center justify-between px-4 py-2.5 text-sm">
            <span className="text-ink-light dark:text-ink">{r.title}</span>
            <span className="font-mono text-[11px] text-ink-muted">{r.kind}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
