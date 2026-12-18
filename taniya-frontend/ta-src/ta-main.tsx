import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './ta-index.css'
import App from './ta-App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
