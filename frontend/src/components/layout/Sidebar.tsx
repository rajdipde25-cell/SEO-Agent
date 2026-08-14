import { NavLink, useNavigate } from "react-router-dom";
import {
  Bell,
  Bot,
  ChevronDown,
  ChevronsLeft,
  ChevronsRight,
  FileText,
  Key,
  LayoutDashboard,
  LogOut,
  Network,
  Settings,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  TriangleAlert,
  Users,
  X
} from "lucide-react";
import { clearSession } from "../../api/client";
import { useMe } from "../../api/queries";
import { cn } from "../ui/cn";

const sections = [
  {
    label: "WORKSPACE",
    items: [
      { label: "Dashboard", path: "/", icon: LayoutDashboard },
      { label: "Audits", path: "/audits", icon: ShieldCheck },
      { label: "Issues", path: "/issues", icon: TriangleAlert },
      { label: "Reports", path: "/reports", icon: FileText },
      { label: "Link Graph", path: "/link-graph", icon: Network }
    ]
  },
  {
    label: "INTELLIGENCE",
    items: [
      { label: "Analytics", path: "/analytics", icon: TrendingUp },
      { label: "Competitors", path: "/competitors", icon: Users },
      { label: "AI Studio", path: "/ai-studio", icon: Bot },
      { label: "Keyword Explorer", path: "/ai-studio", icon: Key },
      { label: "Notifications", path: "/notifications", icon: Bell, badge: "3" }
    ]
  },
  {
    label: "SYSTEM",
    items: [
      { label: "POEM", path: "/poem", icon: Sparkles },
      { label: "Settings", path: "/settings", icon: Settings }
    ]
  }
] as const;

function initialsOf(name?: string | null, email?: string | null) {
  const source = (name || email || "User").trim();
  const parts = source.split(/[\s@._-]+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return source.slice(0, 2).toUpperCase();
}

interface SidebarProps {
  onClose?: () => void;
  collapsed?: boolean;
  onToggleCollapsed?: () => void;
}

export function Sidebar({ onClose, collapsed = false, onToggleCollapsed }: SidebarProps) {
  const navigate = useNavigate();
  const me = useMe();
  const displayName = me.data?.full_name?.trim() || me.data?.email?.split("@")[0] || "User";
  const email = me.data?.email || "";

  const logout = () => {
    clearSession();
    navigate("/login", { replace: true });
  };

  return (
    <aside
      className={cn(
        "flex h-full flex-col border-r border-white/60 bg-[var(--sidebar-glass)] backdrop-blur-3xl transition-[width] duration-200",
        collapsed ? "w-[72px]" : "w-[260px]"
      )}
    >
      {/* Brand */}
      <div className={cn("flex items-center gap-3 px-5 py-6", collapsed ? "justify-center px-2" : "justify-between")}>
        <NavLink to="/" onClick={onClose} className="focus-ring flex min-w-0 items-center gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 via-blue-600 to-purple-600 text-sm font-black tracking-wider text-white shadow-lg shadow-blue-500/25">
            WIP
          </div>
          {collapsed ? null : (
            <div className="min-w-0">
              <p className="truncate text-[15px] font-extrabold text-obsidian-900 dark:text-white">Website Intelligence</p>
              <p className="truncate text-xs font-medium text-obsidian-400">Production console</p>
            </div>
          )}
        </NavLink>
        <button aria-label="Close navigation" className="focus-ring rounded-lg p-2 text-obsidian-500 lg:hidden" onClick={onClose}>
          <X aria-hidden className="h-5 w-5" />
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 space-y-6 overflow-y-auto px-4 py-2" aria-label="Primary navigation">
        {sections.map((section) => (
          <div key={section.label}>
            {collapsed ? (
              <div className="mx-2 mb-2 h-px bg-obsidian-200/50" />
            ) : (
              <p className="mb-2.5 px-3 text-[11px] font-bold uppercase tracking-[0.18em] text-obsidian-400/90">{section.label}</p>
            )}
            <div className="space-y-1.5">
              {section.items.map((item) => {
                const Icon = item.icon;
                const badge = "badge" in item ? item.badge : undefined;
                return (
                  <NavLink
                    key={item.label}
                    to={item.path}
                    end={item.path === "/"}
                    onClick={onClose}
                    title={collapsed ? item.label : undefined}
                    className={({ isActive }) =>
                      cn(
                        "focus-ring group relative flex items-center justify-between rounded-2xl px-3.5 py-3 text-[13.5px] font-semibold transition-all duration-150",
                        collapsed ? "justify-center px-0" : "",
                        isActive
                          ? "bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-500/25"
                          : "text-obsidian-600 hover:bg-white/80 hover:text-obsidian-900 dark:text-obsidian-300 dark:hover:bg-white/10 dark:hover:text-white"
                      )
                    }
                  >
                    <div className="flex items-center gap-3.5 min-w-0">
                      <Icon aria-hidden className="h-[19px] w-[19px] shrink-0" />
                      {collapsed ? null : <span className="truncate">{item.label}</span>}
                    </div>
                    {!collapsed && badge ? (
                      <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-blue-600 px-1.5 text-[11px] font-bold text-white shadow-sm">
                        {badge}
                      </span>
                    ) : null}
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Profile + controls */}
      <div className="p-4">
        <div className={cn("glass-panel relative flex items-center gap-3 p-3 transition-all", collapsed ? "justify-center p-2" : "")}>
          <div className="relative flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-slate-900 text-xs font-bold text-white shadow-md">
            <span className="text-sm font-black">{initialsOf(displayName, email)}</span>
          </div>
          {collapsed ? null : (
            <div className="min-w-0 flex-1">
              <p className="truncate text-[13px] font-bold text-obsidian-900 dark:text-white">{displayName}</p>
              <p className="truncate text-[11px] text-obsidian-400">{email}</p>
            </div>
          )}
          {collapsed ? null : (
            <button
              className="focus-ring rounded-lg p-1 text-obsidian-400 hover:bg-obsidian-100 hover:text-obsidian-700 dark:hover:bg-white/10"
              onClick={logout}
              title="Sign out"
              aria-label="Sign out"
            >
              <ChevronDown aria-hidden className="h-4 w-4" />
            </button>
          )}
        </div>
        <button
          className={cn(
            "focus-ring mt-2 hidden w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-obsidian-400 hover:bg-white/80 hover:text-obsidian-700 dark:hover:bg-white/10 lg:flex",
            collapsed ? "justify-center px-0" : ""
          )}
          onClick={onToggleCollapsed}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronsRight aria-hidden className="h-4 w-4" /> : <ChevronsLeft aria-hidden className="h-4 w-4" />}
          {collapsed ? null : "Collapse"}
        </button>
      </div>
    </aside>
  );
}
