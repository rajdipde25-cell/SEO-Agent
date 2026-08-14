import React from "react";
import { GlassPanel } from "../ui/GlassPanel";
import { Button } from "../ui/Button";

interface State {
  hasError: boolean;
}

export class ErrorBoundary extends React.Component<React.PropsWithChildren, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <GlassPanel className="max-w-lg p-8 text-center">
          <h1 className="text-2xl font-semibold text-frost-900">The interface hit an unexpected state.</h1>
          <p className="mt-3 text-sm leading-6 text-frost-600">Refresh the workspace to rebuild the current view.</p>
          <Button className="mt-6" variant="primary" onClick={() => window.location.reload()}>
            Refresh
          </Button>
        </GlassPanel>
      </div>
    );
  }
}
