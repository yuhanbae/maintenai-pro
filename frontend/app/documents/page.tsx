import { Sidebar } from "@/components/sidebar";
import { TopBar } from "@/components/top-bar";
import { DocumentManager } from "@/components/document-manager";

export default function DocumentsPage() {
  return (
    <div className="flex h-screen bg-white dark:bg-void">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar userName="Demo Admin" orgName="Demo Operations Co." />
        <main className="flex-1 overflow-y-auto p-5">
          <div className="mx-auto max-w-3xl">
            <h1 className="mb-1 text-lg font-semibold text-ink-light dark:text-ink">Documents</h1>
            <p className="mb-5 text-sm text-ink-muted">
              Manuals, PLC exports, and schematics you upload here are indexed for the AI Copilot to search and cite
              during chat.
            </p>
            <DocumentManager />
          </div>
        </main>
      </div>
    </div>
  );
}
