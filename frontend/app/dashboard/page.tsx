import { Sidebar } from "@/components/sidebar";
import { TopBar } from "@/components/top-bar";
import { EquipmentOverview } from "@/components/equipment-overview";
import { ActiveAlarms } from "@/components/active-alarms";
import { ChatPanel } from "@/components/chat-panel";
import { SystemHealth, MaintenanceCalendarWidget, RecentReports } from "@/components/dashboard-widgets";

export default function DashboardPage() {
  return (
    <div className="flex h-screen bg-white dark:bg-void">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar userName="Demo Admin" orgName="Demo Operations Co." />

        <main className="flex-1 overflow-y-auto p-5">
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
            <div className="space-y-4 xl:col-span-2">
              <EquipmentOverview />
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <MaintenanceCalendarWidget />
                <RecentReports />
              </div>
            </div>

            <div className="space-y-4">
              <div className="h-[420px]">
                <ChatPanel />
              </div>
              <ActiveAlarms />
              <SystemHealth />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
