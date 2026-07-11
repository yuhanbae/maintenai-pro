# User Manual

## Signing in

Go to your organization's MaintenAI Pro URL and sign in with your email/password, or with Google/Microsoft once your admin has enabled it. If you don't have an account yet and are setting up a new organization, use "Create an organization" on the login screen.

## Dashboard overview

- **Equipment overview** — every tracked asset in your org, with a colored status rail on the left of each row (green = operational, amber = degraded, red = down, cyan = in maintenance).
- **Active alarms** — current faults across all equipment. Click **Acknowledge** once you've seen and are addressing one; it moves out of the active list.
- **AI Copilot** — chat panel on the right. Ask it about a fault code, paste an alarm message, or describe symptoms, and it will suggest troubleshooting steps. It remembers the conversation as you go back and forth.
- **Maintenance calendar** — upcoming scheduled work.
- **Recent reports** — latest generated reports (full report generation lands in Phase 4).
- **System health** — status of MaintenAI Pro's own subsystems (not your plant equipment).

## Using the AI Copilot

Type a question or paste an alarm code/message into the chat box and press Enter or the send button. Good things to ask:

- "PMP-101 tripped on overcurrent, what should I check first?"
- "Explain what fault code F0071 typically means on a Danfoss VFD."
- "Write a preventive maintenance schedule for a 150hp rotary screw compressor."

### Grounding answers in your own manuals

Go to **Documents** in the sidebar and drop in a manual, PLC export, or schematic image (PDF, DOCX, XLSX, CSV, PNG/JPG, or TIA Portal/EcoStruxure/Kinco exports). It'll show as **Queued**, then **Indexing…**, then **Indexed** — usually well under a minute for a typical manual. Once indexed, just ask the AI Copilot your question normally; it automatically searches your uploaded documents and cites the source file when it uses them. No need to attach or reference the file manually.

### Analyzing ladder logic, schematics, and HMI screenshots

Use the three quick-action buttons above the chat input — **Ladder logic**, **Schematic**, **HMI screen** — then choose an image file. The Copilot switches into a specialized reading mode for whichever one you picked (e.g. walking rung-by-rung for ladder logic, or reading off displayed values and alarms for an HMI screen) instead of a generic image description. You can still follow up with plain questions afterward in the same conversation.

### Equipment health scores

Each asset's health score (0-100, shown as a percentage on its row in the Equipment overview) blends recent alarm history and any unusual sensor readings — it recomputes automatically every few hours, and always tracks exactly which factors moved the number, so it's something you can sanity-check rather than a black box. Treat the "remaining useful life" estimate as a prioritization signal (this needs attention sooner than that), not a maintenance-scheduling guarantee.

## Switching theme

Use the sun/moon icon in the top-right to toggle between dark and light mode. Your preference is remembered on this device.

## Reports

Go to **Reports** in the sidebar, pick a report type (daily/weekly/monthly summary, failure report, root cause analysis, inspection, or commissioning) and a format (PDF or Excel), then **Generate**. It'll show as **Queued**, then **Generating…**, then **Ready** — usually a few seconds to under a minute depending on how much data is in the period. Click **Download** once ready. Root cause analysis and failure reports include an AI-drafted narrative section alongside the data tables.

## Notification settings

Go to **Notification settings** in the sidebar to choose how you hear about alarms — email, WhatsApp, Telegram, and/or push (push isn't available yet) — and the minimum severity that should notify you (info/warning/critical/emergency). Only critical and emergency alarms trigger a notification by default; adjust this if you want earlier warning. For Telegram, message **@userinfobot** on Telegram to find your chat ID to enter here.

## Roles

| Role | Can do |
|---|---|
| Owner | Everything, including billing and org settings |
| Admin | Manage users, equipment, and settings |
| Engineer | Full operational access — add/edit equipment, run diagnostics |
| Technician | Execute work orders, log readings, acknowledge alarms |
| Viewer | Read-only access to dashboards and reports |

If an action is greyed out or rejected, you likely need a higher role — ask your organization's Owner or Admin.
