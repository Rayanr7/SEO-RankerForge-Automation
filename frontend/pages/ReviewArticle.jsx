import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarClock, CheckCircle2, ExternalLink, FileDown, ImageDown, KeyRound, RefreshCw, Send } from 'lucide-react';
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
  const [regenerating, setRegenerating] = useState('');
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

  async function regenerateBlog() {
    setRegenerating('blog');
    setError('');
    try {
      const updated = await api(`/articles/${id}/regenerate/blog`, { method: 'POST' });
      setArticle((current) => ({
        ...current,
        title: updated.title,
        content: updated.content,
        generation_source: updated.generation_source,
        updated_at: updated.updated_at,
      }));
      setMessage('Blog content regenerated. Your cover image was left unchanged.');
    } catch (err) {
      setError(err.message);
    } finally {
      setRegenerating('');
    }
  }

  async function regenerateImage() {
    setRegenerating('image');
    setError('');
    try {
      const updated = await api(`/articles/${id}/regenerate/image`, {
        method: 'POST',
        body: JSON.stringify({ title: article.title, content: article.content }),
      });
      setArticle((current) => ({
        ...current,
        image_url: updated.image_url,
        image_alt: updated.image_alt,
        image_metadata: updated.image_metadata,
        updated_at: updated.updated_at,
      }));
      setMessage('Cover image regenerated. Your blog content was left unchanged.');
    } catch (err) {
      setError(err.message);
    } finally {
      setRegenerating('');
    }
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
    <section className="page workspace-page editor-page">
      <div className="workspace-page-heading review-page-heading">
        <div><p className="eyebrow">Editorial review</p><h1>Polish your article</h1><p>Make final edits, choose a publishing destination, and decide when it should go live.</p></div>
        <small className={`status ${article.status.toLowerCase()}`}>{article.status}</small>
      </div>
      {message && <p className="success">{message}</p>}
      {error && <p className="error">{error}</p>}
      {article.generation_source === 'offline_fallback' && (
        <p className="notice">
          AI providers did not return an article, so this is a local fallback draft. Check the backend logs and verify <code>OPENROUTER_API_KEY</code> and your configured provider keys.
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
        <div className="editor-regeneration-bar">
          <div>
            <strong>Cover image</strong>
            <small>
              {article.image_metadata
                ? `${article.image_metadata.provider || 'Stock image'} · ${article.image_metadata.license || 'License details saved'}`
                : 'Find a new image or try the configured generation fallback.'}
            </small>
          </div>
          <button
            className="secondary-button"
            type="button"
            disabled={Boolean(regenerating) || publishing}
            onClick={regenerateImage}
          >
            <RefreshCw className={regenerating === 'image' ? 'regeneration-spinning' : ''} size={15} />
            {regenerating === 'image' ? 'Regenerating image…' : 'Regenerate image'}
          </button>
        </div>
        <img className="editor-cover" src={article.image_url} alt={article.image_alt || article.title} />
        <div className="editor-regeneration-bar">
          <div>
            <strong>Blog content</strong>
            <small>Rewrite the article with the configured LLM. The cover image stays unchanged.</small>
          </div>
          <button
            className="secondary-button"
            type="button"
            disabled={Boolean(regenerating) || publishing}
            onClick={regenerateBlog}
          >
            <RefreshCw className={regenerating === 'blog' ? 'regeneration-spinning' : ''} size={15} />
            {regenerating === 'blog' ? 'Regenerating blog…' : 'Regenerate blog'}
          </button>
        </div>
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
