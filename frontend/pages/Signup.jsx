import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, BarChart3, Check, Globe2, Sparkles, Target } from 'lucide-react';
import { api, setSession } from '../utils/api';

export default function Signup() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState('');

  async function submit(event) {
    event.preventDefault();
    setError('');
    try {
      const session = await api('/auth/signup', { method: 'POST', body: JSON.stringify(form) });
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
          <div className="auth-form-top"><span className="auth-form-icon"><Sparkles size={17} /></span><span>START BUILDING</span></div>
          <h1>Create your workspace</h1>
          <p className="auth-form-subtitle">A focused home for your SEO content workflow.</p>
          {error && <p className="error" role="alert">{error}</p>}
          <label>Your name<input autoComplete="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Alex Morgan" required /></label>
          <label>Work email<input autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} type="email" placeholder="you@company.com" required /></label>
          <label>Create a password<input autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} type="password" minLength="6" placeholder="At least 6 characters" required /></label>
          <button className="auth-submit" type="submit">Create your account <ArrowRight size={16} /></button>
          <p className="auth-switch">Already have a workspace? <Link to="/login">Sign in</Link></p>
          <Link className="auth-home-link" to="/">Return to RankForge home</Link>
        </form>
      </div>
    </main>
  );
}
