import { Sidebar } from "@/components/sidebar";
import { TopBar } from "@/components/top-bar";
import { ReportsManager } from "@/components/reports-manager";

export default function ReportsPage() {
  return (
    <div className="flex h-screen bg-white dark:bg-void">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar userName="Demo Admin" orgName="Demo Operations Co." />
        <main className="flex-1 overflow-y-auto p-5">
          <div className="mx-auto max-w-3xl">
            <h1 className="mb-1 text-lg font-semibold text-ink-light dark:text-ink">Reports</h1>
            <p className="mb-5 text-sm text-ink-muted">
              Generate operations summaries, failure reports, root cause analyses, and inspection/commissioning
              reports as PDF or Excel.
            </p>
            <ReportsManager />
          </div>
        </main>
      </div>
    </div>
  );
}
