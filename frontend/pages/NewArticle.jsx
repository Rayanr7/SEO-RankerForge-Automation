import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Check, FileText, Globe2, SearchCheck, Sparkles, Target } from 'lucide-react';
import { api } from '../utils/api';

const publishers = [
  { id: 'wordpress', label: 'WordPress' },
  { id: 'ghost', label: 'Ghost' },
  { id: 'webflow', label: 'Webflow' },
];

export default function NewArticle() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ keyword: '', tone: 'Professional', length: 'Medium', target_url: '', publisher: 'wordpress' });
  const [loading, setLoading] = useState(false);
  const [checkingTarget, setCheckingTarget] = useState(false);
  const [targetCheck, setTargetCheck] = useState(null);
  const [error, setError] = useState('');

  async function checkTarget({ silent = false } = {}) {
    const url = form.target_url.trim();
    if (!url) {
      setTargetCheck(null);
      return null;
    }

    setCheckingTarget(true);
    if (!silent) setError('');
    try {
      const result = await api('/articles/validate-target', {
        method: 'POST',
        body: JSON.stringify({ url }),
      });
      setTargetCheck(result);
      if (result.status === 'incorrect' && !silent) {
        setError(result.message);
      }
      return result;
    } catch (err) {
      const result = { status: 'incorrect', message: err.message };
      setTargetCheck(result);
      if (!silent) setError(err.message);
      return result;
    } finally {
      setCheckingTarget(false);
    }
  }

  async function submit(event) {
    event.preventDefault();
    const previewWindow = window.open('', '_blank');
    setLoading(true);
    setError('');
    try {
      const validation = form.target_url.trim() ? await checkTarget({ silent: true }) : null;
      if (validation?.status === 'incorrect') {
        previewWindow?.close();
        setError(validation.message);
        return;
      }
      const body = {
        ...form,
        target_url: form.target_url.trim() || null,
      };
      const article = await api('/articles/generate', { method: 'POST', body: JSON.stringify(body) });
      if (previewWindow) {
        previewWindow.location.href = `/review-article/${article.id}/preview`;
      }
      navigate(`/review-article/${article.id}`);
    } catch (err) {
      previewWindow?.close();
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page workspace-page article-create-page">
      <header className="workspace-page-heading">
        <div>
          <p className="eyebrow">AI-powered production</p>
          <h1>Build your next article</h1>
          <p>Start with a focused keyword. RankForge researches your context and prepares an editable draft; regenerate its blog copy and cover image independently in review.</p>
        </div>
        <span className="workspace-heading-note"><Sparkles size={15} />Your review comes before publishing</span>
      </header>
      <div className="article-create-layout">
      <form className="panel form-grid new-article-form" onSubmit={submit}>
        <div className="article-form-intro">
          <span className="article-form-step">01 <i /> ARTICLE BRIEF</span>
          <h2>Set the direction</h2>
          <p>Give the writing workflow enough context to create a useful first draft.</p>
        </div>
        {error && <p className="error">{error}</p>}
        <label>Primary topic or keyword<input value={form.keyword} onChange={(e) => setForm({ ...form, keyword: e.target.value })} placeholder="e.g. sustainable skincare routine" required /></label>
        <label>
          Website context <span className="optional-label">Optional, improves relevance</span>
          <span className="url-check-row">
            <input
              type="url"
              value={form.target_url}
              onBlur={() => {
                if (form.target_url.trim() && !targetCheck) checkTarget({ silent: true });
              }}
              onChange={(e) => {
                setForm({ ...form, target_url: e.target.value });
                setTargetCheck(null);
              }}
              placeholder="https://yourwebsite.com/blog"
            />
            <button className="secondary-button icon-button" disabled={checkingTarget || !form.target_url.trim()} type="button" onClick={() => checkTarget()}>
              {checkingTarget ? <Globe2 size={18} /> : <SearchCheck size={18} />}
              <span>{checkingTarget ? 'Checking' : 'Check'}</span>
            </button>
          </span>
        </label>
        {targetCheck && (
          <div className={`target-check ${targetCheck.status}`}>
            <strong>{targetCheck.status === 'correct' ? 'Correct address' : targetCheck.status === 'needs_exact_location' ? 'Needs exact blog location' : 'Incorrect address'}</strong>
            <span>{targetCheck.message}</span>
            {targetCheck.suggested_url && (
              <button
                className="ghost-button"
                type="button"
                onClick={() => {
                  setForm({ ...form, target_url: targetCheck.suggested_url });
                  setTargetCheck(null);
                }}
              >
                Use {targetCheck.suggested_url}
              </button>
            )}
          </div>
        )}
        <label>
          Publishing destination
          <select value={form.publisher} onChange={(e) => setForm({ ...form, publisher: e.target.value })}>
            {publishers.map((publisher) => <option key={publisher.id} value={publisher.id}>{publisher.label}</option>)}
          </select>
        </label>
        <div className="article-options-grid">
          <label>Writing tone<select value={form.tone} onChange={(e) => setForm({ ...form, tone: e.target.value })}><option>Professional</option><option>Casual</option><option>Technical</option><option>Persuasive</option></select></label>
          <label>Article depth<select value={form.length} onChange={(e) => setForm({ ...form, length: e.target.value })}><option value="Short">Short · 200 words</option><option value="Medium">Medium · 350 words</option><option value="Long">Long · 600 words</option></select></label>
        </div>
        <button className="workspace-primary-button article-generate-button" disabled={loading} type="submit">
          {loading ? <Globe2 className="article-spinning" size={17} /> : <Sparkles size={17} />}
          {loading ? 'Building your article…' : 'Generate article'}
          {!loading && <ArrowRight size={16} />}
        </button>
        <p className="article-submit-note"><Check size={13} />You can edit, save, or schedule the draft before it goes live.</p>
      </form>
      <aside className="article-create-aside">
        <div className="article-workflow-card">
          <p className="workspace-overline">Behind the draft</p>
          <h2>A thoughtful workflow, end to end.</h2>
          <p>Your brief is turned into a structured article by a sequence of specialized agents.</p>
          <div className="article-workflow-steps">
            <div><span className="article-step-icon step-research"><Target size={16} /></span><span><strong>Research & plan</strong><small>Review your topic and site context</small></span><Check size={14} /></div>
            <div><span className="article-step-icon step-writing"><FileText size={16} /></span><span><strong>Write & optimize</strong><small>Build a structured, SEO-focused draft</small></span><Check size={14} /></div>
            <div><span className="article-step-icon step-review"><Sparkles size={16} /></span><span><strong>Your final review</strong><small>Edit, approve, or schedule it yourself</small></span><ArrowRight size={14} /></div>
          </div>
          <div className="article-aside-footer"><Sparkles size={15} /><span>The generated draft stays in your workspace until you decide what happens next.</span></div>
        </div>
        <div className="article-brief-tip"><span className="article-tip-icon"><Target size={16} /></span><span><strong>Better brief, better result</strong><small>Use a specific topic phrase and add your blog URL to help shape the angle for your audience.</small></span></div>
      </aside>
      </div>
    </section>
  );
}
