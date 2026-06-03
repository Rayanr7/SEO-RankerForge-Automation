import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../utils/api';

export default function Blogs() {
  const [blogs, setBlogs] = useState([]);
  useEffect(() => { api('/blogs').then(setBlogs); }, []);
  return (
    <section className="page">
      <div className="page-heading"><div><p className="eyebrow">Published</p><h1>Blogs</h1></div></div>
      <div className="blog-grid">
        {blogs.map((blog) => (
          <Link className="blog-card" key={blog.id} to={`/blogs/${blog.id}`}>
            <img src={blog.image_url} alt={blog.image_alt || blog.title} />
            <small>{new Date(blog.published_at || blog.created_at).toLocaleDateString()}</small>
            <h2>{blog.title}</h2>
            <p>{blog.content.replace(/[#*]/g, '').slice(0, 160)}...</p>
          </Link>
        ))}
        {!blogs.length && <p className="muted">Published articles will appear here.</p>}
      </div>
    </section>
  );
}
