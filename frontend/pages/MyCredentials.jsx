import { useEffect, useState } from 'react';
import { CheckCircle2, LockKeyhole, Save, ShieldCheck } from 'lucide-react';
import { api } from '../utils/api';

const blankCredential = {
  site_url: '',
  username: '',
  secret: '',
  api_key: '',
  site_id: '',
  collection_id: '',
  has_secret: false,
  has_api_key: false,
};

const publishers = [
  {
    id: 'wordpress',
    title: 'WordPress Publisher',
    logo: '/logos/wordpress.png',
    logoAlt: 'WordPress',
    fields: [
      ['site_url', 'Site URL', 'https://example.com'],
      ['username', 'Username or Email', 'editor@example.com'],
      ['secret', 'Application Password', '************'],
    ],
  },
  {
    id: 'ghost',
    title: 'Ghost Publisher',
    logo: '/logos/ghost-publisher.png',
    logoAlt: 'Ghost',
    fields: [
      ['site_url', 'Admin API URL', 'https://example.ghost.io'],
      ['api_key', 'Admin API Key', 'id:secret'],
    ],
  },
  {
    id: 'webflow',
    title: 'Webflow Publisher',
    logo: '/logos/webflow.webp',
    logoAlt: 'Webflow',
    fields: [
      ['site_id', 'Site ID', 'webflow-site-id'],
      ['collection_id', 'Collection ID', 'blog-collection-id'],
      ['api_key', 'API Token', '************'],
    ],
  },
];

function createInitialCredentials() {
  return publishers.reduce((items, publisher) => {
    items[publisher.id] = { ...blankCredential };
    return items;
  }, {});
}

export default function MyCredentials() {
  const [credentials, setCredentials] = useState(createInitialCredentials);
  const [saving, setSaving] = useState('');
  const [status, setStatus] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api('/credentials')
      .then((items) => {
        setCredentials((current) => {
          const next = { ...current };
          items.forEach((item) => {
            next[item.publisher] = {
              ...next[item.publisher],
              site_url: item.site_url || '',
              username: item.username || '',
              site_id: item.site_id || '',
              collection_id: item.collection_id || '',
              has_secret: item.has_secret,
              has_api_key: item.has_api_key,
            };
          });
          return next;
        });
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  function updateCredential(publisher, field, value) {
    setCredentials((current) => ({
      ...current,
      [publisher]: { ...current[publisher], [field]: value },
    }));
    setStatus((current) => ({ ...current, [publisher]: '' }));
  }

  async function saveCredential(event, publisher) {
    event.preventDefault();
    setSaving(publisher);
    setError('');
    setStatus((current) => ({ ...current, [publisher]: '' }));
    const item = credentials[publisher];
    const payload = {
      publisher,
      site_url: item.site_url,
      username: item.username,
      secret: item.secret || null,
      api_key: item.api_key || null,
      site_id: item.site_id,
      collection_id: item.collection_id,
    };

    try {
      const saved = await api(`/credentials/${publisher}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      setCredentials((current) => ({
        ...current,
        [publisher]: {
          ...current[publisher],
          secret: '',
          api_key: '',
          has_secret: saved.has_secret,
          has_api_key: saved.has_api_key,
        },
      }));
      setStatus((current) => ({ ...current, [publisher]: 'Saved' }));
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving('');
    }
  }

  return (
    <section className="page workspace-page credentials-page">
      <header className="workspace-page-heading">
        <div>
          <p className="eyebrow">Connected publishing</p>
          <h1>Publisher connections</h1>
          <p>Manage the site details used when preparing your content for publishing.</p>
        </div>
        <span className="workspace-heading-note"><ShieldCheck size={15} />Your publishing destinations</span>
      </header>
      <div className="credential-security-note"><span><LockKeyhole size={17} /></span><p><strong>Keep your access details up to date</strong><small>Saved secrets are masked and are not shown again here. Only enter a new secret when you want to replace the saved one.</small></p></div>
      {error && <p className="workspace-alert" role="alert">{error}</p>}
      {loading && <div className="credential-loading-note"><span className="article-spinning">◌</span> Loading saved publisher connections…</div>}
      <div className="credential-grid">
        {publishers.map((publisher) => {
          const item = credentials[publisher.id];
          const secretSaved = item.has_secret || item.has_api_key;
          return (
            <form className={`credential-card workspace-credential-card${secretSaved ? ' credential-connected' : ''}`} key={publisher.id} onSubmit={(event) => saveCredential(event, publisher.id)}>
              <div className="credential-card-head">
                <span className={`credential-icon credential-icon-${publisher.id}`}>
                  <img src={publisher.logo} alt={`${publisher.logoAlt} logo`} />
                </span>
                <div>
                  <h2>{publisher.title}</h2>
                  <small className={secretSaved ? 'credential-state-connected' : 'credential-state-idle'}><i />{secretSaved ? 'Connection details saved' : 'Not connected yet'}</small>
                </div>
              </div>
              <div className="credential-fields">
                {publisher.fields.map(([field, label, placeholder]) => {
                  const isSecret = field === 'secret' || field === 'api_key';
                  return (
                    <label key={field}>
                      {label}
                      <input
                        type={isSecret ? 'password' : field === 'site_url' ? 'url' : 'text'}
                        value={item[field]}
                        onChange={(event) => updateCredential(publisher.id, field, event.target.value)}
                        placeholder={isSecret && (item.has_secret || item.has_api_key) ? 'Saved secret unchanged' : placeholder}
                      />
                    </label>
                  );
                })}
              </div>
              <div className="credential-actions">
                {status[publisher.id] && <span className="credential-saved-message"><CheckCircle2 size={14} />{status[publisher.id]}</span>}
                <button className="primary-button" disabled={saving === publisher.id} type="submit">
                  <Save size={18} />
                  <span>{saving === publisher.id ? 'Saving...' : secretSaved ? 'Update connection' : 'Save connection'}</span>
                </button>
              </div>
            </form>
          );
        })}
      </div>
    </section>
  );
}
