import { Link, Navigate } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Bot,
  CalendarClock,
  CheckCircle2,
  FileText,
  Layers,
  Search,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { getSession } from '../utils/api';

const chapters = [
  {
    number: '01',
    title: 'SEO Workflow Basics',
    text: 'Understand the repeatable loop behind high-performing content: research, draft, review, publish, and measure.',
    links: ['Search intent', 'Content calendar', 'Workflow logs'],
    icon: BookOpen,
  },
  {
    number: '02',
    title: 'Keyword Research',
    text: 'Find topic ideas from competitor URLs and turn them into article-ready search opportunities.',
    links: ['URL extraction', 'Intent labels', 'Keyword backlog'],
    icon: Search,
  },
  {
    number: '03',
    title: 'AI Draft Generation',
    text: 'Generate structured blog drafts from a target keyword, tone, length, and optional publishing schedule.',
    links: ['Gemini-ready prompts', 'Fallback drafts', 'Tone controls'],
    icon: Bot,
  },
  {
    number: '04',
    title: 'Review & Publishing',
    text: 'Edit generated content, save drafts, publish immediately, or schedule posts for later.',
    links: ['Editorial review', 'Draft status', 'Scheduled posts'],
    icon: FileText,
  },
  {
    number: '05',
    title: 'Analytics & Logs',
    text: 'Track content output, publishing status, generated keywords, and every major workflow event.',
    links: ['Dashboard metrics', 'Activity logs', 'Published blogs'],
    icon: BarChart3,
  },
  {
    number: '06',
    title: 'Secure Free-Tier Stack',
    text: 'Run the MVP with React, FastAPI, SQLite, hashed passwords, and token-based auth.',
    links: ['JWT auth', 'SQLite storage', 'Zero-cost deploy'],
    icon: ShieldCheck,
  },
];

const tools = [
  ['Article Generator', 'Create SEO-ready drafts from keyword, tone, and length controls.', Sparkles],
  ['Keyword Hunter', 'Scrape a page and build a keyword list with intent tags.', Search],
  ['Publishing Queue', 'Move posts from draft to scheduled or published states.', CalendarClock],
  ['Content Dashboard', 'See output, activity, drafts, and published content at a glance.', Layers],
];

export default function Landing() {
  if (getSession()) return <Navigate to="/dashboard" replace />;

  return (
    <main className="seo-landing">
      <div className="promo-bar">
        <span>Add an AI SEO operator to your content team</span>
        <Link to="/signup">Start building <ArrowRight size={14} /></Link>
      </div>

      <header className="marketing-nav">
        <Link className="marketing-brand" to="/">RankForge</Link>
        <nav>
          <a href="#chapters">Guide</a>
          <a href="#tools">Tools</a>
          <a href="#workflow">Workflow</a>
          <Link to="/login">Sign in</Link>
          <Link className="nav-cta" to="/signup">Sign up</Link>
        </nav>
      </header>

      <section className="guide-hero">
        <div className="guide-label">RankForge</div>
        <h1>AI SEO Automation Engine</h1>
        <p>
          A practical, product-ready SEO workflow for generating blogs, extracting keywords, reviewing drafts, publishing content, and measuring activity without paid infrastructure.
        </p>
        <div className="guide-index" aria-label="SEO automation guide chapters">
          {chapters.map((chapter) => (
            <a key={chapter.number} href={`#chapter-${chapter.number}`}>
              <span>{chapter.title}</span>
              <strong>{chapter.number}</strong>
            </a>
          ))}
        </div>
      </section>

      <section className="intro-band" id="chapters">
        <h2>Six modules to build and operate your SEO content engine.</h2>
        <p>
          RankForge turns the abstract project scope into a usable product path: authenticated users, article generation, keyword extraction, editorial review, publishing, and analytics.
        </p>
      </section>

      <section className="chapter-grid">
        {chapters.map(({ number, title, text, links, icon: Icon }) => (
          <article className="chapter-card" id={`chapter-${number}`} key={number}>
            <div className="chapter-number">/{number}</div>
            <Icon size={28} />
            <h3>{title}</h3>
            <p>{text}</p>
            <ul>
              {links.map((link) => (
                <li key={link}><CheckCircle2 size={16} /> {link}</li>
              ))}
            </ul>
          </article>
        ))}
      </section>

      <section className="tool-band" id="tools">
        <div>
          <p className="eyebrow">Core tools</p>
          <h2>Everything needed for the first RankForge demo.</h2>
        </div>
        <div className="tool-list">
          {tools.map(([title, text, Icon]) => (
            <div className="tool-item" key={title}>
              <Icon size={22} />
              <div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="workflow-panel" id="workflow">
        <div>
          <p className="eyebrow">Live workflow</p>
          <h2>Go from keyword to published post in one session.</h2>
          <p>
            Start with a keyword or competitor URL, generate a draft, refine the content, publish it, and confirm the activity in analytics.
          </p>
        </div>
        <div className="workflow-steps">
          <span>Keyword</span>
          <span>Draft</span>
          <span>Review</span>
          <span>Publish</span>
          <span>Measure</span>
        </div>
        <Link className="primary-button orange-button" to="/signup">
          Open RankForge <ArrowRight size={18} />
        </Link>
      </section>

      <footer className="marketing-footer">
        <div>
          <strong>RankForge</strong>
          <p>AI-powered SEO content automation for creators, marketers, bloggers, and small businesses.</p>
        </div>
        <div>
          <span>Product</span>
          <Link to="/signup">Article Generator</Link>
          <Link to="/signup">Keyword Hunter</Link>
          <Link to="/signup">Analytics</Link>
        </div>
        <div>
          <span>Stack</span>
          <p>React</p>
          <p>FastAPI</p>
          <p>SQLite</p>
        </div>
      </footer>
    </main>
  );
}
