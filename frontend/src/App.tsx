import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { ErrorBoundary } from "./components/layout/ErrorBoundary";
import { LoadingState } from "./components/ui/LoadingState";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const Audits = lazy(() => import("./pages/Audits"));
const Issues = lazy(() => import("./pages/Issues"));
const IssueDetail = lazy(() => import("./pages/IssueDetail"));
const Reports = lazy(() => import("./pages/Reports"));
const LinkGraph = lazy(() => import("./pages/LinkGraph"));
const Competitors = lazy(() => import("./pages/Competitors"));
const AIStudio = lazy(() => import("./pages/AIStudio"));
const Notifications = lazy(() => import("./pages/Notifications"));
const Settings = lazy(() => import("./pages/Settings"));
const Poem = lazy(() => import("./pages/Poem"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Login = lazy(() => import("./pages/Login"));
const Register = lazy(() => import("./pages/Register"));
const NotFound = lazy(() => import("./pages/NotFound"));

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Suspense fallback={<div className="p-6"><LoadingState label="Loading module" /></div>}>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route element={<AppShell />}>
              <Route index element={<Dashboard />} />
              <Route path="audits" element={<Audits />} />
              <Route path="issues" element={<Issues />} />
              <Route path="issues/:issueId" element={<IssueDetail />} />
              <Route path="reports" element={<Reports />} />
              <Route path="link-graph" element={<LinkGraph />} />
              <Route path="competitors" element={<Competitors />} />
              <Route path="ai-studio" element={<AIStudio />} />
              <Route path="notifications" element={<Notifications />} />
              <Route path="settings" element={<Settings />} />
              <Route path="poem" element={<Poem />} />
              <Route path="analytics" element={<Analytics />} />
              <Route path="scans/detail" element={<Navigate to="/audits" replace />} />
              <Route path="prompts" element={<Navigate to="/ai-studio" replace />} />
              <Route path="evidence" element={<Navigate to="/issues" replace />} />
              <Route path="comparison" element={<Navigate to="/reports" replace />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
