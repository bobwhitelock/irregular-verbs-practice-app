import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router-dom'
import './App.css'
import { getStatus } from './api'
import ExercisesPage from './pages/ExercisesPage'
import SetupPage from './pages/SetupPage'

function App() {
  const [stubMode, setStubMode] = useState(false)

  useEffect(() => {
    getStatus()
      .then((status) => setStubMode(status.stub_mode))
      .catch((err) => console.error('Failed to fetch status:', err))
  }, [])

  return (
    <main className="app">
      {stubMode && <p className="stub-mode-badge">Stub mode</p>}
      <Routes>
        <Route path="/" element={<SetupPage />} />
        <Route path="/exercises" element={<ExercisesPage />} />
      </Routes>
    </main>
  )
}

export default App
