import { Link } from "react-router-dom";
import { GlassPanel } from "../components/ui/GlassPanel";

export default function NotFound() {
  return (
    <div className="flex min-h-[70vh] items-center justify-center">
      <GlassPanel className="max-w-md p-8 text-center">
        <p className="text-xs font-bold uppercase tracking-[0.22em] text-aqua-500">404</p>
        <h1 className="mt-3 text-2xl font-semibold text-frost-900">That route is not part of this console.</h1>
        <p className="mt-3 text-sm leading-6 text-frost-600">Return to the dashboard to continue from a live backend-backed surface.</p>
        <Link className="focus-ring interactive-lift mt-6 inline-flex min-h-10 items-center justify-center rounded-2xl bg-frost-900 px-4 text-sm font-semibold text-white shadow-panel hover:bg-frost-800" to="/">
          Open dashboard
        </Link>
      </GlassPanel>
    </div>
  );
}
