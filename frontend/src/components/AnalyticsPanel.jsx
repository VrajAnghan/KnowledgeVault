// frontend/src/components/AnalyticsPanel.jsx
import { useState, useEffect } from 'react';
import { getAnalytics } from '../api/client';

function StatCard({ value, label, icon, delay = 0 }) {
  return (
    <div className="glass-card rounded-2xl p-6 text-center animate-fade-in-scale"
      style={{ animationDelay: `${delay}s` }}>
      <div className="text-2xl mb-3">{icon}</div>
      <div className="text-3xl font-bold gradient-text mb-1">{value}</div>
      <div className="text-[10px] text-olive-500 uppercase tracking-[0.1em] font-semibold">{label}</div>
    </div>
  );
}

export default function AnalyticsPanel() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalytics().then(setStats).catch(() => setStats(null)).finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="max-w-[850px] mx-auto px-6 py-8 relative overflow-hidden">
        {/* Header Skeleton */}
        <div className="flex flex-col items-center mb-8 relative">
          <div className="w-14 h-14 rounded-2xl mb-4 bg-olive-900/40 border border-olive-850 relative overflow-hidden flex items-center justify-center">
            <div className="absolute inset-0 animate-shimmer" />
          </div>
          <div className="w-40 h-6 bg-olive-800/40 rounded-full mb-2 relative overflow-hidden">
            <div className="absolute inset-0 animate-shimmer" />
          </div>
          <div className="w-60 h-4 bg-olive-900/40 rounded-full relative overflow-hidden">
            <div className="absolute inset-0 animate-shimmer" />
          </div>
        </div>

        {/* 3 Metrics Cards Skeleton */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          {[1, 2, 3].map((i) => (
            <div key={i} className="glass-card rounded-2xl p-6 flex flex-col items-center gap-3 relative overflow-hidden bg-olive-900/10">
              <div className="absolute inset-0 animate-shimmer" />
              <div className="w-8 h-8 rounded-full bg-olive-800/30" />
              <div className="w-16 h-8 bg-olive-800/50 rounded-lg" />
              <div className="w-20 h-3.5 bg-olive-900/40 rounded-full" />
            </div>
          ))}
        </div>

        {/* Feature list Skeleton */}
        <div className="glass-card rounded-2xl p-6 mb-6 relative overflow-hidden bg-olive-900/10">
          <div className="absolute inset-0 animate-shimmer" />
          <div className="w-32 h-3.5 bg-olive-800/40 rounded-full mb-6" />
          <div className="space-y-5">
            {[1, 2, 3].map((i) => (
              <div key={i} className="space-y-2">
                <div className="flex justify-between">
                  <div className="w-24 h-4 bg-olive-800/30 rounded-full" />
                  <div className="w-12 h-3.5 bg-olive-900/30 rounded-full" />
                </div>
                <div className="w-full h-2 bg-olive-800/20 rounded-full" />
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }
  if (!stats) return <div className="text-center py-20 text-olive-400">Unable to load analytics</div>;

  return (
    <div className="max-w-[850px] mx-auto px-6 py-8 animate-fade-in">
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{ background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))', border: '1px solid rgba(107,142,35,0.15)' }}>
          <span className="text-2xl">📊</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Analytics</h2>
        <p className="text-olive-400 text-sm">Insights into your vault usage</p>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-8">
        <StatCard value={stats.total_queries} label="Total Queries" icon="💬" delay={0} />
        <StatCard value={`${stats.avg_response_s}s`} label="Avg Response" icon="⚡" delay={0.1} />
        <StatCard value={`${stats.context_hit_rate}%`} label="Hit Rate" icon="🎯" delay={0.2} />
      </div>

      {Object.keys(stats.tab_distribution || {}).length > 0 && (
        <div className="glass-card rounded-2xl p-6 mb-6">
          <h3 className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-5">Usage by Feature</h3>
          <div className="space-y-4">
            {Object.entries(stats.tab_distribution).map(([tab, count]) => {
              const pct = stats.total_queries > 0 ? Math.round((count / stats.total_queries) * 100) : 0;
              return (
                <div key={tab}>
                  <div className="flex items-center justify-between text-sm mb-2">
                    <span className="text-olive-200 capitalize font-medium">{tab}</span>
                    <span className="text-olive-400 text-xs">{count} ({pct}%)</span>
                  </div>
                  <div className="w-full h-2 bg-olive-800/50 rounded-full overflow-hidden">
                    <div className="h-full rounded-full transition-all duration-1000"
                      style={{ width: `${pct}%`, background: 'linear-gradient(90deg, #556B2F, #6B8E23, #8DB436)' }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {stats.top_questions?.length > 0 && (
        <div className="glass-card rounded-2xl p-6">
          <h3 className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-5">Top Questions</h3>
          <div className="space-y-1">
            {stats.top_questions.slice(0, 8).map((q, i) => (
              <div key={i} className="flex items-center justify-between py-2.5 px-3 rounded-lg hover:bg-olive-800/30 transition-colors">
                <div className="flex items-center gap-3 min-w-0">
                  <span className="text-[10px] text-olive-500 font-mono w-4">{i + 1}.</span>
                  <span className="text-sm text-olive-200 truncate">{q.question}</span>
                </div>
                <span className="text-xs font-bold text-olive-accent shrink-0 ml-4">{q.count}×</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
