import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../utils/api';

export default function Dashboard() {
  const [analytics, setAnalytics] = useState(null);
  const [articles, setArticles] = useState([]);
  const [keywords, setKeywords] = useState([]);

  useEffect(() => {
    Promise.all([api('/analytics'), api('/articles'), api('/keywords')]).then(([a, b, c]) => {
      setAnalytics(a);
      setArticles(b);
      setKeywords(c);
    });
  }, []);

  const stats = [
    ['Total blogs', analytics?.total_blogs || 0],
    ['Published', analytics?.published || 0],
    ['Drafts', analytics?.drafts || 0],
    ['Keywords', analytics?.keywords || 0],
  ];

  return (
    <section className="page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Workspace</p>
          <h1>Dashboard</h1>
        </div>
        <Link className="primary-button" to="/new-article">New Article</Link>
      </div>
      <div className="stats-grid">
        {stats.map(([label, value]) => <div className="stat-card" key={label}><span>{label}</span><strong>{value}</strong></div>)}
      </div>
      <div className="two-column">
        <section>
          <h2>My Blogs</h2>
          <div className="list">
            {articles.slice(0, 6).map((article) => (
              <Link className="row-link" key={article.id} to={`/review-article/${article.id}`}>
                <span>{article.title}</span><small className={`status ${article.status.toLowerCase()}`}>{article.status}</small>
              </Link>
            ))}
            {!articles.length && <p className="muted">No articles yet.</p>}
          </div>
        </section>
        <section>
          <h2>Extracted Keywords</h2>
          <div className="list">
            {keywords.slice(0, 8).map((item) => (
              <div className="row-link" key={item.id}><span>{item.keyword}</span><small>{item.intent}</small></div>
            ))}
            {!keywords.length && <p className="muted">No keywords yet.</p>}
          </div>
        </section>
      </div>
    </section>
  );
}
