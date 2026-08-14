import { useEffect, useMemo, useRef, useState } from "react";
import { Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Bell, Menu, Search } from "lucide-react";
import { Sidebar } from "./Sidebar";
import { useMe } from "../../api/queries";
import { cn } from "../ui/cn";

const TITLE_OVERRIDES: Record<string, string> = {
  "/": "Dashboard",
  "/ai-studio": "AI Studio",
  "/link-graph": "Link Graph",
  "/poem": "POEM",
  "/analytics": "Analytics"
};

function routeTitle(pathname: string) {
  if (TITLE_OVERRIDES[pathname]) return TITLE_OVERRIDES[pathname];
  return pathname
    .split("/")
    .filter(Boolean)
    .map((part) => part.replace(/-/g, " "))
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" / ");
}

function initialsOf(name?: string | null, email?: string | null) {
  const source = (name || email || "U").trim();
  const parts = source.split(/[\s@._-]+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return source.slice(0, 2).toUpperCase();
}

export function AppShell() {
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem("sidebar_collapsed") === "1");
  const location = useLocation();
  const navigate = useNavigate();
  const title = useMemo(() => routeTitle(location.pathname), [location.pathname]);
  const me = useMe();
  const searchRef = useRef<HTMLInputElement>(null);

  // ⌘K / Ctrl+K focuses the global search
  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  // Require a real session — no logged-in user, no console.
  if (!localStorage.getItem("access_token")) {
    return <Navigate to="/login" replace />;
  }
  if (me.isError) {
    // Token is present but rejected (expired/invalid) — clear it and sign in again.
    localStorage.removeItem("access_token");
    localStorage.removeItem("organization_id");
    return <Navigate to="/login" replace />;
  }

  const toggleCollapsed = () => {
    setCollapsed((value) => {
      const next = !value;
      localStorage.setItem("sidebar_collapsed", next ? "1" : "0");
      return next;
    });
  };

  return (
    <div className="min-h-screen text-obsidian-900">
      {/* Mobile top bar */}
      <div className="lg:hidden">
        <div className="fixed inset-x-0 top-0 z-40 flex items-center justify-between border-b border-white/40 bg-[var(--sidebar-glass)] px-4 py-3 backdrop-blur-xl">
          <button aria-label="Open navigation" className="focus-ring rounded-lg p-2 text-obsidian-600" onClick={() => setOpen(true)}>
            <Menu aria-hidden className="h-5 w-5" />
          </button>
          <p className="text-sm font-semibold">{title}</p>
          <div className="h-9 w-9" aria-hidden />
        </div>
      </div>

      <div className="flex">
        {/* Desktop sidebar */}
        <div className={cn("fixed inset-y-0 left-0 z-50 hidden p-3 lg:block", collapsed ? "w-[92px]" : "w-[272px]")}>
          <div className="h-full overflow-hidden rounded-2xl shadow-panel">
            <Sidebar collapsed={collapsed} onToggleCollapsed={toggleCollapsed} />
          </div>
        </div>

        {/* Mobile drawer */}
        {open ? (
          <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
            <button aria-label="Close navigation overlay" className="absolute inset-0 bg-obsidian-900/40 backdrop-blur-sm" onClick={() => setOpen(false)} />
            <div className="relative h-full w-[264px]">
              <Sidebar onClose={() => setOpen(false)} />
            </div>
          </div>
        ) : null}

        <main
          className={cn(
            "min-w-0 flex-1 px-4 pb-14 pt-20 sm:px-6 lg:px-8 lg:pt-3 2xl:px-10 transition-[margin] duration-200",
            collapsed ? "lg:ml-[92px]" : "lg:ml-[272px]"
          )}
        >
          <div className="mx-auto max-w-[1640px]">
            {/* Desktop top bar */}
            <div className="mb-6 hidden items-center justify-end gap-3 py-2 lg:flex">
              <label className="relative block w-72 xl:w-96">
                <span className="sr-only">Global search</span>
                <Search aria-hidden className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-obsidian-400" />
                <input
                  ref={searchRef}
                  className="focus-ring h-10 w-full rounded-2xl border border-white/80 bg-white/70 pl-10 pr-16 text-xs font-medium text-obsidian-800 placeholder:text-obsidian-400 shadow-sm backdrop-blur-xl"
                  placeholder="Search audits, URLs, issues..."
                />
                <kbd className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 rounded-lg border border-obsidian-200/80 bg-obsidian-50 px-1.5 py-0.5 text-[10px] font-bold text-obsidian-400">
                  ⌘ K
                </kbd>
              </label>

              <button
                aria-label="Toggle theme"
                onClick={() => document.documentElement.classList.toggle("dark")}
                className="focus-ring relative flex h-10 w-10 items-center justify-center rounded-2xl border border-white/80 bg-white/70 text-obsidian-600 shadow-sm backdrop-blur-xl transition-colors hover:text-blue-600 dark:border-white/10 dark:bg-white/10 dark:text-obsidian-300"
              >
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
                </svg>
              </button>

              <button
                aria-label="Notifications"
                onClick={() => navigate("/notifications")}
                className="focus-ring relative flex h-10 w-10 items-center justify-center rounded-2xl border border-white/80 bg-white/70 text-obsidian-600 shadow-sm backdrop-blur-xl transition-colors hover:text-blue-600 dark:border-white/10 dark:bg-white/10 dark:text-obsidian-300"
              >
                <Bell aria-hidden className="h-4 w-4" />
                <span className="absolute right-2.5 top-2.5 h-2 w-2 rounded-full bg-blue-600 ring-2 ring-white" />
              </button>

              <div className="flex h-10 items-center gap-1.5 rounded-2xl border border-white/80 bg-white/70 px-2.5 shadow-sm backdrop-blur-xl dark:border-white/10 dark:bg-white/10">
                <div className="flex h-7 w-7 items-center justify-center rounded-full bg-slate-200 text-[11px] font-extrabold text-slate-800">
                  {initialsOf(me.data?.full_name, me.data?.email)}
                </div>
                <svg className="h-3.5 w-3.5 text-obsidian-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </div>
            </div>

            <div className="animate-fade-up pt-6 lg:pt-0">
              <Outlet />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
