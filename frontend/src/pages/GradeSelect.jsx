import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getGrades } from '../api/client.js'
import { useAuth } from '../contexts/AuthContext.jsx'

const LEVEL_NAMES = {
  primary: '小学',
  middle: '初中',
  high: '高中',
}

const LEVEL_COLORS = {
  primary: {
    bg: 'bg-blue-500/10',
    border: 'border-blue-500/30',
    text: 'text-blue-400',
    badge: 'bg-blue-500',
  },
  middle: {
    bg: 'bg-green-500/10',
    border: 'border-green-500/30',
    text: 'text-green-400',
    badge: 'bg-green-500',
  },
  high: {
    bg: 'bg-purple-500/10',
    border: 'border-purple-500/30',
    text: 'text-purple-400',
    badge: 'bg-purple-500',
  },
}

const GRADE_EMOJIS = [
  '🖍️', '✏️', '📚', '📖', '📝', '🎯',
  '🔬', '📐', '🌍', '🧪', '📊', '🎓',
]

export default function GradeSelect() {
  const [grades, setGrades] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    getGrades()
      .then((data) => setGrades(data))
      .catch((err) => setError('加载年级列表失败：' + (err.response?.data?.detail || err.message)))
      .finally(() => setLoading(false))
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const handleGradeClick = (gradeId) => {
    navigate(`/grades/${gradeId}/subjects`)
  }

  const grouped = {
    primary: grades.filter((g) => g.type === 'primary'),
    middle: grades.filter((g) => g.type === 'middle'),
    high: grades.filter((g) => g.type === 'high'),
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
            <span className="text-2xl">🤖</span>
            <h1 className="text-xl font-bold text-white">选择年级</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-gray-400 text-sm">
              {user?.username || '用户'}
            </span>
            <button
              onClick={handleLogout}
              className="text-sm text-gray-400 hover:text-red-400 transition-colors cursor-pointer"
            >
              退出登录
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

        {['primary', 'middle', 'high'].map((level) => {
          const levelGrades = grouped[level]
          if (levelGrades.length === 0) return null
          const colors = LEVEL_COLORS[level]

          return (
            <section key={level} className="mb-10">
              <h2 className={`text-lg font-semibold ${colors.text} mb-4 flex items-center gap-2`}>
                <span className={`inline-block w-2 h-2 rounded-full ${colors.badge}`}></span>
                {LEVEL_NAMES[level]}
                <span className="text-gray-500 text-sm font-normal">({levelGrades.length}个年级)</span>
              </h2>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
                {levelGrades.map((grade, idx) => (
                  <button
                    key={grade.id}
                    onClick={() => handleGradeClick(grade.id)}
                    className={`${colors.bg} ${colors.border} border rounded-2xl p-5 text-center hover:scale-105 active:scale-95 transition-all duration-200 cursor-pointer group`}
                  >
                    <div className="text-4xl mb-2">{GRADE_EMOJIS[grade.level - 1] || '📚'}</div>
                    <div className="text-white font-semibold text-base">{grade.name}</div>
                    <div className={`text-xs ${colors.text} mt-1 opacity-70`}>{LEVEL_NAMES[level]}</div>
                  </button>
                ))}
              </div>
            </section>
          )
        })}
      </main>
    </div>
  )
}
