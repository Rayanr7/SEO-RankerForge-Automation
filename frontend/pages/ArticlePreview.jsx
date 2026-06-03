import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { ExternalLink } from 'lucide-react';
import ArticleContent from '../components/ArticleContent';
import { api } from '../utils/api';

export default function ArticlePreview() {
  const { id } = useParams();
  const [article, setArticle] = useState(null);
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api(`/articles/${id}`), api(`/articles/${id}/preview`)])
      .then(([articleData, previewData]) => {
        setArticle(articleData);
        setPreview(previewData);
      })
      .catch((err) => setError(err.message));
  }, [id]);

  if (!article || !preview) {
    return <main className="source-preview-loading"><p>{error || 'Building website-style review...'}</p></main>;
  }

  return (
    <main
      className="source-preview-page"
      style={{
        '--preview-accent': preview.theme.accent,
        '--preview-text': preview.theme.text,
        '--preview-bg': preview.theme.background,
        '--preview-soft': preview.theme.soft,
        '--preview-font': preview.theme.font_family,
        '--preview-align': preview.theme.alignment,
      }}
    >
      <header className="source-preview-nav">
        <strong>{preview.site_name}</strong>
        <nav>{preview.nav.slice(0, 5).map((item) => <span key={item}>{item}</span>)}</nav>
      </header>
      <article className="source-preview-article">
        <p className="source-preview-label">Blog</p>
        <h1>{article.title}</h1>
        <img className="source-preview-cover" src={preview.hero_image || article.image_url} alt={article.image_alt || article.title} />
        <div className="source-preview-body">
          <ArticleContent content={article.content} />
        </div>
      </article>
      <footer className="source-preview-footer">
        <span>Website-style draft review</span>
        {preview.source_url && (
          <a href={preview.source_url} target="_blank" rel="noreferrer">
            Open scraped source <ExternalLink size={15} />
          </a>
        )}
      </footer>
    </main>
  );
}
