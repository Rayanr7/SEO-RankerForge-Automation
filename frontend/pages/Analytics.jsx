import { useEffect, useState } from 'react';
import { api } from '../utils/api';

export default function Analytics() {
  const [data, setData] = useState(null);
  const [logs, setLogs] = useState([]);
  const [agentLogs, setAgentLogs] = useState([]);

  useEffect(() => {
    Promise.all([api('/analytics'), api('/logs'), api('/logs/agents')]).then(([analytics, logRows, agentLogRows]) => {
      setData(analytics);
      setLogs(logRows);
      setAgentLogs(agentLogRows);
    });
  }, []);

  const stats = [
    ['Published', data?.published || 0],
    ['Drafts', data?.drafts || 0],
    ['Scheduled', data?.scheduled || 0],
    ['Failed', data?.failed || 0],
  ];

  return (
    <section className="page">
      <div className="page-heading"><div><p className="eyebrow">Performance</p><h1>Analytics & Logs</h1></div></div>
      <div className="stats-grid">{stats.map(([label, value]) => <div className="stat-card" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
      <h2>Agent Execution Logs</h2>
      <div className="table agent-log-table">
        <div className="table-head"><span>Agent</span><span>Task</span><span>Time</span><span>Summary</span><span>Status</span></div>
        {agentLogs.map((log) => (
          <div className="table-row" key={log.id}>
            <strong>{log.agent_name}</strong>
            <span>{log.task}</span>
            <span>{log.execution_time_ms} ms</span>
            <span>{log.output_summary}</span>
            <span>{log.status}</span>
          </div>
        ))}
        {!agentLogs.length && <p className="muted">Agent execution details will appear after an article is generated.</p>}
      </div>
      <h2>Workflow Logs</h2>
      <div className="table">
        <div className="table-head"><span>Time</span><span>Action</span><span>Status</span></div>
        {logs.map((log) => <div className="table-row" key={log.id}><span>{new Date(log.timestamp).toLocaleString()}</span><span>{log.action}</span><span>{log.status}</span></div>)}
      </div>
    </section>
  );
}
