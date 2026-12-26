import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createHashRouter, Navigate, RouterProvider } from 'react-router-dom'
import { Layout } from './components/Layout'
import './index.css'
import { AskPage } from './pages/Ask'
import { FoolPage } from './pages/Fool'
import { LimitsPage } from './pages/Limits'
import { PastPage } from './pages/Past'
import { TestsPage } from './pages/Tests'
import { WarnPage } from './pages/Warn'

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, refetchOnWindowFocus: false, retry: 1 } } })
const router = createHashRouter([{
  element: <Layout />,
  children: [
    { path: '/ask', element: <AskPage /> }, { path: '/fool', element: <FoolPage /> }, { path: '/past', element: <PastPage /> }, { path: '/warn', element: <WarnPage /> },
    { path: '/tests', element: <TestsPage /> }, { path: '/limits', element: <LimitsPage /> }, { path: '*', element: <Navigate to="/ask" replace /> },
  ],
}])
createRoot(document.getElementById('root')!).render(<StrictMode><QueryClientProvider client={qc}><RouterProvider router={router} /></QueryClientProvider></StrictMode>)
