# AI 学习平台 - API 契约 & 设计规范

## 数据库模型 (SQLite + SQLAlchemy)

### User (用户)
```
id: int PK
username: str UNIQUE
password_hash: str
is_admin: bool default false
created_at: datetime
```

### Grade (年级)
```
id: int PK
name: str (e.g. "一年级", "初一", "高一")
level: int (1-12, 排序用)
type: str (primary/middle/high)
```

### Subject (科目)
```
id: int PK
name: str (e.g. "语文", "数学")
icon: str (emoji)
```

### GradeSubject (年级科目关联)
```
id: int PK
grade_id: int FK -> Grade
subject_id: int FK -> Subject
```

### KnowledgePoint (知识点)
```
id: int PK
grade_subject_id: int FK -> GradeSubject
name: str
content: text (知识点详细内容)
parent_id: int nullable FK -> KnowledgePoint (树形结构)
order: int (排序)
```

### Conversation (AI 对话)
```
id: int PK
user_id: int FK -> User
grade_subject_id: int FK -> GradeSubject
title: str
created_at: datetime
updated_at: datetime
```

### Message (对话消息)
```
id: int PK
conversation_id: int FK -> Conversation
role: str (user/assistant)
content: text
created_at: datetime
```

### Question (题目)
```
id: int PK
grade_subject_id: int FK -> GradeSubject
knowledge_point_id: int FK -> KnowledgePoint
type: str (choice/fill/essay)
question: text
options: text (JSON array, 选择题用)
answer: text
explanation: text
difficulty: int (1-5)
```

### WrongAnswer (错题本)
```
id: int PK
user_id: int FK -> User
question_id: int FK -> Question
user_answer: text
correct: bool
created_at: datetime
```

### StudyRecord (学习记录)
```
id: int PK
user_id: int FK -> User
grade_subject_id: int FK -> GradeSubject
date: date
duration_minutes: int
questions_done: int
questions_correct: int
```

## REST API 端点

### 用户系统
```
POST   /api/auth/register          { username, password } -> { id, username, token }
POST   /api/auth/login             { username, password } -> { id, username, token }
GET    /api/auth/me                -> { id, username, grade_subjects }
```

### 年级科目
```
GET    /api/grades                 -> [{ id, name, level, type }]
GET    /api/grades/:id/subjects    -> [{ id, name, icon }]
GET    /api/grade-subjects         -> [{ id, grade_name, subject_name, icon, type }]
```

### 知识点
```
GET    /api/grade-subjects/:id/knowledge-points -> tree structure
```

### AI 对话
```
POST   /api/chat/conversations     { grade_subject_id, title } -> { id, ... }
GET    /api/chat/conversations     -> [{ id, title, updated_at, ... }]
GET    /api/chat/conversations/:id/messages -> [{ role, content, created_at }]
POST   /api/chat/conversations/:id/messages { content } -> { role, content } (AI回复)
DELETE /api/chat/conversations/:id
```

### 出题批改
```
POST   /api/exam/generate          { grade_subject_id, knowledge_point_ids, count, types } -> [{ id, question, options, type }]
POST   /api/exam/grade             { answers: [{ question_id, user_answer }] } -> [{ question_id, correct, correct_answer, explanation, score }]
```

### 错题本
```
GET    /api/wrong-answers          ?grade_subject_id -> [{ id, question, user_answer, correct_answer, explanation, created_at }]
DELETE /api/wrong-answers/:id
```

### 学习报告
```
GET    /api/reports/summary        -> { total_study_minutes, total_questions, accuracy, streak_days }
GET    /api/reports/daily          ?days=7 -> [{ date, duration, questions_done, accuracy }]
GET    /api/reports/subject        -> [{ subject_name, questions_done, accuracy }]
```

## 技术栈
- 后端: FastAPI + SQLAlchemy + SQLite + JWT (python-jose)
- 前端: React 19 + Vite + Tailwind CSS 4 + React Router 7
- AI: 通过 HTTP 调用大模型 API (kimi/科大讯飞等)

## 目录结构
```
ai-learning-platform/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── models.py            # SQLAlchemy 模型
│   ├── database.py          # 数据库初始化
│   ├── auth.py              # JWT 认证
│   ├── routers/
│   │   ├── auth.py          # 用户注册登录
│   │   ├── grades.py        # 年级科目
│   │   ├── chat.py          # AI 对话
│   │   ├── exam.py          # 出题批改
│   │   ├── wrong_answers.py # 错题本
│   │   └── reports.py       # 学习报告
│   ├── services/
│   │   └── ai_service.py    # AI 大模型调用
│   ├── requirements.txt
│   └── seed_data.py         # 初始化种子数据
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   ├── api/
│   │   │   └── client.js    # API 客户端
│   │   ├── contexts/
│   │   │   └── AuthContext.jsx
│   │   └── pages/
│   │       ├── Login.jsx
│   │       ├── Register.jsx
│   │       ├── GradeSelect.jsx
│   │       ├── SubjectList.jsx
│   │       ├── Learning.jsx  (AI 对话界面)
│   │       ├── Exam.jsx      (出题做题)
│   │       ├── WrongAnswers.jsx
│   │       └── Reports.jsx
│   ├── package.json
│   └── vite.config.js
```

## 数据种子 (年级 + 科目)
- 年级: 一年级~六年级(小学), 初一~初三(初中), 高一~高三(高中)
- 科目: 语文、数学、英语、物理、化学、生物、历史、地理、政治(道法)
- 小学: 语数英 + 科学/道法
- 初中: 语数英物化生史地政
- 高中: 语数英物化生史地政
