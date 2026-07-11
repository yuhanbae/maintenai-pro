import { Sidebar } from "@/components/sidebar";
import { TopBar } from "@/components/top-bar";
import { NotificationSettings } from "@/components/notification-settings";

export default function NotificationSettingsPage() {
  return (
    <div className="flex h-screen bg-white dark:bg-void">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar userName="Demo Admin" orgName="Demo Operations Co." />
        <main className="flex-1 overflow-y-auto p-5">
          <div className="mx-auto max-w-2xl">
            <h1 className="mb-1 text-lg font-semibold text-ink-light dark:text-ink">Notification settings</h1>
            <p className="mb-5 text-sm text-ink-muted">
              Choose how you want to hear about alarms, and at what severity.
            </p>
            <NotificationSettings />
          </div>
        </main>
      </div>
    </div>
  );
}
