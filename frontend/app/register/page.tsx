"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [orgName, setOrgName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access_token, refresh_token } = await api.register(orgName, fullName, email, password);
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
        <h1 className="mb-1 text-lg font-semibold text-ink-light dark:text-ink">Create your organization</h1>
        <p className="mb-6 text-sm text-ink-muted">You&apos;ll be the owner of this workspace.</p>

        <form onSubmit={submit} className="space-y-3">
          {[
            { label: "Organization name", value: orgName, set: setOrgName, type: "text" },
            { label: "Your full name", value: fullName, set: setFullName, type: "text" },
            { label: "Email", value: email, set: setEmail, type: "email" },
            { label: "Password", value: password, set: setPassword, type: "password" },
          ].map((f) => (
            <div key={f.label}>
              <label className="mb-1 block text-xs text-ink-muted">{f.label}</label>
              <input
                type={f.type}
                required
                minLength={f.type === "password" ? 8 : undefined}
                value={f.value}
                onChange={(e) => f.set(e.target.value)}
                className="w-full rounded border border-border bg-transparent px-3 py-2 text-sm text-ink-light dark:text-ink focus:outline-none focus:border-signal-cyan"
              />
            </div>
          ))}

          {error && <p className="text-xs text-signal-red">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded bg-signal-cyan py-2 text-sm font-medium text-void disabled:opacity-50"
          >
            {loading ? "Creating…" : "Create organization"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-ink-muted">
          Already have an account?{" "}
          <Link href="/login" className="text-signal-cyan">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
