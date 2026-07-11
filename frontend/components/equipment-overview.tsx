"use client";

import { useEffect, useState } from "react";
import { api, type Equipment } from "@/lib/api";

const STATUS_LABEL: Record<Equipment["status"], string> = {
  operational: "Operational",
  degraded: "Degraded",
  down: "Down",
  maintenance: "Maintenance",
  decommissioned: "Decommissioned",
};

export function EquipmentOverview() {
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listEquipment()
      .then(setEquipment)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Equipment overview</h2>
        <span className="font-mono text-[11px] text-ink-muted">{equipment.length} assets</span>
      </div>

      <div className="divide-y divide-border">
        {loading && <div className="px-4 py-6 text-sm text-ink-muted">Loading equipment…</div>}
        {error && (
          <div className="px-4 py-6 text-sm text-signal-amber">
            Couldn&apos;t load equipment ({error}). Is the backend running?
          </div>
        )}
        {!loading && !error && equipment.length === 0 && (
          <div className="px-4 py-6 text-sm text-ink-muted">
            No equipment yet. Add your first asset to start tracking health and alarms.
          </div>
        )}
        {equipment.map((eq) => (
          <div
            key={eq.id}
            data-status={eq.status}
            className="status-rail flex items-center justify-between py-2.5 pl-4 pr-4"
          >
            <div>
              <div className="text-sm text-ink-light dark:text-ink">{eq.name}</div>
              <div className="font-mono text-[11px] text-ink-muted">
                {eq.tag} · {eq.category.toUpperCase()}
                {eq.manufacturer ? ` · ${eq.manufacturer}` : ""}
              </div>
            </div>
            <div className="flex items-center gap-3">
              {eq.health_score !== null && (
                <span className="font-mono text-xs text-ink-muted">{eq.health_score.toFixed(0)}%</span>
              )}
              <span className="text-[11px] font-medium text-ink-muted">{STATUS_LABEL[eq.status]}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
