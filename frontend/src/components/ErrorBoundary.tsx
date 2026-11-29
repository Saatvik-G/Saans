import React from "react";

interface ErrorBoundaryProps {
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          className="min-h-screen bg-paper text-ink p-8 flex flex-col items-center justify-center text-center font-mono"
        >
          <div className="max-w-lg p-6 border-2 border-ink bg-paper-card space-y-3">
            <h1 className="font-serif text-2xl font-bold">
              Saans Field Almanac — Temporary Display Error
            </h1>
            <p className="text-sm">
              We encountered an unexpected rendering error. Your local household ledger remains
              safe.
            </p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="min-h-[44px] px-4 py-2 border-2 border-ink bg-ink text-paper text-xs font-bold uppercase"
            >
              Reload Field Almanac
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
