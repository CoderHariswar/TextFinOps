import { Routes, Route } from 'react-router-dom'
import Dashboard from '@/pages/Dashboard'
import InwardDetail from '@/pages/InwardDetail'
import Layout from '@/components/Layout'
import { Toaster } from '@/components/ui/toaster'

function App() {
  return (
    <>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/inward/:id" element={<InwardDetail />} />
        </Routes>
      </Layout>
      <Toaster />
    </>
  )
}

export default App
