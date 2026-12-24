import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, ArrowUpRight, BookOpen, Clock3, ExternalLink, FileText, Globe2, Search, Sparkles, X } from 'lucide-react';
import ArticleContent from '../components/ArticleContent';
import { api } from '../utils/api';

const demoBlogs = [
  {
    id: 'demo-botanical',
    title: 'A Thoughtful Guide to Building a More Sustainable Skincare Routine',
    site: 'Botanical Edit',
    domain: 'botanical-edit.example',
    category: 'Clean beauty',
    readTime: '5 min read',
    date: 'Demo concept',
    accent: '#73a989',
    wash: 'linear-gradient(135deg, #d9eadb 0%, #b7d8c5 48%, #f3e5c9 100%)',
    imageLabel: 'LESS, BUT BETTER',
    summary: 'A practical, ingredient-conscious approach to choosing fewer products that work harder for your skin and the planet.',
    content: `A Thoughtful Guide to Building a More Sustainable Skincare Routine

## Start with the routine you already have
Creating a sustainable skincare routine does not mean replacing every product on your shelf. Begin by noticing what you use consistently, what your skin responds to, and what tends to go unused. Finishing a product before buying another is one of the simplest ways to reduce waste.

## Choose ingredients with a clear purpose
Look for formulas that make it easy to understand what each ingredient does. A gentle cleanser, a moisturizer suited to your skin, and broad-spectrum sunscreen can form a useful foundation. Add a targeted serum only when you have a specific concern it is meant to address.

## Make packaging part of the decision
Packaging is only one part of a product’s footprint, but it is still worth considering. Refillable containers, recyclable materials accepted in your area, and right-sized packaging can all make a difference. Check local recycling guidance before assuming a component belongs in the curbside bin.

## Build habits that last
A lower-waste routine works best when it is easy to maintain. Store products where you will remember to use them, avoid buying backups before you need them, and give new products time before deciding whether they belong in your routine.

The most thoughtful routine is not the one with the most steps. It is the one that meets your needs, avoids unnecessary purchases, and makes mindful choices feel practical rather than complicated.`,
  },
  {
    id: 'demo-northstar',
    title: 'The Startup CRM Setup That Keeps a Small Sales Team Focused',
    site: 'Northstar Systems',
    domain: 'northstar-systems.example',
    category: 'Startup operations',
    readTime: '6 min read',
    date: 'Demo concept',
    accent: '#7670d8',
    wash: 'linear-gradient(135deg, #d8ddfb 0%, #b8c8f0 48%, #f5d6c2 100%)',
    imageLabel: 'LESS ADMIN. MORE MOMENTUM.',
    summary: 'A lean CRM playbook for early teams: define stages, agree on a few fields, and make the next action obvious.',
    content: `The Startup CRM Setup That Keeps a Small Sales Team Focused

## Begin with the sales process, not the software
Before configuring a CRM, write down how a real opportunity moves from first conversation to a decision. A simple pipeline might include New, Qualified, Evaluation, Proposal, and Closed. If the team cannot explain when a deal changes stages, the setup needs more clarity before it needs more features.

## Keep required fields deliberately small
Every mandatory field adds friction. Start with the information that changes a decision: account, owner, expected close date, deal value, and the next action. Add a field only when someone can name the specific report or handoff it improves.

## Make follow-up visible
A useful CRM makes the next step easy to spot. Ask each owner to record a concrete action and date after a meaningful conversation. A short weekly review can then focus on stalled deals, missing follow-ups, and opportunities that need another perspective.

## Measure adoption before expanding
Track whether the team updates opportunities and whether managers can answer their core questions from the pipeline. If people work around the system, find the source of friction before adding automations or dashboards.

A small, consistent CRM setup gives a startup room to grow without making every new deal feel like paperwork. Keep the process visible, make updates lightweight, and expand the system only when the team has a clear reason.`,
  },
  {
    id: 'demo-fieldnotes',
    title: 'A More Useful Weekly Planning Ritual for Distributed Teams',
    site: 'Fieldnotes at Work',
    domain: 'fieldnotes-work.example',
    category: 'Remote work',
    readTime: '4 min read',
    date: 'Demo concept',
    accent: '#c58a42',
    wash: 'linear-gradient(135deg, #f3dfbd 0%, #e9c596 48%, #d1dfce 100%)',
    imageLabel: 'CLEAR PLANS. CALM WEEKS.',
    summary: 'Turn a sprawling status meeting into a short async update focused on outcomes, ownership, and what is blocked.',
    content: `A More Useful Weekly Planning Ritual for Distributed Teams

## Replace status recitation with a shared written update
When every person reads out the same information already available in project tools, the meeting becomes a second reporting system. Ask teammates to share three things asynchronously: the outcome they are moving toward, the next concrete step, and any blocker that needs help.

## Make ownership and timing explicit
Plans become easier to coordinate when each important task has one clear owner and a realistic target date. This does not mean every task needs a deadline. It means the team can distinguish work that is actively moving from work that is waiting on a decision.

## Use live time for decisions
Reserve the synchronous conversation for issues that benefit from discussion: conflicting priorities, unclear dependencies, or a decision that has been stuck. Share relevant context in advance so the meeting can begin with the question instead of a long recap.

## Close the loop at the end of the week
Compare what the team expected to finish with what actually moved. Treat the gap as useful information about scope, dependencies, and capacity—not as a reason to add more reporting.

A thoughtful weekly ritual gives distributed teams a common picture without filling calendars with updates. Keep the format short, make blockers easy to raise, and adjust the routine when it stops helping people do their work.`,
  },
];

function DemoArtwork({ blog, compact = false }) {
  return (
    <div className={`demo-artwork${compact ? ' compact' : ''}`} style={{ '--demo-accent': blog.accent, '--demo-wash': blog.wash }}>
      <span className="demo-art-orbit demo-orbit-one" />
      <span className="demo-art-orbit demo-orbit-two" />
      <span className="demo-art-grid" />
      <span className="demo-art-brand"><i />{blog.site}</span>
      <span className="demo-art-copy">{blog.imageLabel}</span>
      <span className="demo-art-badge">EDITORIAL / 0{demoBlogs.indexOf(blog) + 1}</span>
    </div>
  );
}

function DemoPreview({ blog, onClose }) {
  useEffect(() => {
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [onClose]);

  return (
    <div className="demo-modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="demo-modal" role="dialog" aria-modal="true" aria-labelledby="demo-modal-title">
        <button className="demo-modal-close" type="button" onClick={onClose} aria-label="Close demo article"><X size={18} /></button>
        <div className="demo-modal-art"><DemoArtwork blog={blog} /></div>
        <div className="demo-modal-body">
          <div className="demo-site-line"><span><Globe2 size={14} />{blog.domain}</span><span className="demo-only-badge">DEMO PREVIEW</span></div>
          <p className="demo-category">{blog.category} <i /> {blog.readTime}</p>
          <h2 id="demo-modal-title">{blog.title}</h2>
          <p className="demo-modal-summary">{blog.summary}</p>
          <div className="demo-article-content"><ArticleContent content={blog.content.split('\n').slice(2).join('\n')} /></div>
          <div className="demo-modal-disclaimer"><Sparkles size={15} />Example content for product preview. This fictional site is not connected, and nothing has been published.</div>
        </div>
      </section>
    </div>
  );
}

export default function Blogs() {
  const [blogs, setBlogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [selectedDemo, setSelectedDemo] = useState(null);

  useEffect(() => {
    let active = true;
    api('/blogs')
      .then((items) => {
        if (active) setBlogs(Array.isArray(items) ? items : []);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message || 'Your published articles could not be loaded.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  const normalizedQuery = query.trim().toLowerCase();
  const filteredBlogs = useMemo(() => blogs.filter((blog) => `${blog.title} ${blog.keyword || ''} ${blog.content || ''}`.toLowerCase().includes(normalizedQuery)), [blogs, normalizedQuery]);
  const filteredDemos = useMemo(() => demoBlogs.filter((blog) => `${blog.title} ${blog.site} ${blog.category} ${blog.summary}`.toLowerCase().includes(normalizedQuery)), [normalizedQuery]);

  return (
    <section className="page workspace-page blogs-page">
      <header className="workspace-page-heading">
        <div>
          <p className="eyebrow">Editorial library</p>
          <h1>Your blog studio</h1>
          <p>Published work and editorial examples, all in one place.</p>
        </div>
        <Link className="workspace-primary-button" to="/new-article"><Sparkles size={16} />Create an article</Link>
      </header>

      <div className="blogs-library-bar">
        <div className="blogs-library-intro">
          <span className="blogs-library-icon"><BookOpen size={18} /></span>
          <div><strong>{loading ? 'Loading your library' : `${blogs.length} published ${blogs.length === 1 ? 'article' : 'articles'}`}</strong><span>Live content saved to your workspace</span></div>
        </div>
        <label className="blogs-search">
          <Search size={16} />
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search titles, topics, examples..." aria-label="Search blogs" />
        </label>
      </div>

      {error && <div className="workspace-alert" role="alert">{error}</div>}

      <section className="blogs-section">
        <div className="blogs-section-heading">
          <div><p className="workspace-overline">Your work</p><h2>Published articles</h2><p>Articles in your account. Demo previews below are examples only.</p></div>
          <span className="blogs-count-pill">{blogs.length} live</span>
        </div>
        {loading ? (
          <div className="blogs-card-grid">
            {[0, 1, 2].map((item) => <div className="blog-skeleton-card" key={item}><span /><i /><i /><i /></div>)}
          </div>
        ) : filteredBlogs.length ? (
          <div className="blogs-card-grid">
            {filteredBlogs.map((blog) => (
              <Link className="library-blog-card" key={blog.id} to={`/blogs/${blog.id}`}>
                <div className="library-blog-cover">
                  {blog.image_url ? <img src={blog.image_url} alt={blog.image_alt || blog.title} /> : <div className="library-blog-cover-fallback"><FileText size={27} /><span>Published article</span></div>}
                  <span className="library-live-badge"><i />Published</span>
                </div>
                <div className="library-blog-body">
                  <div className="library-blog-meta"><span>{blog.keyword || 'Editorial'}</span><span>{blog.published_at || blog.created_at ? new Date(blog.published_at || blog.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : 'Published'}</span></div>
                  <h3>{blog.title}</h3>
                  <p>{(blog.content || '').replace(/[#*]/g, '').slice(0, 150)}{(blog.content || '').length > 150 ? '…' : ''}</p>
                  <span className="library-read-link">Read article <ArrowUpRight size={14} /></span>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="blogs-empty">
            <span><BookOpen size={21} /></span>
            <strong>{normalizedQuery ? 'No published articles match that search' : 'Your published library is ready'}</strong>
            <p>{normalizedQuery ? 'Try a different keyword or clear your search.' : 'Published articles will appear here. Need inspiration? Explore the clearly labeled demo concepts below.'}</p>
            {normalizedQuery ? <button type="button" onClick={() => setQuery('')}>Clear search</button> : <Link to="/new-article">Create your first article <ArrowRight size={14} /></Link>}
          </div>
        )}
      </section>

      <section className="blogs-section demo-section">
        <div className="blogs-section-heading">
          <div><p className="workspace-overline"><Sparkles size={12} /> Inspiration</p><h2>Editorial demo concepts</h2><p>Fictional sample articles showing how content can look on different websites.</p></div>
          <span className="demo-only-badge">NOT PUBLISHED</span>
        </div>
        {filteredDemos.length ? (
          <div className="blogs-card-grid demo-card-grid">
            {filteredDemos.map((blog) => (
              <button className="demo-blog-card" key={blog.id} type="button" onClick={() => setSelectedDemo(blog)}>
                <DemoArtwork blog={blog} />
                <div className="demo-blog-body">
                  <div className="demo-site-line"><span><Globe2 size={13} />{blog.site}</span><span className="demo-label">DEMO</span></div>
                  <p className="demo-category">{blog.category} <i /> {blog.readTime}</p>
                  <h3>{blog.title}</h3>
                  <p className="demo-blog-summary">{blog.summary}</p>
                  <span className="demo-preview-link">Read demo article <ArrowRight size={14} /></span>
                </div>
              </button>
            ))}
          </div>
        ) : <p className="blogs-no-demos">No demo articles match that search.</p>}
        <div className="demo-notice"><Sparkles size={15} /><span><strong>Preview content only.</strong> The example sites use reserved <code>.example</code> domains. Nothing here is published, externally linked, or stored as an account article.</span><ExternalLink size={13} /></div>
      </section>
      {selectedDemo && <DemoPreview blog={selectedDemo} onClose={() => setSelectedDemo(null)} />}
    </section>
  );
}
