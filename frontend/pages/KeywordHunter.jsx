import { useEffect, useState } from 'react';
import { ArrowRight, Flame, Globe2, Search, Sparkles, Target, TrendingUp } from 'lucide-react';
import { api } from '../utils/api';

export default function KeywordHunter() {
  const [url, setUrl] = useState('');
  const [count, setCount] = useState(20);
  const [items, setItems] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/keywords')
      .then((data) => setItems(Array.isArray(data) ? data : []))
      .catch((err) => setError(err.message || 'Keyword history could not be loaded.'))
      .finally(() => setLoadingHistory(false));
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
      setItems((current) => [...result.keywords, ...current]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const visibleItems = items.filter((item) => `${item.keyword} ${item.intent} ${item.url}`.toLowerCase().includes(query.trim().toLowerCase()));
  const highOpportunityCount = items.filter((item) => Number(item.trend_score) >= 70).length;

  return (
    <section className="page workspace-page keyword-page">
      <header className="workspace-page-heading">
        <div>
          <p className="eyebrow">Search intelligence</p>
          <h1>Keyword opportunities</h1>
          <p>Turn real website context into a focused list of topics your content can own.</p>
        </div>
        <span className="workspace-heading-note"><Globe2 size={15} />Crawl a page to get started</span>
      </header>

      <div className="keyword-hero-grid">
        <form className="keyword-research-card" onSubmit={submit}>
          <div className="keyword-card-heading">
            <span className="keyword-hero-icon"><Search size={19} /></span>
            <div><p className="workspace-overline">New research</p><h2>Start with a website</h2><p>We'll review its content and return keyword ideas with intent and an opportunity signal.</p></div>
          </div>
          {error && <p className="workspace-alert" role="alert">{error}</p>}
          <div className="keyword-research-fields">
            <label>
              Website or product page
              <span className="keyword-url-input"><Globe2 size={16} /><input type="url" placeholder="https://yourwebsite.com/products" value={url} onChange={(e) => setUrl(e.target.value)} required /></span>
            </label>
            <label>
              Ideas to generate
              <select value={count} onChange={(e) => setCount(e.target.value)}>
                <option value={10}>10 keywords</option><option value={20}>20 keywords</option><option value={50}>50 keywords</option><option value={100}>100 keywords</option>
              </select>
            </label>
          </div>
          <div className="keyword-research-submit">
            <span><Sparkles size={14} />Intent, trend signal and market context</span>
            <button className="workspace-primary-button" disabled={loading} type="submit">
              {loading ? <Globe2 className="article-spinning" size={16} /> : <Sparkles size={16} />}
              {loading ? 'Analyzing page…' : 'Find opportunities'}
              {!loading && <ArrowRight size={15} />}
            </button>
          </div>
        </form>
        <aside className="keyword-method-card">
          <span className="keyword-method-icon"><Target size={18} /></span>
          <p className="workspace-overline">How it works</p>
          <h2>Context before keywords.</h2>
          <p>Page content helps shape useful keyword ideas rather than starting from a disconnected list.</p>
          <div className="keyword-method-steps">
            <div><span>01</span><p><strong>Read the page</strong><small>Page content and metadata provide context.</small></p></div>
            <div><span>02</span><p><strong>Map intent</strong><small>Ideas are grouped by likely search intent.</small></p></div>
            <div><span>03</span><p><strong>Prioritize topics</strong><small>Use opportunity signals to guide editorial review.</small></p></div>
          </div>
        </aside>
      </div>

      <div className="keyword-summary-grid">
        <div><span className="keyword-summary-icon summary-purple"><Target size={16} /></span><span><small>Ideas collected</small><strong>{items.length}</strong></span></div>
        <div><span className="keyword-summary-icon summary-green"><TrendingUp size={16} /></span><span><small>High opportunity signal</small><strong>{highOpportunityCount}</strong></span></div>
        <div><span className="keyword-summary-icon summary-amber"><Flame size={16} /></span><span><small>Source pages</small><strong>{new Set(items.map((item) => item.url)).size}</strong></span></div>
      </div>

      <section className="keyword-results-section">
        <div className="keyword-results-heading">
          <div><p className="workspace-overline">Research library</p><h2>Your keyword ideas</h2><p>Review and compare the topics gathered from your site pages.</p></div>
          <label className="keyword-results-search"><Search size={15} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter your ideas" aria-label="Filter keywords" /></label>
        </div>
        <div className="keyword-results-card">
          <div className="keyword-results-table-head"><span>Keyword topic</span><span>Search intent</span><span>Opportunity signal</span><span>Market context</span></div>
          {loadingHistory ? (
            <div className="keyword-results-loading"><span /><span /><span /><span /></div>
          ) : visibleItems.length ? (
            <div className="keyword-results-list">
              {visibleItems.map((item) => (
                <div className="keyword-result-row" key={item.id}>
                  <div className="keyword-result-topic"><span className="keyword-result-icon"><Search size={14} /></span><span><strong>{item.keyword}</strong><small>{item.url}</small></span></div>
                  <span className="keyword-intent-tag">{item.intent || 'Informational'}</span>
                  <div className="keyword-opportunity"><div><span style={{ width: `${Math.min(100, Math.max(0, Number(item.trend_score) || 0))}%` }} /></div><strong>{item.trend_score || '—'}<small>/100</small></strong></div>
                  <p>{item.market_signal || 'Selected from scraped product context.'}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="keyword-empty-state"><span><Search size={21} /></span><strong>{query ? 'No ideas match your filter' : 'Your research library is ready'}</strong><p>{query ? 'Try a shorter phrase or clear your filter.' : 'Run your first page analysis to start collecting tailored keyword opportunities.'}</p>{query ? <button type="button" onClick={() => setQuery('')}>Clear filter</button> : <span><ArrowRight size={14} /> Start with the research panel above</span>}</div>
          )}
        </div>
        <p className="keyword-disclaimer"><Sparkles size={13} />Opportunity scores are AI-generated directional signals, not live search-volume or ranking data.</p>
      </section>
    </section>
  );
}
