import { NavLink, Outlet } from "react-router-dom";
import clsx from "clsx";
import { LayoutDashboard, Upload, Activity, Sparkles, Database } from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/upload", label: "Upload", icon: Upload, end: false },
  { to: "/quality", label: "Quality", icon: Database, end: false },
  { to: "/monitoring", label: "Monitoring", icon: Activity, end: false },
  { to: "/insights", label: "AI Insights", icon: Sparkles, end: false },
];

export function AppShell() {
  return (
    <div className="flex h-screen bg-[var(--color-base)]">
      <aside className="w-60 flex-shrink-0 border-r border-[var(--color-border)] flex flex-col">
        <div className="px-5 py-6 border-b border-[var(--color-border)]">
          <div className="flex items-center gap-2">
            <div className="h-7 w-7 rounded-md bg-[var(--color-accent)] flex items-center justify-center">
              <span className="font-display font-bold text-sm text-[var(--color-base)]">P</span>
            </div>
            <span className="font-display font-semibold text-lg tracking-tight">PipelineIQ</span>
          </div>
          <p className="mt-1.5 text-[11px] text-[var(--color-text-muted)] font-mono">
            data quality monitor
          </p>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                clsx(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-[var(--color-accent-dim)] text-[var(--color-accent)]"
                    : "text-[var(--color-text-secondary)] hover:bg-[var(--color-surface)] hover:text-[var(--color-text-primary)]"
                )
              }
            >
              <Icon size={16} strokeWidth={2} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="px-5 py-4 border-t border-[var(--color-border)]">
          <p className="text-[11px] text-[var(--color-text-muted)] font-mono">
            built by Jhalak Yadav
          </p>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto scrollbar-thin">
        <Outlet />
      </main>
    </div>
  );
}
