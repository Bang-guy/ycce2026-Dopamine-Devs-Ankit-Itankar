import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './taniya-index.css'
import App from './taniya-App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
