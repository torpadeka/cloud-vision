import { Component, type ReactNode } from 'react';
import { Message } from './parts';
import { TO_MATCHES } from './route';

/** An unexpected error must never leave an empty page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  override state: { error: Error | null } = { error: null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  override render() {
    if (!this.state.error) return this.props.children;
    return (
      <Message
        title="Something went wrong on this page"
        action={
          <button
            type="button"
            className="go"
            onClick={() => {
              window.location.hash = TO_MATCHES;
              window.location.reload();
            }}
          >
            Back to all matches
          </button>
        }
      >
        <p>Your matches are safe. If it happens again, please report this text:</p>
        <pre>{this.state.error.message}</pre>
      </Message>
    );
  }
}
