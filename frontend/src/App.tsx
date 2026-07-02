import { useEffect, useState } from 'react'
import { Link, Route, Routes } from 'react-router-dom'
import './App.css'
import { getStatus } from './api'
import ExercisesPage from './pages/ExercisesPage'
import ProgressPage from './pages/ProgressPage'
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
      <div className="top-bar">
        {stubMode && <p className="stub-mode-badge">Stub mode</p>}
        <nav className="main-nav">
          <Link to="/">Practice</Link>
          <Link to="/progress">Progress</Link>
        </nav>
      </div>
      <Routes>
        <Route path="/" element={<SetupPage />} />
        <Route path="/exercises" element={<ExercisesPage />} />
        <Route path="/progress" element={<ProgressPage />} />
      </Routes>
    </main>
  )
}

export default App
