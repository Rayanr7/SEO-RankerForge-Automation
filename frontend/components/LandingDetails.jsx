import { useState } from 'react';

const nodes = {
  Scout: { in: 'Competitor URL', out: 'Keywords with intent', checks: ['Address is reachable', 'Page has readable text', 'Duplicates removed'] },
  Writer: { in: 'Keyword, tone, length', out: 'Structured draft', checks: ['Title present', 'Headings in order', 'Length matches choice'] },
  Publisher: { in: 'Approved draft', out: 'Post on your site', checks: ['You reviewed it', 'Target address checked', 'Draft or schedule chosen'] },
  Analyst: { in: 'Workflow events', out: 'Counts and logs', checks: ['Drafts counted', 'Published posts counted', 'Keywords counted'] },
};
const anatomy = {
  'Page source': '<title>CRM Guide for Startups</title>\n<h1>Choosing your first CRM</h1>\n<h2>Pipeline stages</h2>\n<h2>Pricing compared</h2>',
  'Extracted text': 'title     CRM Guide for Startups\nheading   Choosing your first CRM\nsection   Pipeline stages\nsection   Pricing compared',
  Keywords: 'first crm          informational\ncrm pricing        commercial\npipeline stages    informational\nbuy crm software   transactional',
};
const uploads = {
  WordPress: [['Title', 'title'], ['Body', 'content'], ['Address', 'slug'], ['State', 'status']],
  Ghost: [['Title', 'title'], ['Body', 'html'], ['Address', 'slug'], ['State', 'status']],
  Webflow: [['Title', 'fieldData.name'], ['Body', 'your rich text field'], ['Address', 'fieldData.slug'], ['State', 'isDraft']],
};
const faqs = [
  ['Does anything publish without me?', 'The workflow is built around review: you read and edit a draft before you publish or schedule it.'],
  ['What does keyword research read?', 'The page at the URL you give it. Pages behind a login may not be readable.'],
  ['Will this guarantee rankings?', 'No. Rankings depend on competition, site quality and how useful the article is.'],
];

function Tabs({ items, value, onChange }) {
  return <div className="lp-tabs">{items.map((k) => <button key={k} aria-pressed={k === value} onClick={() => onChange(k)}>{k}</button>)}</div>;
}

export default function LandingDetails() {
  const [node, setNode] = useState('Scout');
  const [view, setView] = useState('Page source');
  const [cms, setCms] = useState('WordPress');
  const n = nodes[node];
  return (
    <>
      <section className="lp-sec">
        <h2>Inside the agent pipeline</h2>
        <p>Select an agent to see what it takes in, what it hands on and what gets checked.</p>
        <div className="lp-map">
          {Object.keys(nodes).map((k) => <button key={k} aria-pressed={k === node} onClick={() => setNode(k)}>{k}</button>)}
        </div>
        <div className="lp-cols" aria-live="polite">
          <div><h3>Takes in</h3><p>{n.in}</p></div>
          <div><h3>Hands on</h3><p>{n.out}</p></div>
          <div><h3>Checks</h3><ul>{n.checks.map((c) => <li key={c}>{c}</li>)}</ul></div>
        </div>
      </section>

      <section className="lp-sec light">
        <h2>How a page becomes keywords</h2>
        <p>An example of the three stages of reading a page.</p>
        <Tabs items={Object.keys(anatomy)} value={view} onChange={setView} />
        <pre>{anatomy[view]}</pre>
      </section>

      <section className="lp-sec">
        <h2>Where each part of your article goes</h2>
        <p>Typical field mapping for each publishing platform.</p>
        <Tabs items={Object.keys(uploads)} value={cms} onChange={setCms} />
        <table><tbody>{uploads[cms].map(([a, b]) => <tr key={a}><th>{a}</th><td>{b}</td></tr>)}</tbody></table>
      </section>

      <section className="lp-sec light">
        <h2>Questions before you start</h2>
        {faqs.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}
      </section>
    </>
  );
}
