import axios from 'axios'

const api = axios.create({
  baseURL: '/ai/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器：从 localStorage 取 token 加到 Authorization header
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截器：401 时清除 token 跳转到 /login
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      // 避免在登录页面重复跳转
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

// ===== 用户认证 =====
export const login = (username, password) =>
  api.post('/auth/login', { username, password }).then((res) => res.data)

export const register = (username, password) =>
  api.post('/auth/register', { username, password }).then((res) => res.data)

export const getMe = () =>
  api.get('/auth/me').then((res) => res.data)

// ===== 年级科目 =====
export const getGrades = () =>
  api.get('/grades').then((res) => res.data)

export const getSubjects = () =>
  api.get('/subjects').then((res) => res.data)

export const getGradeSubjects = (gradeId) =>
  api.get(`/grades/${gradeId}/subjects`).then((res) => res.data)

export const getAllGradeSubjects = () =>
  api.get('/grade-subjects').then((res) => res.data)

// ===== 知识点 =====
export const getKnowledgePoints = (gradeSubjectId) =>
  api.get(`/grade-subjects/${gradeSubjectId}/knowledge-points`).then((res) => res.data)

// ===== AI 对话 =====
export const createConversation = (gradeSubjectId, title) =>
  api.post('/chat/conversations', { grade_subject_id: gradeSubjectId, title }).then((res) => res.data)

export const getConversations = () =>
  api.get('/chat/conversations').then((res) => res.data)

export const getMessages = (conversationId) =>
  api.get(`/chat/conversations/${conversationId}/messages`).then((res) => res.data)

export const sendMessage = (conversationId, content) =>
  api.post(`/chat/conversations/${conversationId}/messages`, { content }).then((res) => res.data)

export const deleteConversation = (conversationId) =>
  api.delete(`/chat/conversations/${conversationId}`).then((res) => res.data)

// ===== 出题批改 =====
export const generateExam = (data) =>
  api.post('/exam/generate', data).then((res) => res.data)

export const gradeExam = (data) =>
  api.post('/exam/grade', data).then((res) => res.data)

// ===== 错题本 =====
export const getWrongAnswers = (params) =>
  api.get('/wrong-answers', { params }).then((res) => res.data)

export const deleteWrongAnswer = (id) =>
  api.delete(`/wrong-answers/${id}`).then((res) => res.data)

// ===== 学习报告 =====
export const getReportSummary = () =>
  api.get('/reports/summary').then((res) => res.data)

export const getReportDaily = (params) =>
  api.get('/reports/daily', { params }).then((res) => res.data)

export const getReportSubject = () =>
  api.get('/reports/subject').then((res) => res.data)

export default api
