import React from 'react';
import ReactDOM from 'react-dom/client';
import './styles.css';
import App from './App';

try {
  const rootElement = document.getElementById('root');
  if (!rootElement) throw new Error("Root not found");

  const root = ReactDOM.createRoot(rootElement);
  root.render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );
} catch (e) {
  // Fail loud instead of a silent white screen.
  console.error("Failed to bootstrap app:", e);
  const message = e instanceof Error ? e.message : String(e);
  document.body.innerHTML = `<pre style="padding:16px;font-family:ui-monospace,Consolas,monospace;white-space:pre-wrap">Shadow Relay failed to load.\n\n${message}</pre>`;
}
