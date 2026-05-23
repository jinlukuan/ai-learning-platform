import { useState, useEffect, useCallback } from 'react';
import { getWrongAnswers, deleteWrongAnswer } from '../api/client';

export default function WrongAnswers() {
  const [wrongAnswers, setWrongAnswers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchWrongAnswers = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getWrongAnswers();
      setWrongAnswers(data);
    } catch (err) {
      setError(err.response?.data?.detail || '获取错题失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchWrongAnswers();
  }, [fetchWrongAnswers]);

  const handleDelete = async (id) => {
    try {
      await deleteWrongAnswer(id);
      setWrongAnswers((prev) => prev.filter((wa) => wa.id !== id));
    } catch (err) {
      setError(err.response?.data?.detail || '删除失败');
    }
  };

  return (
    <div className="min-h-screen bg-[#1e1e2e] p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-white">📖 错题本</h1>
            <p className="text-gray-400 text-sm mt-1">温故而知新，从错误中学习</p>
          </div>
          <div className="bg-[#2b2b3d] px-5 py-2.5 rounded-xl">
            <span className="text-gray-400 text-sm">共 </span>
            <span className="text-white font-bold text-lg">{wrongAnswers.length}</span>
            <span className="text-gray-400 text-sm"> 题</span>
          </div>
        </div>

        {error && (
          <div className="bg-red-900/40 border border-red-700/50 text-red-300 px-4 py-3 rounded-xl mb-6">
            {error}
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center py-20">
            <div className="animate-spin w-8 h-8 border-4 border-[#5865F2]/30 border-t-[#5865F2] rounded-full" />
          </div>
        )}

        {/* Empty State */}
        {!loading && wrongAnswers.length === 0 && (
          <div className="bg-[#2b2b3d] rounded-2xl p-12 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h3 className="text-xl font-semibold text-white mb-2">暂无错题</h3>
            <p className="text-gray-400">继续加油，继续保持！</p>
          </div>
        )}

        {/* Wrong Answers List */}
        {!loading && wrongAnswers.length > 0 && (
          <div className="space-y-4">
            {wrongAnswers.map((wa, idx) => (
              <div key={wa.id} className="bg-[#2b2b3d] rounded-2xl p-6 shadow-lg border-l-4 border-red-500/60">
                <div className="flex items-start gap-3">
                  <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-red-600/80 text-white text-sm font-bold shrink-0">
                    {idx + 1}
                  </span>
                  <div className="flex-1 min-w-0">
                    {/* Question */}
                    <p className="text-gray-100 text-base leading-relaxed whitespace-pre-wrap mb-4">
                      {wa.question}
                    </p>

                    {/* Answers */}
                    <div className="space-y-2 text-sm">
                      <div className="flex items-start gap-2">
                        <span className="text-red-400 font-medium shrink-0">你的答案：</span>
                        <span className="text-red-300 bg-red-900/30 px-2 py-0.5 rounded">{wa.user_answer || '(未作答)'}</span>
                      </div>
                      <div className="flex items-start gap-2">
                        <span className="text-green-400 font-medium shrink-0">正确答案：</span>
                        <span className="text-green-300 bg-green-900/30 px-2 py-0.5 rounded">{wa.correct_answer}</span>
                      </div>
                      {wa.explanation && (
                        <div className="flex items-start gap-2 mt-3 pt-3 border-t border-[#4a4a63]">
                          <span className="text-blue-400 font-medium shrink-0">解析：</span>
                          <span className="text-gray-300 leading-relaxed">{wa.explanation}</span>
                        </div>
                      )}
                    </div>

                    {/* Delete Button */}
                    <div className="mt-4 flex justify-end">
                      <button
                        onClick={() => handleDelete(wa.id)}
                        className="text-red-400 hover:text-red-300 hover:bg-red-900/30 px-3 py-1.5 rounded-lg text-sm transition cursor-pointer"
                      >
                        🗑️ 删除
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
