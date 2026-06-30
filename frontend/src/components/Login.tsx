import React, { useState } from 'react';
import { AlertCircle } from 'lucide-react';

interface LoginProps {
  onLogin: (token: string, user: any) => void;
}

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function Login({ onLogin }: LoginProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) return;
    setError(null);
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim(), password }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || 'Login failed. Please check your credentials.');
      }
      const data = await res.json();
      localStorage.setItem('token', data.token);
      onLogin(data.token, data.user);
    } catch (err: any) {
      setError(err.message || 'Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-wrapper">
      {/* Animated background orbs */}
      <div className="login-bg-orb login-bg-orb-1" />
      <div className="login-bg-orb login-bg-orb-2" />

      <div className="login-card glass-panel">
        {/* Brand header – matches prototype */}
        <div className="brand-header">
          <div className="brand-logo">Q</div>
          <h2>Qualitrix</h2>
          <p>Knowledge Repository &amp; AI Assistant Platform</p>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {error && (
            <div className="login-error">
              <AlertCircle size={15} />
              {error}
            </div>
          )}

          <div className="form-group">
            <label htmlFor="email">Email</label>
            <div className="input-with-icon">
              <span className="icon">✉️</span>
              <input
                id="email"
                type="text"
                className="form-control"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                autoFocus
              />
            </div>
            <span className="input-hint">Use your registered email address</span>
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <div className="input-with-icon">
              <span className="icon">🔒</span>
              <input
                id="password"
                type="password"
                className="form-control"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
              />
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-block"
            disabled={loading || !email.trim() || !password.trim()}
            style={{ padding: '13px', fontSize: '15px', marginTop: '4px' }}
          >
            {loading ? 'Signing in…' : 'Secure Login 🛡️'}
          </button>
        </form>

        <p style={{ marginTop: '20px', textAlign: 'center', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
          Default: admin@qualitrix.com / Admin@2026
        </p>
      </div>
    </div>
  );
}
