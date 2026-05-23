import { useState, useEffect, useCallback } from 'react';
import { getReportSummary, getReportDaily, getReportSubject } from '../api/client';

function BarChart({ data }) {
  if (!data || data.length === 0) return null;

  const maxVal = Math.max(...data.map((d) => d.value), 1);

  return (
    <div className="flex items-end justify-between gap-2 h-40 pt-2">
      {data.map((d, i) => {
        const pct = (d.value / maxVal) * 100;
        return (
          <div key={i} className="flex-1 flex flex-col items-center gap-1">
            <span className="text-[10px] text-gray-400 font-medium">{d.value}</span>
            <div className="w-full bg-[#3b3b52] rounded-t-md overflow-hidden" style={{ height: '120px' }}>
              <div
                className="w-full bg-gradient-to-t from-[#5865F2] to-[#7c8aff] rounded-t-md transition-all duration-500"
                style={{ height: `${Math.max(pct, 2)}%`, marginTop: `${120 - Math.max(pct, 2)}px` }}
              />
            </div>
            <span className="text-[10px] text-gray-500 text-center truncate w-full">
              {d.label}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export default function Reports() {
  const [summary, setSummary] = useState(null);
  const [daily, setDaily] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchReports = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [summaryData, dailyData, subjectData] = await Promise.all([
        getReportSummary(),
        getReportDaily({ days: 7 }),
        getReportSubject(),
      ]);
      setSummary(summaryData);
      setDaily(dailyData || []);
      setSubjects(subjectData || []);
    } catch (err) {
      setError(err.response?.data?.detail || '获取学习报告失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchReports();
  }, [fetchReports]);

  const formatMinutes = (mins) => {
    if (!mins) return '0 分钟';
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    if (h > 0) return `${h} 小时 ${m} 分钟`;
    return `${m} 分钟`;
  };

  const dailyChartData = daily.map((d) => {
    const date = new Date(d.date);
    const dayNames = ['日', '一', '二', '三', '四', '五', '六'];
    return {
      label: `周${dayNames[date.getDay()]}`,
      value: d.questions_done || 0,
      accuracy: d.accuracy || 0,
    };
  });

  const accuracyChartData = daily.map((d) => {
    const date = new Date(d.date);
    const dayNames = ['日', '一', '二', '三', '四', '五', '六'];
    return {
      label: `周${dayNames[date.getDay()]}`,
      value: Math.round((d.accuracy || 0) * 100),
    };
  });

  if (loading) {
    return (
      <div className="min-h-screen bg-[#1e1e2e] flex items-center justify-center">
        <div className="animate-spin w-8 h-8 border-4 border-[#5865F2]/30 border-t-[#5865F2] rounded-full" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#1e1e2e] p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl md:text-3xl font-bold text-white">📊 学习报告</h1>
          <p className="text-gray-400 text-sm mt-1">了解你的学习进度与成果</p>
        </div>

        {error && (
          <div className="bg-red-900/40 border border-red-700/50 text-red-300 px-4 py-3 rounded-xl mb-6">
            {error}
          </div>
        )}

        {/* Summary Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <div className="bg-[#2b2b3d] rounded-2xl p-5 shadow-lg">
            <div className="text-gray-400 text-sm mb-1">总学习时长</div>
            <div className="text-2xl font-bold text-white">
              {summary ? formatMinutes(summary.total_study_minutes) : '--'}
            </div>
          </div>
          <div className="bg-[#2b2b3d] rounded-2xl p-5 shadow-lg">
            <div className="text-gray-400 text-sm mb-1">总做题数</div>
            <div className="text-2xl font-bold text-white">
              {summary?.total_questions ?? '--'}
              <span className="text-sm text-gray-400 ml-1">题</span>
            </div>
          </div>
          <div className="bg-[#2b2b3d] rounded-2xl p-5 shadow-lg">
            <div className="text-gray-400 text-sm mb-1">正确率</div>
            <div className="text-2xl font-bold text-green-400">
              {summary?.accuracy != null
                ? `${Math.round(summary.accuracy * 100)}%`
                : '--'}
            </div>
          </div>
          <div className="bg-[#2b2b3d] rounded-2xl p-5 shadow-lg">
            <div className="text-gray-400 text-sm mb-1">连续学习</div>
            <div className="text-2xl font-bold text-[#5865F2]">
              {summary?.streak_days ?? '--'}
              <span className="text-sm text-gray-400 ml-1">天</span>
            </div>
          </div>
        </div>

        {/* Daily Trend Charts */}
        <div className="grid md:grid-cols-2 gap-6 mb-8">
          {/* Questions Done Chart */}
          <div className="bg-[#2b2b3d] rounded-2xl p-6 shadow-lg">
            <h3 className="text-white font-semibold mb-2">每日做题数</h3>
            <p className="text-gray-400 text-xs mb-4">近 7 天</p>
            {dailyChartData.length > 0 ? (
              <BarChart data={dailyChartData} />
            ) : (
              <div className="text-gray-500 text-center py-8">暂无数据</div>
            )}
          </div>

          {/* Accuracy Chart */}
          <div className="bg-[#2b2b3d] rounded-2xl p-6 shadow-lg">
            <h3 className="text-white font-semibold mb-2">每日正确率</h3>
            <p className="text-gray-400 text-xs mb-4">近 7 天</p>
            {accuracyChartData.length > 0 ? (
              <BarChart data={accuracyChartData} />
            ) : (
              <div className="text-gray-500 text-center py-8">暂无数据</div>
            )}
          </div>
        </div>

        {/* Subject Comparison */}
        <div className="bg-[#2b2b3d] rounded-2xl p-6 shadow-lg mb-6">
          <h3 className="text-white font-semibold mb-4">各科学习情况</h3>
          {subjects.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[#4a4a63]">
                    <th className="text-left py-3 px-2 text-gray-400 font-medium">科目</th>
                    <th className="text-right py-3 px-2 text-gray-400 font-medium">做题数</th>
                    <th className="text-right py-3 px-2 text-gray-400 font-medium">正确率</th>
                    <th className="text-right py-3 px-2 text-gray-400 font-medium">进度条</th>
                  </tr>
                </thead>
                <tbody>
                  {subjects.map((s, i) => (
                    <tr key={i} className="border-b border-[#3b3b52] last:border-0">
                      <td className="py-3.5 px-2 text-white font-medium">{s.subject_name}</td>
                      <td className="py-3.5 px-2 text-right text-gray-300">{s.questions_done}</td>
                      <td className="py-3.5 px-2 text-right">
                        <span
                          className={`font-semibold ${
                            (s.accuracy || 0) >= 0.8
                              ? 'text-green-400'
                              : (s.accuracy || 0) >= 0.6
                              ? 'text-yellow-400'
                              : 'text-red-400'
                          }`}
                        >
                          {Math.round((s.accuracy || 0) * 100)}%
                        </span>
                      </td>
                      <td className="py-3.5 px-2 text-right">
                        <div className="inline-block w-24 bg-[#3b3b52] rounded-full h-2">
                          <div
                            className={`h-2 rounded-full transition-all ${
                              (s.accuracy || 0) >= 0.8
                                ? 'bg-green-500'
                                : (s.accuracy || 0) >= 0.6
                                ? 'bg-yellow-500'
                                : 'bg-red-500'
                            }`}
                            style={{ width: `${Math.round((s.accuracy || 0) * 100)}%` }}
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-gray-500 text-center py-8">暂无科目数据</div>
          )}
        </div>
      </div>
    </div>
  );
}
