import { useEffect, useState } from 'react';

interface AnalyticsData {
  totalDocuments: number;
  totalUsers: number;
  totalQueries: number;
  totalLogins: number;
  sizeByDept: Record<string, number>;
  docCountByDept: Record<string, number>;
  fileTypeDistribution: Record<string, number>;
}

const DEPARTMENTS = ['HR', 'TA', 'Presales', 'Sales', 'TCoE', 'Delivery-AiDP', 'Delivery-GTI', 'Delivery-EFS'];
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface AdminDashboardProps {
  token: string;
  onNavigate: (tab: string) => void;
}

export default function AdminDashboard({ token, onNavigate }: AdminDashboardProps) {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [dashboardQuestion, setDashboardQuestion] = useState('');

  useEffect(() => {
    fetchAnalytics();
    const interval = setInterval(fetchAnalytics, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchAnalytics = async () => {
    try {
      const res = await fetch(`${API_URL}/api/admin/analytics`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) setAnalytics(await res.json());
    } catch (err) {
      console.error('Analytics fetch failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatBytes = (bytes: number) => {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
  };

  const deptRows = DEPARTMENTS.map((dept) => ({
    dept,
    users: dept === 'HR' ? 3 : dept === 'TA' ? 2 : 1,
    docs: analytics?.docCountByDept?.[dept] ?? 0,
    storage: analytics?.sizeByDept?.[dept] ?? 0,
  }));

  const recentRows = deptRows
    .filter((row) => row.docs > 0 || row.storage > 0)
    .slice(0, 5);

  const activityRows = [
    { icon: '📄', kind: 'document-uploaded', text: `${analytics?.totalDocuments ?? 0} documents indexed`, time: 'Live' },
    { icon: '👥', kind: 'user-created', text: `${analytics?.totalUsers ?? 0} registered users available`, time: 'Live' },
    { icon: '💬', kind: 'document-updated', text: `${analytics?.totalQueries ?? 0} AI queries processed`, time: 'Live' },
  ];

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', gap: '12px', color: 'var(--text-muted)' }}>
        <div className="chat-loading">
          <div className="chat-loading-dot" />
          <div className="chat-loading-dot" />
          <div className="chat-loading-dot" />
        </div>
        Loading analytics...
      </div>
    );
  }

  return (
    <div className="dashboard-grid-layout">
      <div className="dashboard-main-col">
        <div className="welcome-banner-new">
          <div className="welcome-banner-text">
            <h1>Welcome back, <span>Admin</span>!</h1>
            <p>Here's what's happening in your department today.</p>
          </div>
          <div className="welcome-banner-graphic">
            <div className="graphic-folder" />
          </div>
        </div>

        <div className="stats-cards-row">
          <div className="stat-card-new action-card" onClick={() => onNavigate('explorer')} style={{ cursor: 'pointer' }}>
            <div className="stat-card-header">
              <span className="stat-icon docs-icon">📄</span>
              <span className="trend-badge positive">Live</span>
            </div>
            <div className="stat-card-body">
              <span className="stat-label">Documents</span>
              <h2 className="stat-value">{(analytics?.totalDocuments ?? 0).toLocaleString()}</h2>
              <span className="stat-link">Open Repository →</span>
            </div>
          </div>

          <div className="stat-card-new action-card" onClick={() => onNavigate('users')} style={{ cursor: 'pointer' }}>
            <div className="stat-card-header">
              <span className="stat-icon users-icon">👥</span>
              <span className="trend-badge positive">Live</span>
            </div>
            <div className="stat-card-body">
              <span className="stat-label">Users</span>
              <h2 className="stat-value">{(analytics?.totalUsers ?? 0).toLocaleString()}</h2>
              <span className="stat-link">Manage Users →</span>
            </div>
          </div>

          <div className="stat-card-new action-card" onClick={() => onNavigate('chat')} style={{ cursor: 'pointer' }}>
            <div className="stat-card-header">
              <span className="stat-icon queries-icon">💬</span>
              <span className="trend-badge positive">Live</span>
            </div>
            <div className="stat-card-body">
              <span className="stat-label">AI Queries</span>
              <h2 className="stat-value">{(analytics?.totalQueries ?? 0).toLocaleString()}</h2>
              <span className="stat-link">Open AI Chat →</span>
            </div>
          </div>

          <div className="stat-card-new action-card" onClick={() => onNavigate('users')} style={{ cursor: 'pointer' }}>
            <div className="stat-card-header">
              <span className="stat-icon depts-icon">🏢</span>
            </div>
            <div className="stat-card-body">
              <span className="stat-label">Departments</span>
              <h2 className="stat-value">{DEPARTMENTS.length}</h2>
              <span className="stat-link">View all departments →</span>
            </div>
          </div>
        </div>

        <div className="widgets-row">
          <div className="widget-card glass-panel flex-2">
            <div className="widget-header">
              <h3>📈 Recent Activity</h3>
            </div>
            <div className="widget-body">
              <div className="activity-feed">
                {activityRows.map((item) => (
                  <div className="activity-item" key={item.kind}>
                    <div className={`activity-icon-wrapper ${item.kind}`}>{item.icon}</div>
                    <div className="activity-details">
                      <div className="activity-text">{item.text}</div>
                    </div>
                    <div className="activity-meta">
                      <span className={`activity-tag ${item.kind}`}>{item.kind.replace(/-/g, ' ')}</span>
                      <span className="activity-time">{item.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="widget-card glass-panel flex-1">
            <div className="widget-header">
              <h3>⚡ Quick Actions</h3>
            </div>
            <div className="widget-body">
              <div className="quick-actions-grid">
                <div className="action-btn-card purple" onClick={() => onNavigate('explorer')} style={{ cursor: 'pointer' }}>
                  <span className="action-icon">📤</span>
                  <h4>Upload Document</h4>
                  <p>Add new document</p>
                </div>
                <div className="action-btn-card green" onClick={() => onNavigate('users')} style={{ cursor: 'pointer' }}>
                  <span className="action-icon">👤</span>
                  <h4>Add New User</h4>
                  <p>Invite new user</p>
                </div>
                <div className="action-btn-card orange" onClick={() => onNavigate('settings')} style={{ cursor: 'pointer' }}>
                  <span className="action-icon">⚙️</span>
                  <h4>AI Settings</h4>
                  <p>Configure LLMs</p>
                </div>
                <div className="action-btn-card blue" onClick={() => onNavigate('audit')} style={{ cursor: 'pointer' }}>
                  <span className="action-icon">🛡️</span>
                  <h4>View Audit Logs</h4>
                  <p>Track activities</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="widget-card glass-panel mt-20">
          <div className="widget-header flex-between">
            <h3>📁 Recent Documents</h3>
            <span className="view-all-link" onClick={() => onNavigate('explorer')} style={{ cursor: 'pointer' }}>View all documents →</span>
          </div>
          <div className="widget-body table-responsive">
            <table className="dashboard-table">
              <thead>
                <tr>
                  <th>Document Name</th>
                  <th>Department</th>
                  <th>Storage</th>
                  <th>Documents</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {recentRows.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ color: 'var(--text-muted)', textAlign: 'center' }}>No documents yet.</td>
                  </tr>
                ) : (
                  recentRows.map((row) => (
                    <tr key={row.dept}>
                      <td className="font-semibold">{row.dept} repository</td>
                      <td><span className={`dept-badge ${row.dept.toLowerCase()}`}>{row.dept}</span></td>
                      <td>{formatBytes(row.storage)}</td>
                      <td>{row.docs.toLocaleString()}</td>
                      <td className="text-right">→</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="dashboard-sidebar-col">
        <div className="widget-card glass-panel ai-assistant-widget">
          <div className="widget-header">
            <h3 className="gradient-text-purple">✨ Ask AI Assistant</h3>
            <p className="widget-subtitle">Get answers from your company knowledge base instantly.</p>
          </div>
          <div className="widget-body">
            <form
              className="dashboard-chat-box"
              onSubmit={(e) => {
                e.preventDefault();
                setDashboardQuestion('');
              }}
            >
              <input
                type="text"
                placeholder="Type your question here..."
                value={dashboardQuestion}
                onChange={(e) => setDashboardQuestion(e.target.value)}
              />
              <button type="submit" className="chat-send-btn">→</button>
            </form>

            <div className="suggested-questions-container">
              <div className="suggested-header">
                <span>Suggested Questions</span>
                <span className="refresh-suggested">🔄</span>
              </div>
              <div className="suggested-list-new">
                {[
                  'What are the most active departments?',
                  'How many documents are available?',
                  'What file types are most common?',
                ].map((question) => (
                  <div className="suggested-question-item" key={question}>
                    <span>{question}</span>
                    <span className="arrow">→</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="sidebar-link-container">
              <span className="sidebar-link" onClick={() => onNavigate('chat')} style={{ cursor: 'pointer' }}>Open AI Assistant Chat →</span>
            </div>
          </div>
        </div>

        <div className="widget-card glass-panel mt-20">
          <div className="widget-header flex-between">
            <h3>🏢 Department Overview</h3>
            <span className="view-all-link" onClick={() => onNavigate('users')} style={{ cursor: 'pointer' }}>View all →</span>
          </div>
          <div className="widget-body">
            <table className="dashboard-table mini-table">
              <thead>
                <tr>
                  <th>Department</th>
                  <th className="text-right">Users</th>
                  <th className="text-right">Documents</th>
                </tr>
              </thead>
              <tbody>
                {deptRows.map((row) => (
                  <tr key={row.dept}>
                    <td><span className={`dept-badge ${row.dept.toLowerCase()}`}>{row.dept}</span></td>
                    <td className="text-right">{row.users}</td>
                    <td className="text-right">{row.docs}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="table-summary-text">Showing all {DEPARTMENTS.length} departments</div>
          </div>
        </div>
      </div>
    </div>
  );
}
