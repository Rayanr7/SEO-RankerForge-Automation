import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, CalendarDays, FileDown, ImageDown } from 'lucide-react';
import ArticleContent from '../components/ArticleContent';
import { api, downloadApi } from '../utils/api';

export default function BlogDetails() {
  const { id } = useParams();
  const [blog, setBlog] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api(`/blogs/${id}`).then(setBlog).catch((err) => setError(err.message));
  }, [id]);

  async function download(type) {
    setError('');
    try {
      await downloadApi(`/articles/${id}/download/${type}`);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!blog) return <section className="page workspace-page blog-detail-page">{error ? <div className="workspace-alert">{error}</div> : <div className="detail-loading"><span className="article-spinning">◌</span> Preparing article…</div>}</section>;
  return (
    <section className="page workspace-page blog-detail-page">
      <Link className="detail-back-link" to="/blogs"><ArrowLeft size={15} />Back to blog studio</Link>
      <article className="blog-detail">
        <header className="blog-detail-header">
          <span className="blog-detail-live"><i />Published article</span>
          <p className="eyebrow">Editorial library / Article</p>
          <h1>{blog.title}</h1>
          <div className="blog-detail-meta">
            {blog.keyword && <span><ArrowUpRight size={14} />{blog.keyword}</span>}
            <span><CalendarDays size={14} />{new Date(blog.published_at || blog.created_at).toLocaleDateString(undefined, { month: 'long', day: 'numeric', year: 'numeric' })}</span>
          </div>
        </header>
        {blog.image_url && <img className="blog-cover" src={blog.image_url} alt={blog.image_alt || blog.title} />}
        <div className="blog-detail-content"><ArticleContent content={blog.content} /></div>
        {error && <p className="workspace-alert" role="alert">{error}</p>}
        <div className="export-actions">
          <div><strong>Take your content with you</strong><small>Download this article for your publishing workflow.</small></div>
          <div className="blog-download-buttons">
            <button className="workspace-secondary-button" onClick={() => download('markdown')}><FileDown size={16} /> Markdown</button>
            <button className="workspace-secondary-button" onClick={() => download('html')}><FileDown size={16} /> HTML</button>
            <button className="workspace-secondary-button" onClick={() => download('image')}><ImageDown size={16} /> Cover image</button>
          </div>
        </div>
      </article>
    </section>
  );
}
