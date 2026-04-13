import { useState } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'

import ChatWindow from './components/ChatWindow'
import { OntologyEditorWorkspace } from './components/editor/OntologyEditorWorkspace'
import './App.css'

const USER_ID_KEY = 'eragent_user_id'

function ChatHome() {
  const [userId, setUserId] = useState<string | null>(() => {
    try {
      return localStorage.getItem(USER_ID_KEY)
    } catch {
      return null
    }
  })

  const handleLogin = (name: string) => {
    try {
      localStorage.setItem(USER_ID_KEY, name)
    } catch {
      // ignore storage failures
    }
    setUserId(name)
  }

  const handleLogout = () => {
    try {
      localStorage.removeItem(USER_ID_KEY)
    } catch {
      // ignore storage failures
    }
    setUserId(null)
  }

  return (
    <ChatWindow
      userId={userId}
      onLogin={handleLogin}
      onLogout={handleLogout}
    />
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<ChatHome />} />
        <Route path="/editor" element={<OntologyEditorWorkspace showBackButton={true} />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
