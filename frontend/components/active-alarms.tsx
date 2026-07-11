"use client";

import { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { api, type Alarm } from "@/lib/api";

const SEVERITY_COLOR: Record<Alarm["severity"], string> = {
  info: "text-signal-cyan",
  warning: "text-signal-amber",
  critical: "text-signal-red",
  emergency: "text-signal-red",
};

export function ActiveAlarms() {
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listAlarms(true).then(setAlarms).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const acknowledge = async (id: string) => {
    await api.acknowledgeAlarm(id).catch(() => {});
    setAlarms((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Active alarms</h2>
        <span className="font-mono text-[11px] text-ink-muted">{alarms.length} active</span>
      </div>

      <div className="divide-y divide-border">
        {loading && <div className="px-4 py-6 text-sm text-ink-muted">Loading alarms…</div>}
        {!loading && alarms.length === 0 && (
          <div className="px-4 py-6 text-sm text-ink-muted">No active alarms. Everything nominal.</div>
        )}
        {alarms.map((a) => (
          <div key={a.id} className="flex items-start justify-between gap-3 px-4 py-2.5">
            <div className="flex items-start gap-2.5">
              <AlertTriangle size={14} className={`mt-0.5 shrink-0 ${SEVERITY_COLOR[a.severity]}`} />
              <div>
                <div className="text-sm text-ink-light dark:text-ink">{a.message}</div>
                <div className="font-mono text-[11px] text-ink-muted">
                  {a.code ?? "—"} · {a.severity.toUpperCase()}
                </div>
              </div>
            </div>
            <button
              onClick={() => acknowledge(a.id)}
              className="shrink-0 rounded border border-border px-2 py-1 text-[11px] text-ink-muted hover:text-ink-light dark:hover:text-ink hover:border-signal-cyan/50"
            >
              Acknowledge
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
