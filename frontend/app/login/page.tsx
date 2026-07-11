"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("admin@demo.maintenai.pro");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access_token, refresh_token } = await api.login(email, password);
      window.localStorage.setItem("maintenai-access-token", access_token);
      window.localStorage.setItem("maintenai-refresh-token", refresh_token);
      router.push("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-white dark:bg-void px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded bg-signal-cyan/15 text-signal-cyan font-mono text-xs font-semibold">
            M
          </div>
          <span className="font-semibold tracking-tight text-ink-light dark:text-ink">MaintenAI Pro</span>
        </div>

        <h1 className="mb-1 text-lg font-semibold text-ink-light dark:text-ink">Sign in</h1>
        <p className="mb-6 text-sm text-ink-muted">Access your maintenance operations console.</p>

        <form onSubmit={submit} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs text-ink-muted">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink focus:outline-none focus:border-signal-cyan"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-ink-muted">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink focus:outline-none focus:border-signal-cyan"
            />
          </div>

          {error && <p className="text-xs text-signal-red">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded bg-signal-cyan py-2 text-sm font-medium text-void disabled:opacity-50"
          >
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <div className="my-4 flex items-center gap-2 text-[11px] text-ink-muted">
          <div className="h-px flex-1 bg-border" /> or <div className="h-px flex-1 bg-border" />
        </div>

        <div className="space-y-2">
          <button className="w-full rounded border border-border py-2 text-sm text-ink-light dark:text-ink hover:border-signal-cyan/50">
            Continue with Google
          </button>
          <button className="w-full rounded border border-border py-2 text-sm text-ink-light dark:text-ink hover:border-signal-cyan/50">
            Continue with Microsoft
          </button>
        </div>

        <p className="mt-6 text-center text-xs text-ink-muted">
          No account?{" "}
          <Link href="/register" className="text-signal-cyan">
            Create an organization
          </Link>
        </p>
      </div>
    </div>
  );
}
