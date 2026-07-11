"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, FileUp, Loader2, Trash2, XCircle } from "lucide-react";
import { api, type DocumentItem } from "@/lib/api";

const STATUS_CONFIG: Record<
  DocumentItem["index_status"],
  { label: string; icon: typeof CheckCircle2; className: string }
> = {
  pending: { label: "Queued", icon: Loader2, className: "text-ink-muted" },
  processing: { label: "Indexing…", icon: Loader2, className: "text-signal-amber" },
  indexed: { label: "Indexed", icon: CheckCircle2, className: "text-signal-green" },
  failed: { label: "Failed", icon: XCircle, className: "text-signal-red" },
};

const ACCEPTED_EXTENSIONS = ".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg,.ap16,.zap16,.xef,.kpj";

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentManager() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const refresh = useCallback(() => {
    api.listDocuments().then(setDocuments).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    refresh();
    // Poll while anything is pending/processing so status updates without a manual refresh.
    const interval = setInterval(() => {
      setDocuments((prev) => {
        const hasInFlight = prev.some((d) => d.index_status === "pending" || d.index_status === "processing");
        if (hasInFlight) refresh();
        return prev;
      });
    }, 4000);
    return () => clearInterval(interval);
  }, [refresh]);

  const uploadFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setError(null);
    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        const doc = await api.uploadDocument(file);
        setDocuments((prev) => [doc, ...prev]);
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setUploading(false);
    }
  };

  const remove = async (id: string) => {
    setDocuments((prev) => prev.filter((d) => d.id !== id));
    await api.deleteDocument(id).catch(() => refresh());
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          uploadFiles(e.dataTransfer.files);
        }}
        onClick={() => fileInputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors ${
          dragging ? "border-signal-cyan bg-signal-cyan/5" : "border-border hover:border-signal-cyan/50"
        }`}
      >
        <FileUp size={22} className="text-signal-cyan" />
        <div className="text-sm text-ink-light dark:text-ink">
          {uploading ? "Uploading…" : "Drop manuals or PLC exports here, or click to browse"}
        </div>
        <div className="font-mono text-[11px] text-ink-muted">
          PDF · DOCX · XLSX · CSV · PNG/JPG · TIA Portal · EcoStruxure · Kinco — up to 50MB
        </div>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ACCEPTED_EXTENSIONS}
          className="hidden"
          onChange={(e) => uploadFiles(e.target.files)}
        />
      </div>

      {error && <p className="text-xs text-signal-red">{error}</p>}

      <div className="rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Uploaded documents</h2>
          <span className="font-mono text-[11px] text-ink-muted">{documents.length} files</span>
        </div>
        <div className="divide-y divide-border">
          {documents.length === 0 && (
            <div className="px-4 py-6 text-sm text-ink-muted">
              No documents yet. Upload a manual and the AI Copilot will start citing it in answers once indexing
              finishes.
            </div>
          )}
          {documents.map((doc) => {
            const status = STATUS_CONFIG[doc.index_status];
            const StatusIcon = status.icon;
            return (
              <div key={doc.id} className="flex items-center justify-between px-4 py-2.5">
                <div className="min-w-0">
                  <div className="truncate text-sm text-ink-light dark:text-ink">{doc.filename}</div>
                  <div className="font-mono text-[11px] text-ink-muted">
                    {doc.doc_type.toUpperCase()} · {formatSize(doc.size_bytes)}
                    {doc.index_status === "indexed" ? ` · ${doc.chunk_count} chunks` : ""}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className={`flex items-center gap-1.5 text-[11px] font-medium ${status.className}`}>
                    <StatusIcon
                      size={13}
                      className={doc.index_status === "processing" || doc.index_status === "pending" ? "animate-spin" : ""}
                    />
                    {status.label}
                  </div>
                  <button
                    onClick={() => remove(doc.id)}
                    aria-label="Delete document"
                    className="text-ink-muted hover:text-signal-red"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
