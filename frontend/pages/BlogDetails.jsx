import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { FileDown, ImageDown } from 'lucide-react';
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

  if (!blog) return <section className="page"><p>{error || 'Loading...'}</p></section>;
  return (
    <article className="page blog-detail">
      <p className="eyebrow">Published Blog</p>
      <h1>{blog.title}</h1>
      <img className="blog-cover" src={blog.image_url} alt={blog.image_alt || blog.title} />
      <ArticleContent content={blog.content} />
      {error && <p className="error">{error}</p>}
      <div className="export-actions">
        <strong>Download article</strong>
        <button className="secondary-button" onClick={() => download('markdown')}><FileDown size={17} /> Markdown</button>
        <button className="secondary-button" onClick={() => download('html')}><FileDown size={17} /> HTML</button>
        <button className="secondary-button" onClick={() => download('image')}><ImageDown size={17} /> Image</button>
      </div>
    </article>
  );
}
