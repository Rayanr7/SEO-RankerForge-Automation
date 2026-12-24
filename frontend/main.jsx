import { StrictMode } from 'react';
import { Component } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './styles.css';
import './theme.css';

class AppErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="crash-page">
          <h1>RankForge could not load</h1>
          <p>Clear the browser session and refresh the page.</p>
          <button
            className="primary-button"
            onClick={() => {
              localStorage.removeItem('rankforge_session');
              window.location.href = '/';
            }}
          >
            Reset session
          </button>
        </main>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AppErrorBoundary>
      <App />
    </AppErrorBoundary>
  </StrictMode>,
);
