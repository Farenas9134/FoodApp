import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.tsx'
// @ts-ignore
import './css/global.css'
import { AuthProvider } from './pages/Auth'
import { SavedRecipesProvider } from "./contexts/SavedRecipesContext";

createRoot(document.getElementById('root')!).render(
  <AuthProvider>
    <SavedRecipesProvider>
      <App />
    </SavedRecipesProvider>
  </AuthProvider>,
)
