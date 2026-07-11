/**
 * Thin typed client over the MaintenAI Pro backend. Reads the JWT from
 * localStorage (set at login) and attaches it as a bearer token.
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("maintenai-access-token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${res.status}`);
  }
  return res.json();
}

export interface Equipment {
  id: string;
  name: string;
  tag: string;
  category: string;
  status: "operational" | "degraded" | "down" | "maintenance" | "decommissioned";
  health_score: number | null;
  manufacturer: string | null;
  model_number: string | null;
}

export interface Alarm {
  id: string;
  equipment_id: string;
  code: string | null;
  message: string;
  severity: "info" | "warning" | "critical" | "emergency";
  status: "active" | "acknowledged" | "resolved";
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  doc_type: string;
  equipment_id: string | null;
  size_bytes: number;
  index_status: "pending" | "processing" | "indexed" | "failed";
  chunk_count: number;
  created_at: string;
}

export interface HealthScore {
  equipment_id: string;
  health_score: number;
  remaining_useful_life_days: number | null;
  status_recommendation: string;
  factors: Record<string, number>;
  computed_at: string;
}

export interface ReportItem {
  id: string;
  title: string;
  report_type: string;
  report_format: "pdf" | "xlsx";
  status: "pending" | "generating" | "ready" | "failed";
  equipment_id: string | null;
  error_message: string | null;
  created_at: string;
}

export interface NotificationPreferences {
  email_enabled: boolean;
  whatsapp_enabled: boolean;
  whatsapp_number: string | null;
  telegram_enabled: boolean;
  telegram_chat_id: string | null;
  push_enabled: boolean;
  push_device_token: string | null;
  min_severity: string;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; refresh_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  register: (org_name: string, full_name: string, email: string, password: string) =>
    request<{ access_token: string; refresh_token: string }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ org_name, full_name, email, password }),
    }),

  me: () => request<{ id: string; email: string; full_name: string; role: string }>("/api/v1/auth/me"),

  listEquipment: () => request<Equipment[]>("/api/v1/equipment"),

  listAlarms: (activeOnly = true) => request<Alarm[]>(`/api/v1/alarms?active_only=${activeOnly}`),

  acknowledgeAlarm: (id: string) => request(`/api/v1/alarms/${id}/acknowledge`, { method: "POST" }),

  sendChatMessage: (
    message: string,
    conversationId?: string,
    equipmentId?: string,
    image?: { base64: string; mediaType: string },
    analysisType?: string,
  ) =>
    request<{ conversation_id: string; message: ChatMessage }>("/api/v1/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId ?? null,
        equipment_id: equipmentId ?? null,
        image_base64: image?.base64 ?? null,
        image_media_type: image?.mediaType ?? null,
        analysis_type: analysisType ?? null,
      }),
    }),

  getHealthScore: (equipmentId: string) => request<HealthScore>(`/api/v1/equipment/${equipmentId}/health`),

  listDocuments: () => request<DocumentItem[]>("/api/v1/documents"),

  uploadDocument: async (file: File, equipmentId?: string): Promise<DocumentItem> => {
    const token = getToken();
    const form = new FormData();
    form.append("file", file);
    const query = equipmentId ? `?equipment_id=${equipmentId}` : "";
    const res = await fetch(`${API_URL}/api/v1/documents${query}`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
      body: form,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail ?? `Upload failed: ${res.status}`);
    }
    return res.json();
  },

  deleteDocument: (id: string) => request(`/api/v1/documents/${id}`, { method: "DELETE" }),

  listReports: () => request<ReportItem[]>("/api/v1/reports"),

  createReport: (report_type: string, report_format: "pdf" | "xlsx" = "pdf", equipment_id?: string) =>
    request<ReportItem>("/api/v1/reports", {
      method: "POST",
      body: JSON.stringify({ report_type, report_format, equipment_id: equipment_id ?? null }),
    }),

  downloadReport: async (id: string): Promise<void> => {
    const token = getToken();
    const res = await fetch(`${API_URL}/api/v1/reports/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail ?? `Download failed: ${res.status}`);
    }
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") ?? "";
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match?.[1] ?? "report";

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  getNotificationPreferences: () => request<NotificationPreferences>("/api/v1/notifications/preferences"),

  updateNotificationPreferences: (prefs: NotificationPreferences) =>
    request<NotificationPreferences>("/api/v1/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify(prefs),
    }),
};
