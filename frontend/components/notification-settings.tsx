"use client";

import { useEffect, useState } from "react";
import { Bell, Save } from "lucide-react";
import { api, type NotificationPreferences } from "@/lib/api";

const DEFAULT_PREFS: NotificationPreferences = {
  email_enabled: true,
  whatsapp_enabled: false,
  whatsapp_number: "",
  telegram_enabled: false,
  telegram_chat_id: "",
  push_enabled: false,
  push_device_token: null,
  min_severity: "critical",
};

export function NotificationSettings() {
  const [prefs, setPrefs] = useState<NotificationPreferences>(DEFAULT_PREFS);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getNotificationPreferences()
      .then(setPrefs)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const save = async () => {
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      const updated = await api.updateNotificationPreferences(prefs);
      setPrefs(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="text-sm text-ink-muted">Loading preferences…</div>;
  }

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-white p-4 shadow-panel dark:bg-panel dark:border-border">
        <div className="mb-3 flex items-center gap-2">
          <Bell size={14} className="text-signal-cyan" />
          <h2 className="text-sm font-semibold text-ink-light dark:text-ink">Alarm notification channels</h2>
        </div>

        <div className="mb-4">
          <label className="mb-1 block text-xs text-ink-muted">Notify me for alarms at or above</label>
          <select
            value={prefs.min_severity}
            onChange={(e) => setPrefs({ ...prefs, min_severity: e.target.value })}
            className="rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink focus:outline-none focus:border-signal-cyan"
          >
            <option value="info" className="bg-white dark:bg-panel">Info</option>
            <option value="warning" className="bg-white dark:bg-panel">Warning</option>
            <option value="critical" className="bg-white dark:bg-panel">Critical</option>
            <option value="emergency" className="bg-white dark:bg-panel">Emergency</option>
          </select>
        </div>

        <div className="space-y-3">
          <ChannelRow
            label="Email"
            enabled={prefs.email_enabled}
            onToggle={(v) => setPrefs({ ...prefs, email_enabled: v })}
          >
            <p className="text-xs text-ink-muted">Sent to your account email.</p>
          </ChannelRow>

          <ChannelRow
            label="WhatsApp"
            enabled={prefs.whatsapp_enabled}
            onToggle={(v) => setPrefs({ ...prefs, whatsapp_enabled: v })}
          >
            <input
              placeholder="+62 812 3456 7890"
              value={prefs.whatsapp_number ?? ""}
              onChange={(e) => setPrefs({ ...prefs, whatsapp_number: e.target.value })}
              className="w-full rounded border border-border bg-transparent px-3 py-1.5 text-sm text-ink-light dark:text-ink placeholder:text-ink-muted focus:outline-none focus:border-signal-cyan"
            />
          </ChannelRow>

          <ChannelRow
            label="Telegram"
            enabled={prefs.telegram_enabled}
            onToggle={(v) => setPrefs({ ...prefs, telegram_enabled: v })}
          >
            <input
              placeholder="Telegram chat ID"
              value={prefs.telegram_chat_id ?? ""}
              onChange={(e) => setPrefs({ ...prefs, telegram_chat_id: e.target.value })}
              className="w-full rounded border border-border bg-transparent px-3 py-1.5 text-sm text-ink-light dark:text-ink placeholder:text-ink-muted focus:outline-none focus:border-signal-cyan"
            />
            <p className="mt-1 text-[11px] text-ink-muted">
              Message @userinfobot on Telegram to find your chat ID.
            </p>
          </ChannelRow>

          <ChannelRow label="Push" enabled={prefs.push_enabled} onToggle={(v) => setPrefs({ ...prefs, push_enabled: v })}>
            <p className="text-xs text-ink-muted">Mobile push notifications are not yet available.</p>
          </ChannelRow>
        </div>

        {error && <p className="mt-3 text-xs text-signal-red">{error}</p>}

        <button
          onClick={save}
          disabled={saving}
          className="mt-4 flex items-center gap-1.5 rounded bg-signal-cyan px-3 py-2 text-sm font-medium text-void disabled:opacity-50"
        >
          <Save size={14} />
          {saving ? "Saving…" : saved ? "Saved" : "Save preferences"}
        </button>
      </div>
    </div>
  );
}

function ChannelRow({
  label,
  enabled,
  onToggle,
  children,
}: {
  label: string;
  enabled: boolean;
  onToggle: (v: boolean) => void;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded border border-border p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm text-ink-light dark:text-ink">{label}</span>
        <button
          onClick={() => onToggle(!enabled)}
          role="switch"
          aria-checked={enabled}
          className={`h-5 w-9 rounded-full transition-colors ${enabled ? "bg-signal-cyan" : "bg-black/10 dark:bg-white/10"}`}
        >
          <span
            className={`block h-4 w-4 translate-y-0.5 rounded-full bg-white transition-transform ${
              enabled ? "translate-x-4" : "translate-x-0.5"
            }`}
          />
        </button>
      </div>
      {enabled && children}
    </div>
  );
}
