import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Globe2, SearchCheck } from 'lucide-react';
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
    <section className="page narrow">
      <div className="page-heading"><div><p className="eyebrow">Generate</p><h1>New Article</h1></div></div>
      <form className="panel form-grid" onSubmit={submit}>
        {error && <p className="error">{error}</p>}
        <label>Title or Keyword<input value={form.keyword} onChange={(e) => setForm({ ...form, keyword: e.target.value })} required /></label>
        <label>
          Website URL for the blog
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
              placeholder="https://example.com/blog"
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
          Publisher
          <select value={form.publisher} onChange={(e) => setForm({ ...form, publisher: e.target.value })}>
            {publishers.map((publisher) => <option key={publisher.id} value={publisher.id}>{publisher.label}</option>)}
          </select>
        </label>
        <label>Tone<select value={form.tone} onChange={(e) => setForm({ ...form, tone: e.target.value })}><option>Professional</option><option>Casual</option><option>Technical</option><option>Persuasive</option></select></label>
        <label>Length<select value={form.length} onChange={(e) => setForm({ ...form, length: e.target.value })}><option value="Short">Short - 200 words</option><option value="Medium">Medium - 350 words</option><option value="Long">Long - 600 words</option></select></label>
        <button className="primary-button" disabled={loading} type="submit">{loading ? 'Generating blog...' : 'Generate Blog'}</button>
      </form>
    </section>
  );
}
