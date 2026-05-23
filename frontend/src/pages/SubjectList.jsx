import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { getGrades, getGradeSubjects } from '../api/client.js'
import { useAuth } from '../contexts/AuthContext.jsx'

export default function SubjectList() {
  const { gradeId } = useParams()
  const [grade, setGrade] = useState(null)
  const [subjects, setSubjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    let canceled = false

    const loadData = async () => {
      try {
        const [gradesData, subjectsData] = await Promise.all([
          getGrades(),
          getGradeSubjects(gradeId),
        ])
        if (canceled) return
        const found = gradesData.find((g) => g.id === Number(gradeId))
        setGrade(found || null)
        setSubjects(subjectsData)
      } catch (err) {
        if (!canceled) {
          setError('加载科目列表失败：' + (err.response?.data?.detail || err.message))
        }
      } finally {
        if (!canceled) setLoading(false)
      }
    }

    loadData()
    return () => { canceled = true }
  }, [gradeId])

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const handleSubjectClick = (subject) => {
    navigate(`/learn/${subject.id}`, {
      state: {
        gradeName: grade?.name,
        subjectName: subject.name,
        gradeId: Number(gradeId),
      },
    })
  }

  const handleExamClick = (subject) => {
    navigate(`/exam/${subject.id}`, {
      state: {
        gradeName: grade?.name,
        subjectName: subject.name,
        gradeId: Number(gradeId),
      },
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[#1e1e2e] flex items-center justify-center">
        <div className="text-gray-400 text-lg">加载中...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[#1e1e2e]">
      {/* 顶部导航 */}
      <header className="bg-[#2b2b3d] border-b border-[#3a3a4e] px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link to="/grades" className="text-gray-400 hover:text-white transition-colors">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </Link>
            <span className="text-2xl">📚</span>
            <h1 className="text-xl font-bold text-white">
              {grade ? `${grade.name} 科目` : '科目选择'}
            </h1>
          </div>
          <div className="flex items-center gap-4">
            <Link to="/wrong-answers" className="text-sm text-gray-400 hover:text-[#5865F2] transition-colors">
              错题本
            </Link>
            <Link to="/reports" className="text-sm text-gray-400 hover:text-[#5865F2] transition-colors">
              学习报告
            </Link>
            <span className="text-gray-400 text-sm">{user?.username || '用户'}</span>
            <button
              onClick={handleLogout}
              className="text-sm text-gray-400 hover:text-red-400 transition-colors cursor-pointer"
            >
              退出
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        {error && (
          <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-xl text-sm mb-6">
            {error}
          </div>
        )}

        {grade && (
          <div className="mb-6">
            <span className="inline-block bg-[#5865F2]/20 text-[#5865F2] text-sm font-medium px-4 py-1.5 rounded-full">
              {grade.name}
            </span>
          </div>
        )}

        {subjects.length === 0 && !error ? (
          <div className="text-center py-20">
            <span className="text-6xl block mb-4">📭</span>
            <p className="text-gray-400 text-lg">暂无可选科目</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-5">
            {subjects.map((subject) => (
              <button
                key={subject.id}
                onClick={() => handleSubjectClick(subject)}
                className="bg-[#2b2b3d] border border-[#3a3a4e] rounded-2xl p-6 text-center hover:border-[#5865F2] hover:bg-[#32324a] hover:scale-105 active:scale-95 transition-all duration-200 cursor-pointer group"
              >
                <div className="text-5xl mb-3">{subject.icon || '📖'}</div>
                <div className="text-white font-semibold text-lg">{subject.name}</div>
                <div className="mt-3 flex gap-2 justify-center">
                  <span className="text-xs bg-[#5865F2]/20 text-[#5865F2] px-3 py-1 rounded-full">AI 学习</span>
                  <span
                    onClick={(e) => { e.stopPropagation(); handleExamClick(subject); }}
                    className="text-xs bg-[#4CAF50]/20 text-[#4CAF50] px-3 py-1 rounded-full hover:bg-[#4CAF50]/40 cursor-pointer transition-colors"
                  >做题</span>
                </div>
              </button>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
