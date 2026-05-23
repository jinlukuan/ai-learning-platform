import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { generateExam, gradeExam } from '../api/client';

const QUESTION_TYPES = [
  { value: 'choice', label: '选择题' },
  { value: 'fill', label: '填空题' },
  { value: 'essay', label: '简答题' },
];

const COUNT_OPTIONS = [3, 5, 10, 15, 20];

export default function Exam() {
  const { gradeSubjectId } = useParams();
  const [selectedTypes, setSelectedTypes] = useState(['choice']);
  const [questionCount, setQuestionCount] = useState(5);
  const [questions, setQuestions] = useState(null);
  const [answers, setAnswers] = useState({});
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [grading, setGrading] = useState(false);
  const [error, setError] = useState('');

  const toggleType = (type) => {
    setSelectedTypes((prev) =>
      prev.includes(type) ? prev.filter((t) => t !== type) : [...prev, type]
    );
  };

  const handleGenerate = async () => {
    if (selectedTypes.length === 0) {
      setError('请至少选择一种题型');
      return;
    }
    setError('');
    setLoading(true);
    setResults(null);
    setAnswers({});
    try {
      const data = await generateExam({
        grade_subject_id: parseInt(gradeSubjectId),
        count: questionCount,
        types: selectedTypes,
      });
      setQuestions(data);
    } catch (err) {
      setError(err.response?.data?.detail || '生成题目失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = (qId, value) => {
    setAnswers((prev) => ({ ...prev, [qId]: value }));
  };

  const handleGrade = async () => {
    if (!questions) return;
    const unanswered = questions.filter((q) => !answers[q.id]);
    if (unanswered.length > 0) {
      setError(`还有 ${unanswered.length} 道题未作答`);
      return;
    }
    setError('');
    setGrading(true);
    try {
      const answerList = Object.entries(answers).map(([question_id, user_answer]) => ({
        question_id: parseInt(question_id),
        user_answer,
      }));
      const data = await gradeExam({ answers: answerList });
      setResults(data.results);
    } catch (err) {
      setError(err.response?.data?.detail || '批改失败，请重试');
    } finally {
      setGrading(false);
    }
  };

  const resetExam = () => {
    setQuestions(null);
    setResults(null);
    setAnswers({});
    setError('');
  };

  const typeLabel = (type) =>
    QUESTION_TYPES.find((t) => t.value === type)?.label || type;

  return (
    <div className="min-h-screen bg-[#1e1e2e] p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-white">📝 出题做题</h1>
            <p className="text-gray-400 text-sm mt-1">AI 智能组卷，即时批改</p>
          </div>
          {questions && (
            <button
              onClick={resetExam}
              className="bg-[#3b3b52] hover:bg-[#4a4a63] text-gray-300 px-4 py-2 rounded-xl transition cursor-pointer"
            >
              重新出题
            </button>
          )}
        </div>

        {error && (
          <div className="bg-red-900/40 border border-red-700/50 text-red-300 px-4 py-3 rounded-xl mb-6">
            {error}
          </div>
        )}

        {/* Config & Generate (shown when no questions loaded) */}
        {!questions && (
          <div className="bg-[#2b2b3d] rounded-2xl p-6 md:p-8 shadow-lg mb-6">
            <h2 className="text-lg font-semibold text-white mb-6">考试配置</h2>

            <div className="mb-6">
              <label className="block text-gray-300 text-sm font-medium mb-3">题型选择</label>
              <div className="flex flex-wrap gap-3">
                {QUESTION_TYPES.map((type) => (
                  <button
                    key={type.value}
                    onClick={() => toggleType(type.value)}
                    className={`px-5 py-2.5 rounded-xl text-sm font-medium transition cursor-pointer ${
                      selectedTypes.includes(type.value)
                        ? 'bg-[#5865F2] text-white shadow-md'
                        : 'bg-[#3b3b52] text-gray-400 hover:bg-[#4a4a63]'
                    }`}
                  >
                    {type.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="mb-8">
              <label className="block text-gray-300 text-sm font-medium mb-3">题目数量</label>
              <div className="flex flex-wrap gap-3">
                {COUNT_OPTIONS.map((count) => (
                  <button
                    key={count}
                    onClick={() => setQuestionCount(count)}
                    className={`w-12 h-12 rounded-xl text-sm font-semibold transition cursor-pointer ${
                      questionCount === count
                        ? 'bg-[#5865F2] text-white shadow-md'
                        : 'bg-[#3b3b52] text-gray-400 hover:bg-[#4a4a63]'
                    }`}
                  >
                    {count}
                  </button>
                ))}
              </div>
            </div>

            <button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full bg-[#5865F2] hover:bg-[#4752c4] disabled:bg-[#3b3b52] disabled:text-gray-500 text-white font-semibold py-3.5 rounded-xl transition cursor-pointer disabled:cursor-not-allowed"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="animate-spin inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full" />
                  生成中...
                </span>
              ) : (
                '✨ 生成题目'
              )}
            </button>
          </div>
        )}

        {/* Questions List */}
        {questions && !results && (
          <>
            <div className="space-y-4 mb-6">
              {questions.map((q, idx) => (
                <div key={q.id} className="bg-[#2b2b3d] rounded-2xl p-6 shadow-lg">
                  <div className="flex items-start gap-3 mb-4">
                    <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-[#5865F2] text-white text-sm font-bold shrink-0">
                      {idx + 1}
                    </span>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs px-2 py-0.5 rounded-full bg-[#3b3b52] text-gray-400">
                          {typeLabel(q.type)}
                        </span>
                      </div>
                      <p className="text-gray-100 text-base leading-relaxed whitespace-pre-wrap">
                        {q.question}
                      </p>
                    </div>
                  </div>

                  {/* Choice options */}
                  {q.type === 'choice' && q.options && (
                    <div className="ml-11 space-y-2">
                      {q.options.map((opt, oi) => (
                        <label
                          key={oi}
                          className={`flex items-center gap-3 p-3 rounded-xl cursor-pointer transition ${
                            answers[q.id] === String.fromCharCode(65 + oi)
                              ? 'bg-[#5865F2]/20 border border-[#5865F2]/50'
                              : 'bg-[#3b3b52] hover:bg-[#4a4a63] border border-transparent'
                          }`}
                        >
                          <input
                            type="radio"
                            name={`q-${q.id}`}
                            value={String.fromCharCode(65 + oi)}
                            checked={answers[q.id] === String.fromCharCode(65 + oi)}
                            onChange={() => handleAnswer(q.id, String.fromCharCode(65 + oi))}
                            className="sr-only"
                          />
                          <span
                            className={`w-7 h-7 rounded-full flex items-center justify-center text-sm font-medium ${
                              answers[q.id] === String.fromCharCode(65 + oi)
                                ? 'bg-[#5865F2] text-white'
                                : 'bg-[#2b2b3d] text-gray-400'
                            }`}
                          >
                            {String.fromCharCode(65 + oi)}
                          </span>
                          <span className="text-gray-200">{opt}</span>
                        </label>
                      ))}
                    </div>
                  )}

                  {/* Fill input */}
                  {q.type === 'fill' && (
                    <div className="ml-11">
                      <input
                        type="text"
                        value={answers[q.id] || ''}
                        onChange={(e) => handleAnswer(q.id, e.target.value)}
                        placeholder="请输入答案..."
                        className="w-full bg-[#3b3b52] border border-[#4a4a63] rounded-xl px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:border-[#5865F2] transition"
                      />
                    </div>
                  )}

                  {/* Essay textarea */}
                  {q.type === 'essay' && (
                    <div className="ml-11">
                      <textarea
                        value={answers[q.id] || ''}
                        onChange={(e) => handleAnswer(q.id, e.target.value)}
                        placeholder="请输入你的回答..."
                        rows={4}
                        className="w-full bg-[#3b3b52] border border-[#4a4a63] rounded-xl px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:border-[#5865F2] transition resize-y"
                      />
                    </div>
                  )}
                </div>
              ))}
            </div>

            <button
              onClick={handleGrade}
              disabled={grading}
              className="w-full bg-green-600 hover:bg-green-700 disabled:bg-[#3b3b52] disabled:text-gray-500 text-white font-semibold py-3.5 rounded-xl transition cursor-pointer disabled:cursor-not-allowed"
            >
              {grading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="animate-spin inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full" />
                  批改中...
                </span>
              ) : (
                '📊 提交批改'
              )}
            </button>
          </>
        )}

        {/* Results */}
        {results && (
          <div className="space-y-6">
            {/* Score Summary */}
            <div className="bg-[#2b2b3d] rounded-2xl p-6 md:p-8 shadow-lg text-center">
              <h2 className="text-lg font-semibold text-white mb-4">批改结果</h2>
              <div className="flex items-center justify-center gap-8 md:gap-12">
                <div>
                  <div className="text-3xl font-bold text-white">
                    {results.filter((r) => r.correct).length}
                    <span className="text-gray-400 text-lg">/{results.length}</span>
                  </div>
                  <div className="text-gray-400 text-sm mt-1">正确题数</div>
                </div>
                <div className="w-px h-12 bg-[#4a4a63]" />
                <div>
                  <div className="text-3xl font-bold text-green-400">
                    {Math.round((results.filter((r) => r.correct).length / results.length) * 100)}%
                  </div>
                  <div className="text-gray-400 text-sm mt-1">正确率</div>
                </div>
                <div className="w-px h-12 bg-[#4a4a63]" />
                <div>
                  <div className="text-3xl font-bold text-[#5865F2]">
                    {results.reduce((s, r) => s + (r.score || 0), 0)}
                    <span className="text-gray-400 text-lg">分</span>
                  </div>
                  <div className="text-gray-400 text-sm mt-1">总分</div>
                </div>
              </div>
            </div>

            {/* Per-question Results */}
            <div className="space-y-4">
              {results.map((r, idx) => (
                <div
                  key={r.question_id}
                  className={`bg-[#2b2b3d] rounded-2xl p-6 shadow-lg border-l-4 ${
                    r.correct ? 'border-green-500' : 'border-red-500'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <span
                      className={`inline-flex items-center justify-center w-8 h-8 rounded-full text-sm font-bold shrink-0 ${
                        r.correct ? 'bg-green-600' : 'bg-red-600'
                      }`}
                    >
                      {r.correct ? '✅' : '❌'}
                    </span>
                    <div className="flex-1">
                      <p className="text-gray-100 text-base leading-relaxed whitespace-pre-wrap mb-3">
                        {questions?.find((q) => q.id === r.question_id)?.question || `题目 #${r.question_id}`}
                      </p>

                      <div className="space-y-2 text-sm">
                        {!r.correct && (
                          <div className="flex items-start gap-2">
                            <span className="text-red-400 font-medium shrink-0">你的答案：</span>
                            <span className="text-red-300">{r.user_answer || '(未作答)'}</span>
                          </div>
                        )}
                        <div className="flex items-start gap-2">
                          <span className="text-green-400 font-medium shrink-0">正确答案：</span>
                          <span className="text-green-300">{r.correct_answer}</span>
                        </div>
                        {r.explanation && (
                          <div className="flex items-start gap-2 mt-2">
                            <span className="text-blue-400 font-medium shrink-0">解析：</span>
                            <span className="text-gray-300">{r.explanation}</span>
                          </div>
                        )}
                        {r.feedback && (
                          <div className="flex items-start gap-2 mt-2">
                            <span className="text-yellow-400 font-medium shrink-0">评语：</span>
                            <span className="text-yellow-300">{r.feedback}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <button
              onClick={resetExam}
              className="w-full bg-[#5865F2] hover:bg-[#4752c4] text-white font-semibold py-3.5 rounded-xl transition cursor-pointer"
            >
              🔄 再做一次
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
