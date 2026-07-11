"use client";

import { useRef, useState } from "react";
import { Cable, ImagePlus, MonitorSmartphone, Send, Sparkles, Waypoints, X } from "lucide-react";
import { api, type ChatMessage } from "@/lib/api";

type AnalysisType = "ladder_logic" | "schematic" | "hmi_screenshot";

const QUICK_ACTIONS: { type: AnalysisType; label: string; icon: typeof Cable; prompt: string }[] = [
  { type: "ladder_logic", label: "Ladder logic", icon: Waypoints, prompt: "Explain this ladder logic program." },
  { type: "schematic", label: "Schematic", icon: Cable, prompt: "Explain this electrical schematic." },
  { type: "hmi_screenshot", label: "HMI screen", icon: MonitorSmartphone, prompt: "Diagnose this HMI screenshot." },
];

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve((reader.result as string).split(",")[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

export function ChatPanel() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "I'm the MaintenAI Copilot. Describe a fault, paste an alarm code, or attach a ladder logic/schematic/HMI screenshot and I'll help you troubleshoot.",
      created_at: new Date().toISOString(),
    },
  ]);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [attachedImage, setAttachedImage] = useState<{ file: File; previewUrl: string } | null>(null);
  const [pendingAnalysisType, setPendingAnalysisType] = useState<AnalysisType | undefined>();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const attachImage = (file: File | undefined) => {
    if (!file) return;
    setAttachedImage({ file, previewUrl: URL.createObjectURL(file) });
  };

  const applyQuickAction = (action: (typeof QUICK_ACTIONS)[number]) => {
    setPendingAnalysisType(action.type);
    if (!input) setInput(action.prompt);
    fileInputRef.current?.click();
  };

  const send = async () => {
    if ((!input.trim() && !attachedImage) || sending) return;

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: input || "(image attached)",
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setSending(true);

    const imagePayload = attachedImage
      ? { base64: await fileToBase64(attachedImage.file), mediaType: attachedImage.file.type }
      : undefined;
    const analysisType = pendingAnalysisType;

    setInput("");
    setAttachedImage(null);
    setPendingAnalysisType(undefined);

    try {
      const res = await api.sendChatMessage(
        userMessage.content,
        conversationId,
        undefined,
        imagePayload,
        analysisType,
      );
      setConversationId(res.conversation_id);
      setMessages((prev) => [...prev, res.message]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `Couldn't reach the AI service (${(e as Error).message}). Check that ANTHROPIC_API_KEY is set on the backend.`,
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-full flex-col rounded-lg border border-border bg-white shadow-panel dark:bg-panel dark:border-border">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <Sparkles size={14} className="text-signal-cyan" />
        <h2 className="text-sm font-semibold text-ink-light dark:text-ink">AI Copilot</h2>
      </div>

      <div className="flex gap-1.5 border-b border-border px-3 py-2">
        {QUICK_ACTIONS.map((action) => (
          <button
            key={action.type}
            onClick={() => applyQuickAction(action)}
            className={`flex items-center gap-1 rounded border px-2 py-1 text-[11px] transition-colors ${
              pendingAnalysisType === action.type
                ? "border-signal-cyan text-signal-cyan"
                : "border-border text-ink-muted hover:border-signal-cyan/50 hover:text-ink-light dark:hover:text-ink"
            }`}
          >
            <action.icon size={12} />
            {action.label}
          </button>
        ))}
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-3">
        {messages.map((m) => (
          <div key={m.id} className={m.role === "user" ? "text-right" : "text-left"}>
            <div
              className={`inline-block max-w-[85%] whitespace-pre-wrap rounded-lg px-3 py-2 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-signal-cyan/15 text-ink-light dark:text-ink"
                  : "bg-black/[.03] dark:bg-white/[.05] text-ink-light dark:text-ink"
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}
        {sending && <div className="text-xs text-ink-muted">Thinking…</div>}
      </div>

      {attachedImage && (
        <div className="flex items-center gap-2 border-t border-border px-3 py-2">
          <img src={attachedImage.previewUrl} alt="Attached" className="h-10 w-10 rounded object-cover" />
          <span className="flex-1 truncate text-xs text-ink-muted">{attachedImage.file.name}</span>
          <button onClick={() => setAttachedImage(null)} aria-label="Remove attachment" className="text-ink-muted hover:text-signal-red">
            <X size={14} />
          </button>
        </div>
      )}

      <div className="flex items-center gap-2 border-t border-border p-3">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/png,image/jpeg"
          className="hidden"
          onChange={(e) => attachImage(e.target.files?.[0])}
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          aria-label="Attach image"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded border border-border text-ink-muted hover:text-signal-cyan hover:border-signal-cyan/50"
        >
          <ImagePlus size={15} />
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Ask about an alarm, fault code, or attach a screenshot…"
          className="flex-1 rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink placeholder:text-ink-muted focus:outline-none focus:border-signal-cyan"
        />
        <button
          onClick={send}
          disabled={sending}
          aria-label="Send message"
          className="flex h-9 w-9 items-center justify-center rounded bg-signal-cyan text-void disabled:opacity-50"
        >
          <Send size={15} />
        </button>
      </div>
    </div>
  );
}
