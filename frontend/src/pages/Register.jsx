import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register as registerApi } from '../api/client.js'
import { useAuth } from '../contexts/AuthContext.jsx'

export default function Register() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (!username.trim()) {
      setError('请输入用户名')
      return
    }
    if (username.trim().length < 2) {
      setError('用户名至少 2 个字符')
      return
    }
    if (!password) {
      setError('请输入密码')
      return
    }
    if (password.length < 6) {
      setError('密码至少 6 个字符')
      return
    }
    if (password !== confirmPassword) {
      setError('两次输入的密码不一致')
      return
    }

    setSubmitting(true)
    try {
      const data = await registerApi(username, password)
      login(data, data.token)
      navigate('/grades', { replace: true })
    } catch (err) {
      const msg = err.response?.data?.detail || '注册失败，请稍后重试'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#1e1e2e] flex items-center justify-center p-4">
      <div className="bg-[#2b2b3d] rounded-2xl shadow-2xl p-10 md:p-12 max-w-md w-full">
        <div className="text-center mb-8">
          <span className="text-5xl block mb-3">🚀</span>
          <h1 className="text-3xl font-bold text-white">注册</h1>
          <p className="text-gray-400 mt-2">创建账号，开启 AI 学习之旅</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">用户名</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-4 py-3 bg-[#1e1e2e] border border-[#3a3a4e] rounded-xl text-white placeholder-gray-500 focus:outline-none focus:border-[#5865F2] focus:ring-1 focus:ring-[#5865F2] transition-colors"
              placeholder="请输入用户名"
              autoComplete="username"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">密码</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 bg-[#1e1e2e] border border-[#3a3a4e] rounded-xl text-white placeholder-gray-500 focus:outline-none focus:border-[#5865F2] focus:ring-1 focus:ring-[#5865F2] transition-colors"
              placeholder="至少 6 位密码"
              autoComplete="new-password"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1.5">确认密码</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full px-4 py-3 bg-[#1e1e2e] border border-[#3a3a4e] rounded-xl text-white placeholder-gray-500 focus:outline-none focus:border-[#5865F2] focus:ring-1 focus:ring-[#5865F2] transition-colors"
              placeholder="再次输入密码"
              autoComplete="new-password"
            />
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-xl text-sm">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-[#5865F2] hover:bg-[#4752c4] disabled:bg-[#3a3a5c] disabled:cursor-not-allowed text-white font-semibold text-lg px-6 py-3.5 rounded-xl transition-all duration-200 shadow-lg hover:shadow-xl cursor-pointer"
          >
            {submitting ? '注册中...' : '注册'}
          </button>
        </form>

        <div className="mt-6 text-center text-gray-400 text-sm">
          已有账号？{' '}
          <Link to="/login" className="text-[#5865F2] hover:text-[#7a82f5] font-medium transition-colors">
            立即登录
          </Link>
        </div>
      </div>
    </div>
  )
}
