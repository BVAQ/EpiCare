import { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';

import { ApiError } from '@/shared/api/client';

import { Button } from './primitives/button';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Hook for a future client-side error reporter.
    console.error('ui_error_boundary', error, info.componentStack);
  }

  private reset = () => this.setState({ error: null });

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;
    if (this.props.fallback) return this.props.fallback;

    return (
      <div role="alert" className="mx-auto max-w-lg space-y-3 rounded-lg border p-6">
        <h2 className="text-lg font-semibold">Đã xảy ra lỗi</h2>
        <p className="text-sm text-muted-foreground">
          Trang này không hiển thị được. Vui lòng thử lại hoặc liên hệ quản trị hệ thống.
        </p>
        {error instanceof ApiError && (
          <p className="font-mono text-xs text-muted-foreground">Mã yêu cầu: {error.requestId}</p>
        )}
        <Button variant="outline" onClick={this.reset}>
          Thử lại
        </Button>
      </div>
    );
  }
}
