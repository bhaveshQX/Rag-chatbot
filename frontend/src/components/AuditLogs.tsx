import React, { useState, useEffect } from 'react';
import { Shield, Clock } from 'lucide-react';

interface AuditLog {
  id: string;
  user_id: string | null;
  username: string;
  action: string;
  detail: string | null;
  timestamp: string;
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function getActionClass(action: string) {
  const a = action.toLowerCase();
  if (a.includes('login')) return 'login';
  if (a.includes('upload')) return 'upload';
  if (a.includes('delete')) return 'delete';
  return 'default';
}

export default function AuditLogs({ token }: { token: string }) {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => { fetchLogs(); }, []);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/admin/audit-logs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) setLogs(await res.json());
    } finally { setLoading(false); }
  };

  const filtered = logs.filter(l =>
    !search ||
    l.username.toLowerCase().includes(search.toLowerCase()) ||
    l.action.toLowerCase().includes(search.toLowerCase()) ||
    (l.detail || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="admin-panel">
      <div className="admin-section-header">
        <div className="admin-section-title">
          <Shield size={20} color="var(--accent-purple)" />
          Audit Logs
        </div>
        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <input
            className="form-input"
            style={{ padding: '7px 12px', fontSize: '0.8rem', width: '220px' }}
            placeholder="Search logs…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button className="btn-secondary" onClick={fetchLogs} style={{ padding: '7px 14px', fontSize: '0.8rem' }}>
            Refresh
          </button>
        </div>
      </div>

      <div style={{ border: '1px solid var(--border-light)', borderRadius: 'var(--radius-md)', overflow: 'hidden' }}>
        {/* Header */}
        <div className="audit-log-row" style={{ background: 'rgba(255,255,255,0.02)', fontWeight: 700, fontSize: '0.7rem', color: 'var(--text-dark)', textTransform: 'uppercase', letterSpacing: '0.4px', borderBottom: '1px solid var(--border-light)' }}>
          <span>Timestamp</span>
          <span>User</span>
          <span>Action</span>
          <span>Detail</span>
        </div>

        {loading ? (
          <div className="chat-loading" style={{ padding: '40px', justifyContent: 'center' }}>
            <div className="chat-loading-dot" />
            <div className="chat-loading-dot" />
            <div className="chat-loading-dot" />
          </div>
        ) : filtered.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-dark)', fontSize: '0.84rem' }}>
            {search ? 'No matching logs.' : 'No audit logs recorded yet.'}
          </div>
        ) : (
          <div style={{ maxHeight: '500px', overflow: 'auto' }}>
            {filtered.map(log => (
              <div key={log.id} className="audit-log-row">
                <span style={{ color: 'var(--text-dark)', display: 'flex', alignItems: 'center', gap: '5px' }}>
                  <Clock size={11} />
                  {new Date(log.timestamp).toLocaleString()}
                </span>
                <span style={{ fontWeight: 600 }}>{log.username}</span>
                <span>
                  <span className={`audit-action-chip ${getActionClass(log.action)}`}>
                    {log.action.replace(/_/g, ' ')}
                  </span>
                </span>
                <span style={{ color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={log.detail || ''}>
                  {log.detail || '—'}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <p style={{ fontSize: '0.72rem', color: 'var(--text-dark)', textAlign: 'right' }}>
        Showing {filtered.length} of {logs.length} log entries
      </p>
    </div>
  );
}
