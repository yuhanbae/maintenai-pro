"use client";

import { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, Loader2, Plus, XCircle } from "lucide-react";
import { api, type ReportItem } from "@/lib/api";

const REPORT_TYPES: { value: string; label: string }[] = [
  { value: "daily", label: "Daily operations summary" },
  { value: "weekly", label: "Weekly operations summary" },
  { value: "monthly", label: "Monthly operations summary" },
  { value: "failure", label: "Failure report" },
  { value: "root_cause_analysis", label: "Root cause analysis" },
  { value: "inspection", label: "Inspection report" },
  { value: "commissioning", label: "Commissioning report" },
];

const STATUS_CONFIG: Record<ReportItem["status"], { label: string; className: string }> = {
  pending: { label: "Queued", className: "text-ink-muted" },
  generating: { label: "Generating…", className: "text-signal-amber" },
  ready: { label: "Ready", className: "text-signal-green" },
  failed: { label: "Failed", className: "text-signal-red" },
};

export function ReportsManager() {
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [reportType, setReportType] = useState(REPORT_TYPES[1].value);
  const [format, setFormat] = useState<"pdf" | "xlsx">("pdf");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(() => {
    api.listReports().then(setReports).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(() => {
      setReports((prev) => {
        if (prev.some((r) => r.status === "pending" || r.status === "generating")) refresh();
        return prev;
      });
    }, 4000);
    return () => clearInterval(interval);
  }, [refresh]);

  const generate = async () => {
    setError(null);
    setCreating(true);
    try {
      const report = await api.createReport(reportType, format);
      setReports((prev) => [report, ...prev]);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setCreating(false);
    }
  };

  const download = async (id: string) => {
    try {
      await api.downloadReport(id);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-white p-4 shadow-panel dark:bg-panel dark:border-border">
        <h2 className="mb-3 text-sm font-semibold text-ink-light dark:text-ink">Generate a new report</h2>
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[220px]">
            <label className="mb-1 block text-xs text-ink-muted">Report type</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="w-full rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink focus:outline-none focus:border-signal-cyan"
            >
              {REPORT_TYPES.map((t) => (
                <option key={t.value} value={t.value} className="bg-white dark:bg-panel">
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-ink-muted">Format</label>
            <div className="flex gap-1 rounded border border-border p-1">
              {(["pdf", "xlsx"] as const).map((f) => (
                <button
                  key={f}
                  onClick={() => setFormat(f)}
                  className={`rounded px-2.5 py-1 text-xs ${
                    format === f ? "bg-signal-cyan/15 text-signal-cyan" : "text-ink-muted"
                  }`}
                >
                  {f.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          <button
            onClick={generate}
            disabled={creating}
            className="flex items-center gap-1.5 rounded bg-signal-cyan px-3 py-2 text-sm font-medium text-void disabled:opacity-50"
          >
            <Plus size={14} />
            {creating ? "Requesting…" : "Generate"}
          </button>
        </div>
        {error && <p className="mt-2 text-xs text-signal-red">{error}</p>}
      </div>

      <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Report history</h2>
          <span className="font-mono text-[11px] text-ink-muted">{reports.length} reports</span>
        </div>
        <div className="divide-y divide-border">
          {reports.length === 0 && (
            <div className="px-4 py-6 text-sm text-ink-muted">
              No reports yet. Generate your first one above.
            </div>
          )}
          {reports.map((r) => {
            const status = STATUS_CONFIG[r.status];
            const FormatIcon = r.report_format === "pdf" ? FileText : FileSpreadsheet;
            return (
              <div key={r.id} className="flex items-center justify-between px-4 py-2.5">
                <div className="flex items-center gap-2.5">
                  <FormatIcon size={15} className="text-signal-cyan" />
                  <div>
                    <div className="text-sm text-ink-light dark:text-ink">{r.title}</div>
                    <div className="font-mono text-[11px] text-ink-muted">
                      {new Date(r.created_at).toLocaleString()} · {r.report_format.toUpperCase()}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {r.status === "failed" && r.error_message && (
                    <span className="flex items-center gap-1 text-[11px] text-signal-red" title={r.error_message}>
                      <XCircle size={12} /> Failed
                    </span>
                  )}
                  {(r.status === "pending" || r.status === "generating") && (
                    <span className={`flex items-center gap-1 text-[11px] ${status.className}`}>
                      <Loader2 size={12} className="animate-spin" /> {status.label}
                    </span>
                  )}
                  {r.status === "ready" && (
                    <button
                      onClick={() => download(r.id)}
                      className="flex items-center gap-1 rounded border border-border px-2 py-1 text-[11px] text-ink-muted hover:text-signal-cyan hover:border-signal-cyan/50"
                    >
                      <Download size={12} /> Download
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
