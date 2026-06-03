import { BrowserRouter, Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom';
import { BarChart3, FileText, Home, KeyRound, LogOut, PenLine, Search } from 'lucide-react';
import Landing from './pages/Landing';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Dashboard from './pages/Dashboard';
import NewArticle from './pages/NewArticle';
import ReviewArticle from './pages/ReviewArticle';
import ArticlePreview from './pages/ArticlePreview';
import KeywordHunter from './pages/KeywordHunter';
import Analytics from './pages/Analytics';
import Blogs from './pages/Blogs';
import BlogDetails from './pages/BlogDetails';
import MyCredentials from './pages/MyCredentials';
import { clearSession, getSession } from './utils/api';

function ProtectedRoute({ children }) {
  return getSession() ? children : <Navigate to="/login" replace />;
}

function Shell({ children }) {
  const location = useLocation();
  const isPublic = ['/', '/login', '/signup'].includes(location.pathname);
  const isStandalonePreview = /^\/review-article\/\d+\/preview$/.test(location.pathname);
  if (isPublic || isStandalonePreview) return children;

  const logout = () => {
    clearSession();
    window.location.href = '/login';
  };

  const nav = [
    { to: '/dashboard', label: 'Dashboard', icon: Home },
    { to: '/new-article', label: 'New Article', icon: PenLine },
    { to: '/keyword-hunter', label: 'Keywords', icon: Search },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/blogs', label: 'Blogs', icon: FileText },
    { to: '/credentials', label: 'My Credentials', icon: KeyRound },
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink className="brand" to="/dashboard">RankForge</NavLink>
        <nav>
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink className="nav-item" key={to} to={to}>
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <button className="ghost-button logout" onClick={logout} title="Log out">
          <LogOut size={18} />
          <span>Logout</span>
        </button>
      </aside>
      <main className="content">{children}</main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Shell>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/new-article" element={<ProtectedRoute><NewArticle /></ProtectedRoute>} />
          <Route path="/review-article/:id" element={<ProtectedRoute><ReviewArticle /></ProtectedRoute>} />
          <Route path="/review-article/:id/preview" element={<ProtectedRoute><ArticlePreview /></ProtectedRoute>} />
          <Route path="/keyword-hunter" element={<ProtectedRoute><KeywordHunter /></ProtectedRoute>} />
          <Route path="/analytics" element={<ProtectedRoute><Analytics /></ProtectedRoute>} />
          <Route path="/blogs" element={<ProtectedRoute><Blogs /></ProtectedRoute>} />
          <Route path="/blogs/:id" element={<ProtectedRoute><BlogDetails /></ProtectedRoute>} />
          <Route path="/credentials" element={<ProtectedRoute><MyCredentials /></ProtectedRoute>} />
        </Routes>
      </Shell>
    </BrowserRouter>
  );
}
