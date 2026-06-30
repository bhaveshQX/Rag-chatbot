import React, { useState, useEffect } from 'react';
import { Settings, Save, Check, AlertCircle } from 'lucide-react';

interface AISettings {
  id: number;
  provider: string;
  api_key: string | null;
  model: string | null;
  updated_at: string;
}

const PROVIDERS = [
  { value: 'groq', label: 'Groq (Llama)', models: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768'] },
  { value: 'openai', label: 'OpenAI', models: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo'] },
  { value: 'anthropic', label: 'Anthropic (Claude)', models: ['claude-3-5-sonnet-latest', 'claude-3-5-haiku-latest', 'claude-3-opus-20240229'] },
  { value: 'gemini', label: 'Google Gemini', models: ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-2.0-flash'] },
];

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function AdminSettings({ token }: { token: string }) {
  const [settings, setSettings] = useState<AISettings | null>(null);
  const [provider, setProvider] = useState('groq');
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { fetchSettings(); }, []);

  const fetchSettings = async () => {
    try {
      const res = await fetch(`${API_URL}/api/admin/settings`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSettings(data);
        setProvider(data.provider || 'groq');
        setApiKey(data.api_key || '');
        setModel(data.model || '');
      }
    } catch {}
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const res = await fetch(`${API_URL}/api/admin/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ provider, api_key: apiKey || null, model: model || null }),
      });
      if (res.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 3000);
        fetchSettings();
      } else {
        const err = await res.json();
        setError(err.detail || 'Failed to save settings.');
      }
    } catch {
      setError('Network error.');
    } finally {
      setSaving(false);
    }
  };

  const selectedProviderMeta = PROVIDERS.find(p => p.value === provider);

  return (
    <div className="settings-panel">
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
        <Settings size={20} color="var(--accent-blue)" />
        <span style={{ fontFamily: 'var(--font-display)', fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
          AI Configuration
        </span>
      </div>

      <div className="settings-section">
        <div className="settings-section-title">LLM Provider Settings</div>

        {settings && (
          <p style={{ fontSize: '0.78rem', color: 'var(--text-dark)', marginBottom: '16px' }}>
            Last updated: {new Date(settings.updated_at).toLocaleString()}
          </p>
        )}

        {error && (
          <div className="login-error" style={{ marginBottom: '14px' }}>
            <AlertCircle size={14} /> {error}
          </div>
        )}

        <div className="form-field">
          <label className="form-label">Provider</label>
          <select
            className="form-select"
            value={provider}
            onChange={(e) => {
              setProvider(e.target.value);
              const p = PROVIDERS.find(x => x.value === e.target.value);
              setModel(p?.models[0] || '');
            }}
          >
            {PROVIDERS.map(p => <option key={p.value} value={p.value}>{p.label}</option>)}
          </select>
        </div>

        <div className="form-field">
          <label className="form-label">API Key</label>
          <input
            className="form-input"
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={`Enter your ${selectedProviderMeta?.label} API key`}
            autoComplete="off"
          />
          <span style={{ fontSize: '0.72rem', color: 'var(--text-dark)', marginTop: '4px' }}>
            Stored encrypted in database. Leave blank to use .env variable fallback.
          </span>
        </div>

        <div className="form-field">
          <label className="form-label">Model</label>
          <select className="form-select" value={model} onChange={(e) => setModel(e.target.value)}>
            {selectedProviderMeta?.models.map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>

        <button
          className="btn-primary"
          onClick={handleSave}
          disabled={saving}
          style={{ alignSelf: 'flex-start', marginTop: '8px' }}
        >
          {saved ? <><Check size={14} /> Saved!</> : saving ? 'Saving…' : <><Save size={14} /> Save Configuration</>}
        </button>
      </div>

      {/* Info box */}
      <div className="settings-section">
        <div className="settings-section-title">Provider Information</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {PROVIDERS.map(p => (
            <div key={p.value} style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '10px 14px',
              borderRadius: '8px',
              background: provider === p.value ? 'rgba(59,130,246,0.08)' : 'rgba(255,255,255,0.02)',
              border: `1px solid ${provider === p.value ? 'rgba(59,130,246,0.2)' : 'rgba(255,255,255,0.04)'}`,
            }}>
              <span style={{ fontSize: '0.84rem', fontWeight: 500 }}>{p.label}</span>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-dark)' }}>{p.models.length} models</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
