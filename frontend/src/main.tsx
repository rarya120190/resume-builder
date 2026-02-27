/**
 * src/main.tsx — React Application Entry Point
 *
 * PURPOSE:
 *   Bootstraps the React 18 app by mounting <App /> into the
 *   #root div defined in index.html.
 *
 *   StrictMode is enabled in development — it intentionally double-invokes
 *   certain lifecycle methods to catch side-effect bugs early.
 *
 * EXTENDING:
 *   - Add global providers here (React Query, Redux, Auth context, etc.)
 *     e.g.: <QueryClientProvider client={queryClient}><App /></QueryClientProvider>
 */

import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
