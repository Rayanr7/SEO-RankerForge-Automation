import { useEffect, useState } from 'react';
import { api } from '../utils/api';

export default function KeywordHunter() {
  const [url, setUrl] = useState('');
  const [count, setCount] = useState(20);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/keywords').then(setItems);
  }, []);

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const result = await api('/keywords', {
        method: 'POST',
        body: JSON.stringify({ url, count: Number(count) }),
      });
      setItems([...result.keywords, ...items]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page">
      <div className="page-heading"><div><p className="eyebrow">Research</p><h1>AI Keyword Hunter</h1></div></div>
      <form className="panel keyword-form" onSubmit={submit}>
        {error && <p className="error">{error}</p>}
        <label>
          Website or product page
          <input placeholder="https://example.com/blog" value={url} onChange={(e) => setUrl(e.target.value)} required />
        </label>
        <label>
          Number of keywords
          <input
            type="number"
            min="1"
            max="100"
            value={count}
            onChange={(e) => setCount(e.target.value)}
            required
          />
        </label>
        <button className="primary-button" disabled={loading} type="submit">{loading ? 'Researching trends...' : 'Generate Keywords'}</button>
      </form>
      <div className="table keyword-table">
        <div className="table-head"><span>Keyword</span><span>Intent</span><span>Trend</span><span>Market signal</span><span>Source</span></div>
        {items.map((item) => (
          <div className="table-row" key={item.id}>
            <span>{item.keyword}</span>
            <span>{item.intent}</span>
            <strong>{item.trend_score || '-'}</strong>
            <span>{item.market_signal || 'Selected from scraped product context.'}</span>
            <span>{item.url}</span>
          </div>
        ))}
        {!items.length && <p className="muted">Generated market-aware keywords will appear here.</p>}
      </div>
    </section>
  );
}
