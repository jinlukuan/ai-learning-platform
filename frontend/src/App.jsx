import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import GradeSelect from './pages/GradeSelect.jsx'
import SubjectList from './pages/SubjectList.jsx'
import Learning from './pages/Learning.jsx'
import Exam from './pages/Exam.jsx'
import WrongAnswers from './pages/WrongAnswers.jsx'
import Reports from './pages/Reports.jsx'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen bg-[#1e1e2e] flex items-center justify-center">
        <div className="text-gray-400 text-lg">加载中...</div>
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return children
}

function PublicRoute({ children }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen bg-[#1e1e2e] flex items-center justify-center">
        <div className="text-gray-400 text-lg">加载中...</div>
      </div>
    )
  }

  if (user) {
    return <Navigate to="/grades" replace />
  }

  return children
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
      <Route path="/register" element={<PublicRoute><Register /></PublicRoute>} />
      <Route path="/grades" element={<ProtectedRoute><GradeSelect /></ProtectedRoute>} />
      <Route path="/grades/:gradeId/subjects" element={<ProtectedRoute><SubjectList /></ProtectedRoute>} />
      <Route path="/learn/:gradeSubjectId" element={<ProtectedRoute><Learning /></ProtectedRoute>} />
      <Route path="/exam/:gradeSubjectId" element={<ProtectedRoute><Exam /></ProtectedRoute>} />
      <Route path="/wrong-answers" element={<ProtectedRoute><WrongAnswers /></ProtectedRoute>} />
      <Route path="/reports" element={<ProtectedRoute><Reports /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/grades" replace />} />
    </Routes>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
