import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useLocation, useNavigate } from 'react-router-dom'
import {
  createConversation,
  getConversations,
  getMessages,
  sendMessage as sendMessageApi,
  deleteConversation as deleteConversationApi,
} from '../api/client.js'
import { useAuth } from '../contexts/AuthContext.jsx'

export default function Learning() {
  const { gradeSubjectId } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  const gradeName = location.state?.gradeName || ''
  const subjectName = location.state?.subjectName || ''

  const [conversations, setConversations] = useState([])
  const [currentConvId, setCurrentConvId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [loadingConv, setLoadingConv] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const messagesEndRef = useRef(null)

  // 加载对话列表
  const loadConversations = useCallback(async () => {
    try {
      const data = await getConversations()
      // 过滤当前年级科目
      const filtered = data.filter(
        (c) => c.grade_subject_id === Number(gradeSubjectId)
      )
      setConversations(filtered)
    } catch {
      // 忽略
    }
  }, [gradeSubjectId])

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  // 加载指定对话的消息
  const loadMessages = useCallback(async (convId) => {
    setLoadingConv(true)
    try {
      const data = await getMessages(convId)
      setMessages(data)
    } catch {
      setMessages([])
    } finally {
      setLoadingConv(false)
    }
  }, [])

  // 切换对话
  const handleSelectConversation = (convId) => {
    setCurrentConvId(convId)
    loadMessages(convId)
  }

  // 新建对话
  const handleNewConversation = async () => {
    const title = `${subjectName || '学习'} - ${new Date().toLocaleString('zh-CN')}`
    try {
      const conv = await createConversation(Number(gradeSubjectId), title)
      setConversations((prev) => [conv, ...prev])
      setCurrentConvId(conv.id)
      setMessages([])
    } catch {
      // 忽略
    }
  }

  // 删除对话
  const handleDeleteConversation = async (e, convId) => {
    e.stopPropagation()
    try {
      await deleteConversationApi(convId)
      setConversations((prev) => prev.filter((c) => c.id !== convId))
      if (currentConvId === convId) {
        setCurrentConvId(null)
        setMessages([])
      }
    } catch {
      // 忽略
    }
  }

  // 发送消息
  const handleSend = async () => {
    const content = input.trim()
    if (!content || sending) return

    // 如果没有当前对话，先创建
    let convId = currentConvId
    if (!convId) {
      const title = `${subjectName || '学习'} - ${new Date().toLocaleString('zh-CN')}`
      try {
        const conv = await createConversation(Number(gradeSubjectId), title)
        setConversations((prev) => [conv, ...prev])
        convId = conv.id
        setCurrentConvId(conv.id)
      } catch {
        return
      }
    }

    // 添加用户消息到界面
    const tempUserMsg = { role: 'user', content, id: Date.now() }
    setMessages((prev) => [...prev, tempUserMsg])
    setInput('')
    setSending(true)

    try {
      // 发送并等待 AI 回复
      const reply = await sendMessageApi(convId, content)
      setMessages((prev) => [...prev, reply])
      // 刷新对话列表以更新更新时间
      loadConversations()
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: '抱歉，AI 回复出错，请稍后重试。', id: Date.now() + 1 },
      ])
    } finally {
      setSending(false)
    }
  }

  // 键盘快捷键
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const handleBack = () => {
    navigate(`/grades/${location.state?.gradeId || ''}/subjects`)
  }

  return (
    <div className="h-screen bg-[#1e1e2e] flex flex-col">
      {/* 顶部导航 */}
      <header className="bg-[#2b2b3d] border-b border-[#3a3a4e] px-4 py-3 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="text-gray-400 hover:text-white transition-colors cursor-pointer p-1"
            title={sidebarOpen ? '收起侧边栏' : '展开侧边栏'}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              {sidebarOpen ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 19l-7-7 7-7" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 5l7 7-7 7" />
              )}
            </svg>
          </button>
          <button
            onClick={handleBack}
            className="text-gray-400 hover:text-white transition-colors cursor-pointer p-1"
            title="返回科目列表"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <span className="text-2xl">🤖</span>
          <div>
            <h1 className="text-lg font-bold text-white">
              {subjectName || 'AI 学习'}
            </h1>
            {gradeName && (
              <span className="text-xs text-gray-500">{gradeName}</span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-4">
          <button
            onClick={handleNewConversation}
            className="bg-[#5865F2] hover:bg-[#4752c4] text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors cursor-pointer"
          >
            + 新建对话
          </button>
          <span className="text-gray-400 text-sm hidden sm:inline">{user?.username}</span>
          <button
            onClick={handleLogout}
            className="text-sm text-gray-400 hover:text-red-400 transition-colors cursor-pointer"
          >
            退出
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* 左侧：对话历史 */}
        <aside
          className={`${
            sidebarOpen ? 'w-64' : 'w-0'
          } bg-[#252538] border-r border-[#3a3a4e] transition-all duration-300 overflow-hidden shrink-0`}
        >
          <div className="w-64 h-full flex flex-col">
            <div className="p-3 border-b border-[#3a3a4e]">
              <button
                onClick={handleNewConversation}
                className="w-full bg-[#5865F2] hover:bg-[#4752c4] text-white text-sm font-medium px-4 py-2.5 rounded-lg transition-colors cursor-pointer"
              >
                + 新建对话
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-2 space-y-1">
              {conversations.length === 0 ? (
                <div className="text-gray-500 text-sm text-center py-8">暂无对话记录</div>
              ) : (
                conversations.map((conv) => (
                  <div
                    key={conv.id}
                    onClick={() => handleSelectConversation(conv.id)}
                    className={`group flex items-center justify-between px-3 py-2.5 rounded-lg cursor-pointer transition-colors text-sm ${
                      currentConvId === conv.id
                        ? 'bg-[#5865F2]/20 text-white'
                        : 'text-gray-300 hover:bg-[#2b2b3d]'
                    }`}
                  >
                    <span className="truncate flex-1">{conv.title}</span>
                    <button
                      onClick={(e) => handleDeleteConversation(e, conv.id)}
                      className="text-gray-500 hover:text-red-400 opacity-0 group-hover:opacity-100 transition-all cursor-pointer shrink-0 ml-2"
                      title="删除对话"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </aside>

        {/* 右侧：聊天区域 */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* 消息列表 */}
          <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
            {!currentConvId && messages.length === 0 && (
              <div className="h-full flex flex-col items-center justify-center text-center">
                <span className="text-7xl mb-4">🤖</span>
                <h2 className="text-2xl font-bold text-white mb-2">
                  {subjectName || 'AI 智能学习'}
                </h2>
                <p className="text-gray-400 max-w-md">
                  你可以问我关于 {gradeName} {subjectName} 的任何问题，我来帮你解答！
                </p>
                <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-lg">
                  {[
                    { icon: '💡', text: '解释这个概念' },
                    { icon: '✍️', text: '出一道练习题' },
                    { icon: '📖', text: '总结知识点' },
                    { icon: '🔍', text: '帮我分析错题' },
                  ].map((item, i) => (
                    <button
                      key={i}
                      onClick={() => setInput(item.text)}
                      className="bg-[#2b2b3d] border border-[#3a3a4e] rounded-xl px-4 py-3 text-left text-sm text-gray-300 hover:border-[#5865F2] hover:bg-[#32324a] transition-all cursor-pointer"
                    >
                      <span className="mr-2">{item.icon}</span>
                      {item.text}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {loadingConv && (
              <div className="flex justify-center py-4">
                <div className="text-gray-400 text-sm">加载消息中...</div>
              </div>
            )}

            {messages.map((msg, idx) => (
              <div
                key={msg.id || idx}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] md:max-w-[70%] rounded-2xl px-5 py-3 ${
                    msg.role === 'user'
                      ? 'bg-[#5865F2] text-white rounded-br-md'
                      : 'bg-[#2b2b3d] border border-[#3a3a4e] text-gray-200 rounded-bl-md'
                  }`}
                >
                  {msg.role === 'assistant' && (
                    <div className="flex items-center gap-2 mb-1.5">
                      <span className="text-sm">🤖</span>
                      <span className="text-xs text-gray-500">AI 助教</span>
                    </div>
                  )}
                  <div className="text-sm leading-relaxed whitespace-pre-wrap">
                    {msg.content}
                  </div>
                  {msg.created_at && (
                    <div className={`text-xs mt-1.5 ${msg.role === 'user' ? 'text-white/60' : 'text-gray-500'}`}>
                      {new Date(msg.created_at).toLocaleTimeString('zh-CN', {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {sending && (
              <div className="flex justify-start">
                <div className="bg-[#2b2b3d] border border-[#3a3a4e] rounded-2xl rounded-bl-md px-5 py-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm">🤖</span>
                    <div className="flex gap-1">
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* 底部输入框 */}
          <div className="border-t border-[#3a3a4e] px-4 py-4 bg-[#252538]">
            <div className="max-w-4xl mx-auto flex gap-3">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={`输入你的${subjectName || '学习'}问题...`}
                disabled={sending}
                className="flex-1 px-5 py-3 bg-[#1e1e2e] border border-[#3a3a4e] rounded-xl text-white placeholder-gray-500 focus:outline-none focus:border-[#5865F2] focus:ring-1 focus:ring-[#5865F2] transition-colors disabled:opacity-50"
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || sending}
                className="bg-[#5865F2] hover:bg-[#4752c4] disabled:bg-[#3a3a5c] disabled:cursor-not-allowed text-white px-6 py-3 rounded-xl transition-all duration-200 cursor-pointer shrink-0"
              >
                {sending ? (
                  <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                ) : (
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19V5m0 0l-7 7m7-7l7 7" />
                  </svg>
                )}
              </button>
            </div>
            <div className="max-w-4xl mx-auto mt-2 text-center">
              <span className="text-xs text-gray-500">AI 回复仅供参考，请结合教材学习</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
