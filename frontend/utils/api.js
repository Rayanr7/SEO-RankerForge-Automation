const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const API_FALLBACK_URL = API_URL.includes('localhost') ? API_URL.replace('localhost', '127.0.0.1') : '';

export function getSession() {
  const raw = localStorage.getItem('rankforge_session');
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    localStorage.removeItem('rankforge_session');
    return null;
  }
}

export function setSession(session) {
  localStorage.setItem('rankforge_session', JSON.stringify(session));
}

export function clearSession() {
  localStorage.removeItem('rankforge_session');
}

function handleAuthFailure(path) {
  if (path.startsWith('/auth/login') || path.startsWith('/auth/signup')) return;
  clearSession();
  if (!['/', '/login', '/signup'].includes(window.location.pathname)) {
    window.location.href = '/login';
  }
}

export async function api(path, options = {}) {
  const session = getSession();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (session?.access_token) {
    headers.Authorization = `Bearer ${session.access_token}`;
  }
  const request = { ...options, headers };
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, request);
  } catch (error) {
    if (!API_FALLBACK_URL) throw error;
    response = await fetch(`${API_FALLBACK_URL}${path}`, request);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) {
      handleAuthFailure(path);
    }
    throw new Error(data.detail || 'Request failed');
  }
  return data;
}

export async function downloadApi(path) {
  const session = getSession();
  const headers = {};
  if (session?.access_token) {
    headers.Authorization = `Bearer ${session.access_token}`;
  }
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { headers });
  } catch (error) {
    if (!API_FALLBACK_URL) throw error;
    response = await fetch(`${API_FALLBACK_URL}${path}`, { headers });
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    if (response.status === 401) {
      handleAuthFailure(path);
    }
    throw new Error(data.detail || 'Download failed');
  }
  const disposition = response.headers.get('Content-Disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || 'download';
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
