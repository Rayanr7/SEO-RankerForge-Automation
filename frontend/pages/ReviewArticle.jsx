import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarClock, CheckCircle2, ExternalLink, FileDown, ImageDown, KeyRound, Send } from 'lucide-react';
import { api, downloadApi } from '../utils/api';

function toLocalDateTime(value) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 16);
}

export default function ReviewArticle() {
  const { id } = useParams();
  const [article, setArticle] = useState(null);
  const [handoff, setHandoff] = useState(null);
  const [publishing, setPublishing] = useState(false);
  const [scheduledAt, setScheduledAt] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function refreshHandoff() {
    const data = await api(`/articles/${id}/publishing`);
    setHandoff(data);
    return data;
  }

  useEffect(() => {
    api(`/articles/${id}`)
      .then((data) => {
        setArticle(data);
        setScheduledAt(toLocalDateTime(data.scheduled_at));
      })
      .catch((err) => setError(err.message));
    refreshHandoff().catch((err) => setError(err.message));
  }, [id]);

  async function save(status = article.status, nextScheduledAt = scheduledAt) {
    setError('');
    try {
      const updated = await api(`/articles/${id}`, {
        method: 'PUT',
        body: JSON.stringify({
          title: article.title,
          content: article.content,
          status,
          publisher: article.publisher || handoff?.selected_publisher || 'wordpress',
          scheduled_at: nextScheduledAt ? new Date(nextScheduledAt).toISOString() : null,
        }),
      });
      setArticle(updated);
      setScheduledAt(toLocalDateTime(updated.scheduled_at));
      setMessage(updated.status === 'Published' ? 'Published' : updated.status === 'Scheduled' ? 'Scheduled' : 'Saved as draft');
    } catch (err) {
      setError(err.message);
    }
  }

  async function regenerate() {
    setError('');
    const updated = await api(`/articles/${id}/regenerate`, { method: 'POST' });
    setArticle(updated);
    await refreshHandoff();
    setMessage('Regenerated');
  }

  async function publish() {
    setPublishing(true);
    setError('');
    try {
      const result = await api(`/articles/${id}/publish`, {
        method: 'POST',
        body: JSON.stringify({
          publisher: article.publisher || handoff?.selected_publisher || 'wordpress',
          title: article.title,
          content: article.content,
          generation_source: article.generation_source,
        }),
      });
      setArticle(result.article);
      await refreshHandoff();
      setScheduledAt('');
      setMessage(result.message || 'Published and added to Blogs');
    } catch (err) {
      setError(err.message);
    } finally {
      setPublishing(false);
    }
  }

  async function download(type) {
    setError('');
    try {
      await downloadApi(`/articles/${id}/download/${type}`);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!article) return <section className="page"><p>{error || 'Loading...'}</p></section>;
  const selectedCredential = handoff?.selected_credential;
  const selectedPublisher = article.publisher || handoff?.selected_publisher || 'wordpress';

  return (
    <section className="page editor-page">
      <div className="page-heading">
        <div><p className="eyebrow">Review</p><h1>Edit Article</h1></div>
        <small className={`status ${article.status.toLowerCase()}`}>{article.status}</small>
      </div>
      {message && <p className="success">{message}</p>}
      {error && <p className="error">{error}</p>}
      {article.generation_source === 'offline_fallback' && (
        <p className="notice">
          AI blog generation is not configured, so this is a topic-centered offline draft. Add <code>GROQ_API_KEY</code> to generate richer subject-specific content.
        </p>
      )}
      <div className="panel editor">
        {article.target_url && (
          <div className={`target-summary ${article.target_url_status || ''}`}>
            <span>Blog destination</span>
            <a href={article.suggested_post_url || article.target_url} target="_blank" rel="noreferrer">
              {article.suggested_post_url || article.target_url}
            </a>
            {article.target_url_message && <small>{article.target_url_message}</small>}
          </div>
        )}
        <div className="publishing-panel">
          <div className="publishing-panel-head">
            <span className="credential-icon"><KeyRound size={19} /></span>
            <div>
              <span>Publishing handoff</span>
              <strong>{selectedPublisher.charAt(0).toUpperCase() + selectedPublisher.slice(1)}</strong>
            </div>
          </div>
          <label>
            Publisher
            <select
              value={selectedPublisher}
              onChange={(event) => {
                setArticle({ ...article, publisher: event.target.value });
                setHandoff(null);
                api(`/articles/${id}`, {
                  method: 'PUT',
                  body: JSON.stringify({
                    title: article.title,
                    content: article.content,
                    status: article.status,
                    publisher: event.target.value,
                    scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : null,
                  }),
                })
                  .then((updated) => {
                    setArticle(updated);
                    return refreshHandoff();
                  })
                  .catch((err) => setError(err.message));
              }}
            >
              <option value="wordpress">WordPress</option>
              <option value="ghost">Ghost</option>
              <option value="webflow">Webflow</option>
            </select>
          </label>
          {selectedCredential ? (
            <div className="saved-credential">
              <CheckCircle2 size={17} />
              <div>
                <strong>{selectedCredential.site_url || selectedCredential.site_id || 'Saved publisher profile'}</strong>
                <span>{selectedCredential.username || selectedCredential.collection_id || 'Credential saved'} · Secret {selectedCredential.has_secret || selectedCredential.has_api_key ? 'saved' : 'not saved'}</span>
              </div>
            </div>
          ) : (
            <div className="missing-credential">
              <strong>No saved {selectedPublisher} credentials</strong>
              <Link to="/credentials">Add credentials</Link>
            </div>
          )}
          {handoff?.payload?.target_url && <small>Destination: {handoff.payload.target_url}</small>}
        </div>
        <label>Title<input value={article.title} onChange={(e) => setArticle({ ...article, title: e.target.value })} /></label>
        <img className="editor-cover" src={article.image_url} alt={article.image_alt || article.title} />
        <label>Content<textarea value={article.content} onChange={(e) => setArticle({ ...article, content: e.target.value })} /></label>
        <label>
          Publish schedule
          <input type="datetime-local" value={scheduledAt} onChange={(e) => setScheduledAt(e.target.value)} />
        </label>
        <div className="actions">
          <button className="secondary-button" onClick={() => save('Draft', '')}>Save Draft</button>
          <button className="secondary-button" disabled={!scheduledAt} onClick={() => save('Draft', scheduledAt)}>
            <CalendarClock size={17} /> Schedule Article
          </button>
          <button className="secondary-button" onClick={regenerate}>Regenerate</button>
          <a className="secondary-button" href={`/review-article/${article.id}/preview`} target="_blank" rel="noreferrer">
            <ExternalLink size={17} /> Open Site Review
          </a>
          <button className="primary-button" disabled={publishing || !selectedCredential} onClick={publish}>
            <Send size={17} /> {publishing ? 'Publishing...' : 'Approve & Publish'}
          </button>
          {article.status === 'Published' && <Link className="secondary-button" to={`/blogs/${article.id}`}>View Blog</Link>}
        </div>
        <div className="export-actions">
          <strong>Download article</strong>
          <button className="secondary-button" onClick={() => download('markdown')}><FileDown size={17} /> Markdown</button>
          <button className="secondary-button" onClick={() => download('html')}><FileDown size={17} /> HTML</button>
          <button className="secondary-button" onClick={() => download('image')}><ImageDown size={17} /> Image</button>
        </div>
      </div>
    </section>
  );
}
