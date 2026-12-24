import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  Check,
  Clock3,
  FileText,
  Flame,
  Globe2,
  Layers3,
  Plus,
  Search,
  Sparkles,
  Target,
} from 'lucide-react';
import { api, getSession } from '../utils/api';

const statusLabel = {
  Published: 'Published',
  Draft: 'Draft',
  Scheduled: 'Scheduled',
  Failed: 'Failed',
};

function localDateKey(date) {
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
}

function formatDate(value, options = { month: 'short', day: 'numeric' }) {
  if (!value) return 'Recently';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Recently' : date.toLocaleDateString(undefined, options);
}

function relativeTime(value) {
  if (!value) return 'Recently';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Recently';
  const elapsed = Math.max(0, Date.now() - date.getTime());
  const minutes = Math.floor(elapsed / 60000);
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hr ago`;
  const days = Math.floor(hours / 24);
  return days === 1 ? 'Yesterday' : `${days} days ago`;
}

function ActivityChart({ articles }) {
  const days = useMemo(() => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    return Array.from({ length: 7 }, (_, index) => {
      const date = new Date(today);
      date.setDate(today.getDate() - (6 - index));
      const key = localDateKey(date);
      const entries = articles.filter((article) => {
        if (!article.created_at) return false;
        const articleDate = new Date(article.created_at);
        return !Number.isNaN(articleDate.getTime()) && localDateKey(articleDate) === key;
      });
      const published = entries.filter((article) => article.status === 'Published').length;
      const scheduled = entries.filter((article) => article.status === 'Scheduled').length;
      const drafts = entries.length - published - scheduled;
      return {
        label: date.toLocaleDateString(undefined, { weekday: 'short' }),
        dateLabel: formatDate(date, { month: 'short', day: 'numeric' }),
        published,
        scheduled,
        drafts,
        total: entries.length,
      };
    });
  }, [articles]);

  const maxCount = Math.max(1, ...days.map((day) => day.total));
  const hasActivity = days.some((day) => day.total > 0);

  return (
    <div className="dash-chart-wrap">
      <div className="dash-chart">
        <div className="dash-chart-guides" aria-hidden="true">
          <span />
          <span />
          <span />
          <span />
        </div>
        {days.map((day) => (
          <div className="dash-chart-column" key={day.dateLabel} title={`${day.dateLabel}: ${day.total} ${day.total === 1 ? 'article' : 'articles'}`}>
            <div className="dash-bar-track">
              {day.total > 0 && (
                <div className="dash-bar-stack" style={{ height: `${Math.max(9, (day.total / maxCount) * 100)}%` }}>
                  {day.drafts > 0 && <span className="dash-bar-draft" style={{ flex: day.drafts }} />}
                  {day.scheduled > 0 && <span className="dash-bar-scheduled" style={{ flex: day.scheduled }} />}
                  {day.published > 0 && <span className="dash-bar-published" style={{ flex: day.published }} />}
                </div>
              )}
              <span className="dash-bar-total">{day.total || ''}</span>
            </div>
            <span className="dash-chart-day">{day.label}</span>
          </div>
        ))}
      </div>
      {!hasActivity && <p className="dash-chart-empty">Your article activity will appear here as you build your content library.</p>}
    </div>
  );
}

export default function Dashboard() {
  const [analytics, setAnalytics] = useState(null);
  const [articles, setArticles] = useState([]);
  const [keywords, setKeywords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [analyticsData, articleData, keywordData] = await Promise.all([
        api('/analytics'),
        api('/articles'),
        api('/keywords'),
      ]);
      setAnalytics(analyticsData);
      setArticles(Array.isArray(articleData) ? articleData : []);
      setKeywords(Array.isArray(keywordData) ? keywordData : []);
    } catch (loadError) {
      setError(loadError.message || 'Dashboard data could not be loaded.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const user = getSession()?.user;
  const firstName = user?.name?.trim().split(/\s+/)[0] || 'there';
  const published = analytics?.published || 0;
  const drafts = analytics?.drafts || 0;
  const scheduled = analytics?.scheduled || 0;
  const failed = analytics?.failed || 0;
  const articleTotal = analytics?.total_blogs || 0;
  const latestArticles = articles.slice(0, 5);
  const latestKeywords = [...keywords].sort((a, b) => {
    const dateA = new Date(a.created_at || 0).getTime();
    const dateB = new Date(b.created_at || 0).getTime();
    return dateB - dateA;
  }).slice(0, 6);
  const latestAgentRun = analytics?.recent_agent_logs?.[0];
  const today = new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' });

  const metrics = [
    {
      label: 'Total articles',
      value: articleTotal,
      detail: `${drafts} ${drafts === 1 ? 'draft' : 'drafts'} in your workspace`,
      icon: FileText,
      tone: 'violet',
    },
    {
      label: 'Published',
      value: published,
      detail: 'Live content in your library',
      icon: Globe2,
      tone: 'green',
    },
    {
      label: 'In progress',
      value: drafts + scheduled,
      detail: `${drafts} drafts · ${scheduled} scheduled`,
      icon: Layers3,
      tone: 'amber',
    },
    {
      label: 'Keywords tracked',
      value: analytics?.keywords || 0,
      detail: 'Ideas collected from your sites',
      icon: Target,
      tone: 'blue',
    },
  ];

  return (
    <section className="page dashboard-page">
      <header className="dash-header">
        <div>
          <div className="dash-date"><span className="dash-live-dot" />{today}</div>
          <p className="eyebrow">Your content command center</p>
          <h1>Good to see you, {firstName}<span className="dash-title-period">.</span></h1>
          <p className="dash-subtitle">A clear view of your content pipeline, publishing activity, and SEO opportunities.</p>
        </div>
        <div className="dash-header-actions">
          <Link className="dash-secondary-action" to="/keyword-hunter"><Search size={16} />Find keywords</Link>
          <Link className="dash-primary-action" to="/new-article"><Plus size={17} />Create article</Link>
        </div>
      </header>

      {error && (
        <div className="dash-error" role="alert">
          <span>{error}</span>
          <button type="button" onClick={loadDashboard}>Try again</button>
        </div>
      )}

      <div className="dash-metrics" aria-busy={loading}>
        {metrics.map(({ label, value, detail, icon: Icon, tone }, index) => (
          <article className={`dash-metric dash-metric-${tone}`} key={label}>
            <div className="dash-metric-top">
              <span className="dash-metric-icon"><Icon size={18} strokeWidth={2.1} /></span>
              {index === 0 && articleTotal > 0 && <span className="dash-metric-tag"><Activity size={12} />Workspace</span>}
            </div>
            <span className="dash-metric-label">{label}</span>
            <div className="dash-metric-number">{loading ? <span className="dash-skeleton dash-number-skeleton" /> : value}</div>
            <span className="dash-metric-detail">{detail}</span>
          </article>
        ))}
      </div>

      <div className="dash-overview-grid">
        <section className="dash-panel dash-activity-panel">
          <div className="dash-panel-heading">
            <div>
              <p className="dash-kicker"><Activity size={14} /> Content output</p>
              <h2>Publishing activity</h2>
              <p className="dash-panel-description">Articles created over the last seven days</p>
            </div>
            <Link className="dash-icon-link" to="/analytics" aria-label="View analytics"><ArrowUpRight size={18} /></Link>
          </div>
          <div className="dash-activity-summary">
            <strong>{articleTotal}</strong>
            <span>articles in your workspace</span>
          </div>
          {loading ? (
            <div className="dash-chart-loading"><span /><span /><span /><span /><span /><span /><span /></div>
          ) : (
            <ActivityChart articles={articles} />
          )}
          <div className="dash-chart-legend">
            <span><i className="legend-published" />Published</span>
            <span><i className="legend-draft" />Drafts</span>
            <span><i className="legend-scheduled" />Scheduled</span>
          </div>
        </section>

        <section className="dash-panel dash-pipeline-panel">
          <div className="dash-panel-heading">
            <div>
              <p className="dash-kicker"><Layers3 size={14} /> Pipeline</p>
              <h2>Content at a glance</h2>
              <p className="dash-panel-description">Where your articles stand right now</p>
            </div>
            <Link className="dash-text-link" to="/blogs">View library <ArrowRight size={14} /></Link>
          </div>
          <div className="dash-pipeline-total"><strong>{articleTotal}</strong><span>total articles</span></div>
          <div className="dash-pipeline-track" aria-label={`${published} published, ${drafts} drafts, ${scheduled} scheduled, ${failed} failed`}>
            {articleTotal > 0 ? (
              <>
                {published > 0 && <span className="pipeline-published" style={{ flex: published }} />}
                {drafts > 0 && <span className="pipeline-draft" style={{ flex: drafts }} />}
                {scheduled > 0 && <span className="pipeline-scheduled" style={{ flex: scheduled }} />}
                {failed > 0 && <span className="pipeline-failed" style={{ flex: failed }} />}
              </>
            ) : <span className="pipeline-empty" />}
          </div>
          <div className="dash-pipeline-list">
            <div><span className="dash-pipeline-name"><i className="pipeline-dot dot-published" />Published</span><strong>{loading ? '—' : published}</strong></div>
            <div><span className="dash-pipeline-name"><i className="pipeline-dot dot-draft" />Drafts to review</span><strong>{loading ? '—' : drafts}</strong></div>
            <div><span className="dash-pipeline-name"><i className="pipeline-dot dot-scheduled" />Scheduled</span><strong>{loading ? '—' : scheduled}</strong></div>
            {failed > 0 && <div><span className="dash-pipeline-name"><i className="pipeline-dot dot-failed" />Failed</span><strong>{failed}</strong></div>}
          </div>
          <div className="dash-pipeline-footnote"><Check size={14} />Counts are based on your current article statuses</div>
        </section>
      </div>

      <div className="dash-content-grid">
        <section className="dash-panel dash-articles-panel">
          <div className="dash-panel-heading">
            <div>
              <p className="dash-kicker"><BookOpen size={14} /> Your library</p>
              <h2>Recent articles</h2>
              <p className="dash-panel-description">Pick up where you left off</p>
            </div>
            <Link className="dash-text-link" to="/blogs">All articles <ArrowRight size={14} /></Link>
          </div>
          {loading ? (
            <div className="dash-loading-rows" aria-label="Loading articles"><span /><span /><span /></div>
          ) : latestArticles.length ? (
            <div className="dash-article-list">
              {latestArticles.map((article) => (
                <Link className="dash-article-row" key={article.id} to={`/review-article/${article.id}`}>
                  <span className={`dash-article-icon dash-article-${(article.status || 'draft').toLowerCase()}`}>
                    <FileText size={17} />
                  </span>
                  <span className="dash-article-copy">
                    <strong>{article.title || article.keyword || 'Untitled article'}</strong>
                    <small>{article.keyword || 'No primary keyword'}<span className="dash-meta-divider">·</span>{formatDate(article.updated_at || article.created_at)}</small>
                  </span>
                  <span className={`dash-status dash-status-${(article.status || 'draft').toLowerCase()}`}>
                    <i />{statusLabel[article.status] || article.status || 'Draft'}
                  </span>
                  <ArrowRight className="dash-row-arrow" size={16} />
                </Link>
              ))}
            </div>
          ) : (
            <div className="dash-empty-state">
              <span className="dash-empty-icon"><FileText size={21} /></span>
              <strong>Your article workspace is ready</strong>
              <p>Turn a promising keyword into your first SEO-ready article.</p>
              <Link className="dash-inline-link" to="/new-article">Create your first article <ArrowRight size={14} /></Link>
            </div>
          )}
        </section>

        <section className="dash-panel dash-keywords-panel">
          <div className="dash-panel-heading">
            <div>
              <p className="dash-kicker"><Flame size={14} /> Search insights</p>
              <h2>Keyword opportunities</h2>
              <p className="dash-panel-description">Recently captured ideas</p>
            </div>
            <Link className="dash-icon-link" to="/keyword-hunter" aria-label="Explore keywords"><ArrowUpRight size={18} /></Link>
          </div>
          {loading ? (
            <div className="dash-loading-rows" aria-label="Loading keywords"><span /><span /><span /></div>
          ) : latestKeywords.length ? (
            <div className="dash-keyword-list">
              {latestKeywords.map((keyword, index) => (
                <div className="dash-keyword-row" key={keyword.id}>
                  <span className="dash-keyword-rank">{String(index + 1).padStart(2, '0')}</span>
                  <span className="dash-keyword-copy">
                    <strong>{keyword.keyword}</strong>
                    <small>{keyword.intent || 'Search opportunity'}</small>
                  </span>
                  {keyword.trend_score != null && (
                    <span className="dash-keyword-score" title="Model-estimated trend score"><Sparkles size={12} />{keyword.trend_score}</span>
                  )}
                </div>
              ))}
              <Link className="dash-keyword-more" to="/keyword-hunter">Explore keyword research <ArrowRight size={14} /></Link>
            </div>
          ) : (
            <div className="dash-empty-state dash-keyword-empty">
              <span className="dash-empty-icon"><Target size={21} /></span>
              <strong>Find your next topic</strong>
              <p>Analyze a website to discover relevant keyword ideas.</p>
              <Link className="dash-inline-link" to="/keyword-hunter">Open Keyword Hunter <ArrowRight size={14} /></Link>
            </div>
          )}
        </section>
      </div>

      <section className="dash-bottom-strip">
        <div className="dash-bottom-icon"><Sparkles size={17} /></div>
        <div className="dash-bottom-copy">
          <strong>{latestAgentRun ? 'Your content agents are ready' : 'A smarter content workflow starts here'}</strong>
          <span>{latestAgentRun ? `${latestAgentRun.agent_name} · ${relativeTime(latestAgentRun.created_at)}` : 'Research, plan, write, and optimize in one connected workspace.'}</span>
        </div>
        <Link to="/analytics" className="dash-bottom-link">View activity <BarChart3 size={16} /></Link>
        <Link to="/new-article" className="dash-bottom-cta"><Clock3 size={15} />Start a workflow</Link>
      </section>
    </section>
  );
}
