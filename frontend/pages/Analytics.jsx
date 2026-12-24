import { useEffect, useState } from 'react';
import { Activity, ArrowRight, BarChart3, CheckCircle2, Clock3, FileText, RefreshCw, Sparkles, TriangleAlert, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';
import { api } from '../utils/api';

function formatTimestamp(value) {
  if (!value) return 'Recent';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Recent' : date.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

function statusTone(value = '') {
  const normalized = value.toLowerCase();
  if (normalized === 'success' || normalized === 'completed' || normalized === 'published') return 'success';
  if (normalized === 'failed' || normalized === 'error') return 'failed';
  return 'pending';
}

export default function Analytics() {
  const [data, setData] = useState(null);
  const [logs, setLogs] = useState([]);
  const [agentLogs, setAgentLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadAnalytics() {
    setLoading(true);
    setError('');
    try {
      const [analytics, logRows, agentLogRows] = await Promise.all([api('/analytics'), api('/logs'), api('/logs/agents')]);
      setData(analytics);
      setLogs(Array.isArray(logRows) ? logRows : []);
      setAgentLogs(Array.isArray(agentLogRows) ? agentLogRows : []);
    } catch (loadError) {
      setError(loadError.message || 'Analytics could not be loaded.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadAnalytics(); }, []);

  const stats = [
    { label: 'Published', value: data?.published || 0, icon: CheckCircle2, tone: 'green', note: 'Articles live in your library' },
    { label: 'Drafts', value: data?.drafts || 0, icon: FileText, tone: 'violet', note: 'Waiting for your review' },
    { label: 'Scheduled', value: data?.scheduled || 0, icon: Clock3, tone: 'amber', note: 'Planned publishing' },
    { label: 'Failed', value: data?.failed || 0, icon: XCircle, tone: 'red', note: 'Needs attention' },
  ];
  const maxDuration = Math.max(1, ...agentLogs.map((log) => Number(log.execution_time_ms) || 0));

  return (
    <section className="page workspace-page analytics-page">
      <header className="workspace-page-heading">
        <div>
          <p className="eyebrow">Performance & operations</p>
          <h1>Analytics & activity</h1>
          <p>See how your editorial pipeline is moving and what your agents have been working on.</p>
        </div>
        <button className="workspace-secondary-button" type="button" onClick={loadAnalytics} disabled={loading}><RefreshCw className={loading ? 'article-spinning' : ''} size={15} />Refresh data</button>
      </header>

      {error && <div className="workspace-alert" role="alert"><TriangleAlert size={16} />{error}<button type="button" onClick={loadAnalytics}>Try again</button></div>}

      <div className="analytics-overview">
        <div className="analytics-overview-copy"><span className="analytics-overview-icon"><BarChart3 size={19} /></span><div><span className="workspace-overline">Workspace overview</span><h2>Your content, in motion.</h2><p>A live snapshot of the article statuses and workflow activity recorded for your account.</p></div></div>
        <div className="analytics-total"><strong>{loading ? '—' : data?.total_blogs || 0}</strong><span>Total articles</span></div>
      </div>

      <div className="analytics-stat-grid">
        {stats.map(({ label, value, icon: Icon, tone, note }) => (
          <article className={`analytics-stat-card analytics-${tone}`} key={label}>
            <span className="analytics-stat-icon"><Icon size={18} /></span>
            <span className="analytics-stat-label">{label}</span>
            <strong>{loading ? '—' : value}</strong>
            <small>{note}</small>
          </article>
        ))}
      </div>

      <div className="analytics-content-grid">
        <section className="analytics-panel agent-activity-panel">
          <div className="analytics-panel-heading"><div><p className="workspace-overline"><Activity size={12} /> Agent observability</p><h2>Agent execution</h2><p>Recent work completed by your content workflow.</p></div><span className="analytics-record-count">{agentLogs.length} runs</span></div>
          {loading ? <div className="analytics-loading">{[0, 1, 2, 3].map((item) => <span key={item} />)}</div> : agentLogs.length ? (
            <div className="agent-run-list">
              {agentLogs.slice(0, 8).map((log) => (
                <article className="agent-run-row" key={log.id}>
                  <span className={`agent-run-icon agent-run-${statusTone(log.status)}`}><Sparkles size={16} /></span>
                  <div className="agent-run-copy"><div><strong>{log.agent_name}</strong><span className={`analytics-status analytics-status-${statusTone(log.status)}`}><i />{log.status}</span></div><p>{log.task}</p><small>{formatTimestamp(log.created_at)}{log.execution_time_ms != null && ` · ${log.execution_time_ms} ms`}</small></div>
                  <div className="agent-run-meter" aria-label={`${log.execution_time_ms || 0} milliseconds`}><span style={{ width: `${Math.max(6, (Number(log.execution_time_ms) / maxDuration) * 100)}%` }} /></div>
                </article>
              ))}
            </div>
          ) : (
            <div className="analytics-empty"><span><Sparkles size={19} /></span><strong>No agent activity yet</strong><p>Generate your first article to see research, writing, and optimization steps here.</p><Link to="/new-article">Start an article workflow <ArrowRight size={14} /></Link></div>
          )}
        </section>

        <section className="analytics-panel workflow-panel-page">
          <div className="analytics-panel-heading"><div><p className="workspace-overline"><Clock3 size={12} /> Account history</p><h2>Workflow log</h2><p>Recent actions recorded in this workspace.</p></div><span className="analytics-record-count">{logs.length} events</span></div>
          {loading ? <div className="analytics-loading">{[0, 1, 2, 3].map((item) => <span key={item} />)}</div> : logs.length ? (
            <div className="workflow-event-list">
              {logs.slice(0, 10).map((log) => (
                <article className="workflow-event" key={log.id}>
                  <span className={`workflow-event-dot event-${statusTone(log.status)}`} />
                  <div><strong>{log.action}</strong><p>{log.detail || 'Workspace activity'}</p><small>{formatTimestamp(log.timestamp)}</small></div>
                  <span className={`analytics-status analytics-status-${statusTone(log.status)}`}><i />{log.status}</span>
                </article>
              ))}
            </div>
          ) : (
            <div className="analytics-empty"><span><Activity size={19} /></span><strong>Nothing in the activity log yet</strong><p>Actions like creating an article and running keyword research will show up here.</p></div>
          )}
        </section>
      </div>

      <div className="analytics-footnote"><Sparkles size={14} /><span>Analytics are based on records currently saved in this workspace; they are operational counts, not third-party traffic or ranking measurements.</span></div>
    </section>
  );
}
