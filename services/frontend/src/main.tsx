import React from 'react';
import ReactDOM from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ErrorBoundary } from 'react-error-boundary';
import App from './App';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function FallbackError({ error }: { error: Error }) {
  return (
    <div role="alert" style={{ padding: '2rem', color: 'red' }}>
      <h2>Erreur de présentation critique</h2>
      <pre>{error.message}</pre>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <ErrorBoundary FallbackComponent={FallbackError}>
        <App />
      </ErrorBoundary>
    </QueryClientProvider>
  </React.StrictMode>
);
