import { useEffect, useRef, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { getSession } from '../utils/api';
import LandingDetails from '../components/LandingDetails';

const agents = [
  { name: 'Scout', job: 'Scrapes the page', text: 'Give it a competitor URL. It reads the titles, headings and copy, then pulls out keywords and tags each with search intent.' },
  { name: 'Writer', job: 'Drafts the article', text: 'Takes your keyword, tone and length and builds a structured draft with a title and headings.' },
  { name: 'Publisher', job: 'Uploads after review', text: 'You read and edit first. Then the post goes to WordPress, Ghost or Webflow, now or on a schedule.' },
  { name: 'Analyst', job: 'Tracks the work', text: 'Counts drafts, published posts and keywords, and logs each step so you can see what happened.' },
];
const words = ['crm for startups', 'best sales pipeline', 'crm pricing', 'lead tracking tool', 'free crm'];
const draft = 'How to choose a CRM for a small startup. Start with the pipeline you already have, then list the three reports your team checks every week…';
const logs = [
  ['Opening competitor page', 'Reading title and headings', 'Finding repeated phrases', 'Tagging search intent'],
  ['Loading keyword and tone', 'Outlining headings', 'Writing sections', 'Saving draft'],
  ['Waiting for your review', 'Preparing title and body', 'Sending to your site', 'Marked as published'],
  ['Counting posts', 'Counting keywords', 'Reading activity log', 'Updating dashboard'],
];
const clamp = (v) => Math.min(1, Math.max(0, v));

function Scene({ step, t }) {
  if (step === 0) return (
    <div className="lp-split">
      <div className="lp-page">
        <i className="lp-scan" style={{ top: `${t * 100}%` }} />
        {[70, 95, 88, 40, 92, 80, 60, 90].map((w, i) => <b key={i} className={t > i / 8 ? 'hit' : ''} style={{ width: `${w}%` }} />)}
      </div>
      <ul className="lp-chips">{words.map((w, i) => <li key={w} className={t > (i + 1) / 7 ? 'on' : ''}>{w}</li>)}</ul>
    </div>
  );
  if (step === 1) return <div className="lp-doc"><h4>Draft</h4><p>{draft.slice(0, Math.round(draft.length * clamp(t * 1.2)))}<span className="lp-caret" /></p></div>;
  if (step === 2) return (
    <div className="lp-doc">
      {['Review draft', 'Add title and description', 'Upload to WordPress', 'Published'].map((s, i) => (
        <div key={s} className={`lp-check ${t > i / 4 + 0.08 ? 'on' : ''}`}><span>✓</span>{s}</div>
      ))}
      <div className="lp-meter"><i style={{ width: `${clamp(t * 1.15) * 100}%` }} /></div>
    </div>
  );
  return (
    <div className="lp-doc">
      <h4>Workspace activity (example)</h4>
      <div className="lp-bars">{[28, 40, 35, 55, 62, 74, 70, 92].map((h, i) => <i key={i} style={{ height: `${h * clamp(t * 1.8 - i * 0.1)}%` }} />)}</div>
    </div>
  );
}

export default function Landing() {
  const ref = useRef(null);
  const [p, setP] = useState(0);

  useEffect(() => {
    let frame = 0;
    const update = () => {
      frame = 0;
      const el = ref.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      setP(clamp(-r.top / (r.height - window.innerHeight)));
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
      cancelAnimationFrame(frame);
    };
  }, []);

  if (getSession()) return <Navigate to="/dashboard" replace />;

  const step = Math.min(3, Math.floor(p * 4));
  const t = clamp(p * 4 - step);
  const jump = (i) => {
    const el = ref.current;
    const top = el.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: top + ((i + 0.6) / 4) * (el.offsetHeight - window.innerHeight), behavior: 'smooth' });
  };

  return (
    <main className="lp">
      <header className="lp-nav">
        <Link to="/" className="lp-logo">RankForge</Link>
        <nav><a href="#how">How it works</a><Link to="/login">Sign in</Link><Link className="lp-btn" to="/signup">Create account</Link></nav>
      </header>

      <section className="lp-hero">
        <h1>From a competitor’s page to your published post</h1>
        <p>Four agents research, write, publish and track your SEO content. You approve what goes live.</p>
        <div><Link className="lp-btn" to="/signup">Create account</Link><a className="lp-btn alt" href="#how">Watch it work</a></div>
      </section>

      <section id="how" ref={ref} className="lp-film">
        <div className="lp-stage">
          <div className="lp-rail">
            {agents.map((a, i) => (
              <button key={a.name} onClick={() => jump(i)} className={i === step ? 'now' : i < step ? 'done' : ''} aria-current={i === step ? 'step' : undefined}>
                <strong>{a.name}</strong><small>{a.job}</small>
                <i style={{ transform: `scaleX(${i < step ? 1 : i === step ? t : 0})` }} />
              </button>
            ))}
          </div>
          <div className="lp-view">
            <div className="lp-copy" key={step}><h2>{agents[step].job}</h2><p>{agents[step].text}</p></div>
            <div className="lp-screen">
              <div className="lp-url">{['competitor.example/blog', 'rankforge / new article', 'rankforge / review', 'rankforge / analytics'][step]}</div>
              <Scene step={step} t={t} />
              <ol className="lp-log">{logs[step].map((l, i) => <li key={l} className={t >= i / 4 ? 'on' : ''}>{l}<em>{t >= (i + 1) / 4 ? 'done' : t >= i / 4 ? 'running' : 'queued'}</em></li>)}</ol>
            </div>
          </div>
        </div>
      </section>

      <LandingDetails />

      <section className="lp-end">
        <h2>Put your first keyword to work</h2>
        <Link className="lp-btn" to="/signup">Create account</Link>
      </section>
    </main>
  );
}
