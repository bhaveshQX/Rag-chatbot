import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  LogOut, Sun, Moon,
  Search
} from 'lucide-react';

import Login from './components/Login';
import SemanticSearch from './components/SemanticSearch';
import ChatInterface from './components/ChatInterface';
import AdminDashboard from './components/AdminDashboard';
import UserManagement from './components/UserManagement';
import AdminSettings from './components/AdminSettings';
import AuditLogs from './components/AuditLogs';
import FolderExplorer from './components/FolderExplorer';
import './styles/main.css';

// ── Types ──────────────────────────────────────────────────────────────
interface CurrentUser {
  id: string;
  email: string;
  username: string;
  role: string;
  department: string;
}

interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

interface SystemStatus {
  status: string;
  database_connected: boolean;
  embedding_provider: string;
  embedding_dimension: number;
  llm_provider: string;
}

const DEPARTMENTS = ['Global', 'HR', 'TA', 'Presales', 'Sales', 'TCoE', 'Delivery-AiDP', 'Delivery-GTI', 'Delivery-EFS'];

type Tab = 'chat' | 'explorer' | 'search' | 'dashboard' | 'users' | 'settings' | 'audit';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// ── Screen title map ───────────────────────────────────────────────────
const SCREEN_TITLES: Record<Tab, string> = {
  dashboard: 'Dashboard',
  chat: 'AI Assistant Chat',
  explorer: 'Repository Explorer',
  search: 'Semantic Search',
  users: 'User Management',
  audit: 'Audit Logs',
  settings: 'AI Model Config',
};

// ── Main App ───────────────────────────────────────────────────────────
export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [currentUser, setCurrentUser] = useState<CurrentUser | null>(null);
  const [authLoading, setAuthLoading] = useState(!!localStorage.getItem('token'));

  const [activeTab, setActiveTab] = useState<Tab>('chat');
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvoId, setActiveConvoId] = useState<string | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [chatDept, setChatDept] = useState('Global');
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  // Apply theme class to body
  useEffect(() => {
    document.body.className = `theme-${theme}`;
  }, [theme]);

  // ── Auth bootstrap ──────────────────────────────────────────────────
  useEffect(() => {
    if (token) {
      verifySession(token);
    } else {
      setAuthLoading(false);
    }
  }, []);

  const verifySession = async (t: string) => {
    try {
      const res = await fetch(`${API_URL}/api/auth/me`, {
        headers: { Authorization: `Bearer ${t}` },
      });
      if (res.ok) {
        const user = await res.json();
        setCurrentUser(user);
        // Admin/editor: 'Global' = all departments (no filter on backend)
        // Regular user: scoped to their own department
        setChatDept(user.role === 'user' ? user.department : 'Global');
        setDefaultTab(user.role);
      } else {
        handleLogout();
      }
    } catch {
      handleLogout();
    } finally {
      setAuthLoading(false);
    }
  };

  const setDefaultTab = (role: string) => {
    if (role === 'admin') setActiveTab('dashboard');
    else if (role === 'editor') setActiveTab('explorer');
    else setActiveTab('chat');
  };

  const handleLogin = (newToken: string, user: CurrentUser) => {
    setToken(newToken);
    setCurrentUser(user);
    setChatDept(user.role === 'user' ? user.department : 'Global');
    setDefaultTab(user.role);
    fetchConversations(newToken);
    fetchStatus();
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setCurrentUser(null);
    setConversations([]);
    setActiveConvoId(null);
    setSystemStatus(null);
  };

  // ── Data fetching ────────────────────────────────────────────────────
  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_URL}/`);
      if (res.ok) setSystemStatus(await res.json());
    } catch {}
  };

  const fetchConversations = async (t?: string) => {
    const tk = t || token;
    if (!tk) return;
    try {
      const res = await fetch(`${API_URL}/api/conversations/`, {
        headers: { Authorization: `Bearer ${tk}` },
      });
      if (res.ok) setConversations(await res.json());
    } catch {}
  };

  useEffect(() => {
    if (token && currentUser) {
      fetchStatus();
      fetchConversations();
      const interval = setInterval(fetchStatus, 10000);
      return () => clearInterval(interval);
    }
  }, [token, currentUser]);

  const handleCreateConversation = async () => {
    if (!token) return;
    try {
      const res = await fetch(`${API_URL}/api/conversations/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ title: 'New Conversation' }),
      });
      if (res.ok) {
        const data = await res.json();
        setConversations((prev) => [data, ...prev]);
        setActiveConvoId(data.id);
        setActiveTab('chat');
      }
    } catch {}
  };

  const handleDeleteConversation = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm('Delete this conversation?')) return;
    if (!token) return;
    try {
      const res = await fetch(`${API_URL}/api/conversations/${id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setConversations((prev) => prev.filter((c) => c.id !== id));
        if (activeConvoId === id) setActiveConvoId(null);
      }
    } catch {}
  };

  // ── Nav items per role ───────────────────────────────────────────────
  const navItems: { id: Tab; label: string; icon: string; roles: string[] }[] = [
    { id: 'dashboard', label: 'Dashboard',          icon: '📊', roles: ['admin'] },
    { id: 'chat',      label: 'AI Assistant Chat',  icon: '🤖', roles: ['admin', 'editor', 'user'] },
    { id: 'explorer',  label: 'Repository Explorer',icon: '📁', roles: ['admin', 'editor'] },
    { id: 'search',    label: 'Semantic Search',    icon: '🔍', roles: ['admin', 'editor'] },
    { id: 'users',     label: 'User Management',    icon: '👥', roles: ['admin', 'editor'] },
    { id: 'audit',     label: 'Audit Logs',         icon: '📜', roles: ['admin'] },
    { id: 'settings',  label: 'AI Model Config',    icon: '⚙️', roles: ['admin'] },
  ];

  const visibleItems = navItems.filter(
    (item) => currentUser && item.roles.includes(currentUser.role)
  );

  // ── Loading state ─────────────────────────────────────────────────────
  if (authLoading) {
    return (
      <div className="login-overlay">
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '18px' }}>
          <div className="brand-logo" style={{ width: '60px', height: '60px', fontSize: '28px' }}>Q</div>
          <div className="chat-loading">
            <div className="chat-loading-dot" />
            <div className="chat-loading-dot" />
            <div className="chat-loading-dot" />
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>Restoring your session…</p>
        </div>
      </div>
    );
  }

  if (!token || !currentUser) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <div className="app-layout">
      {/* ── Sidebar ───────────────────────────────────────────────── */}
      <aside className="sidebar-nav">
        {/* Brand */}
        <div className="sidebar-brand">
          <div className="brand-logo-small">Q</div>
          <div className="brand-info">
            <h3>Qualitrix</h3>
            <span>KM &amp; AI Platform</span>
          </div>
        </div>

        {/* Nav links – for chat tab, show new chat + history instead */}
        <nav className="nav-links">
          {visibleItems.map((item) => (
            <button
              key={item.id}
              className={`nav-btn ${activeTab === item.id ? 'active' : ''}`}
              onClick={() => setActiveTab(item.id)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        {/* Sidebar footer – user profile */}
        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="user-avatar">
              {currentUser.username.charAt(0).toUpperCase()}
            </div>
            <div className="user-details">
              <span className="user-name">{currentUser.username}</span>
              <span className="user-role">{currentUser.role}</span>
              <span className="user-dept">
                {currentUser.role === 'admin' ? 'All Departments' : currentUser.department}
              </span>
            </div>
          </div>

          {/* DB status */}
          <div className="status-indicator">
            {systemStatus?.database_connected ? (
              <>
                <div className="dot-pulse" />
                <span>RAG DB Online</span>
              </>
            ) : (
              <>
                <ShieldAlert size={13} style={{ color: 'var(--accent-red)', flexShrink: 0 }} />
                <span style={{ color: 'var(--accent-red)' }}>DB Offline</span>
              </>
            )}
          </div>

          <button className="btn-logout" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </button>
        </div>
      </aside>

      {/* ── Main content area ─────────────────────────────────────── */}
      <main className="content-wrapper">
        {/* App Header */}
        <header className="app-header">
          <div className="header-left">
            <div className="header-title-container">
              <h2>{SCREEN_TITLES[activeTab]}</h2>
            </div>

            {/* Search bar – admin/editor only */}
            {(currentUser.role === 'admin' || currentUser.role === 'editor') && (
              <div className="header-search-bar">
                <Search size={14} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
                <input placeholder="Search documents, users…" />
              </div>
            )}
          </div>

          <div className="header-right">
            {/* Department selector – only for editors (admin sees all depts always) */}
            {activeTab === 'chat' && currentUser.role === 'editor' && (
              <div className="dept-selector-container">
                <span style={{ fontSize: '14px' }}>🏢</span>
                <select
                  value={chatDept}
                  onChange={(e) => setChatDept(e.target.value)}
                >
                  {DEPARTMENTS.filter(d => d !== 'Global').map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
            )}
            {/* For admin: just show a read-only label */}
            {activeTab === 'chat' && currentUser.role === 'admin' && (
              <div className="connection-pill" style={{ background: 'rgba(16,185,129,0.1)', color: 'var(--primary)', border: '1px solid rgba(16,185,129,0.2)' }}>
                🏢 All Departments
              </div>
            )}

            {/* System pill */}
            {systemStatus && (
              <div className="connection-pill">
                {systemStatus.embedding_provider} ({systemStatus.embedding_dimension}d) · {systemStatus.llm_provider}
              </div>
            )}

            {/* Theme toggle */}
            <button
              className="btn-theme-toggle"
              onClick={() => setTheme((t) => t === 'dark' ? 'light' : 'dark')}
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
            </button>
          </div>
        </header>

        {/* Screen body */}
        <div className="screen-body-container">
          {activeTab === 'chat' && (
            <ChatInterface
              activeConvoId={activeConvoId}
              conversations={conversations}
              department={chatDept}
              token={token}
              onNewChat={handleCreateConversation}
              onSelectConversation={(id) => setActiveConvoId(id)}
              onDeleteConversation={handleDeleteConversation}
              onConversationCreated={(id) => { setActiveConvoId(id); fetchConversations(); }}
            />
          )}
          {activeTab === 'explorer' && (
            <FolderExplorer token={token} currentUser={currentUser} />
          )}
          {activeTab === 'search' && <SemanticSearch token={token} />}
          {activeTab === 'dashboard' && <AdminDashboard token={token} onNavigate={(tab) => setActiveTab(tab as any)} />}
          {activeTab === 'users' && <UserManagement token={token} currentUser={currentUser} />}
          {activeTab === 'settings' && <AdminSettings token={token} />}
          {activeTab === 'audit' && <AuditLogs token={token} />}
        </div>
      </main>
    </div>
  );
}
