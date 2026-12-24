import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, BarChart3, Check, Globe2, Sparkles, Target } from 'lucide-react';
import { api, setSession } from '../utils/api';

export default function Login() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', password: '' });
  const [error, setError] = useState('');

  async function submit(event) {
    event.preventDefault();
    setError('');
    try {
      const session = await api('/auth/login', { method: 'POST', body: JSON.stringify(form) });
      setSession(session);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-layout">
        <aside className="auth-story">
          <Link className="auth-brand" to="/">RankForge<span>®</span></Link>
          <div className="auth-story-copy">
            <span className="auth-story-kicker"><Sparkles size={14} />YOUR CONTENT WORKSPACE</span>
            <h2>Turn good ideas into <em>great content.</em></h2>
            <p>Research, write, and refine your SEO content with one connected workflow.</p>
          </div>
          <div className="auth-story-flow">
            <div><span><Globe2 size={15} /></span><strong>Research</strong><i /></div>
            <div><span><Target size={15} /></span><strong>Plan</strong><i /></div>
            <div><span><Sparkles size={15} /></span><strong>Create</strong><i /></div>
            <div><span><BarChart3 size={15} /></span><strong>Learn</strong></div>
          </div>
          <div className="auth-story-foot"><span><Check size={13} /></span>Keep every draft in your hands until you approve it.</div>
          <span className="auth-orb auth-orb-one" /><span className="auth-orb auth-orb-two" />
        </aside>
        <form className="auth-card auth-card-pro" onSubmit={submit}>
          <div className="auth-form-top"><span className="auth-form-icon"><Sparkles size={17} /></span><span>WELCOME BACK</span></div>
          <h1>Sign in to RankForge</h1>
          <p className="auth-form-subtitle">Pick up where your content strategy left off.</p>
          {error && <p className="error" role="alert">{error}</p>}
          <label>Email address<input autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} type="email" placeholder="you@company.com" required /></label>
          <label>Password<input autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} type="password" placeholder="Enter your password" required /></label>
          <button className="auth-submit" type="submit">Continue to workspace <ArrowRight size={16} /></button>
          <p className="auth-switch">New to RankForge? <Link to="/signup">Create your account</Link></p>
          <Link className="auth-home-link" to="/">Return to RankForge home</Link>
        </form>
      </div>
    </main>
  );
}
