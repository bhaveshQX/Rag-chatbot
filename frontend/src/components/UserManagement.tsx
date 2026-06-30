import React, { useState, useEffect } from 'react';
import { Users, Plus, Trash2, Edit2, X, Check } from 'lucide-react';

interface User {
  id: string;
  email: string;
  username: string;
  role: string;
  department: string;
  created_at: string;
}

interface CurrentUser {
  id: string;
  role: string;
  department: string;
}

const DEPARTMENTS = ['HR', 'TA', 'Presales', 'Sales', 'TCoE', 'Delivery-AiDP', 'Delivery-GTI', 'Delivery-EFS'];
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const ROLE_COLORS: Record<string, string> = {
  admin: 'admin',
  editor: 'editor',
  user: 'user',
};

function UserModal({
  editUser,
  currentUser,
  onSave,
  onClose,
}: {
  editUser: Partial<User> | null;
  currentUser: CurrentUser;
  onSave: (data: any) => void;
  onClose: () => void;
}) {
  const [email, setEmail] = useState(editUser?.email ?? '');
  const [username, setUsername] = useState(editUser?.username ?? '');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState(editUser?.role ?? 'user');
  const [dept, setDept] = useState(editUser?.department ?? (currentUser.role === 'editor' ? currentUser.department : 'HR'));

  const isEdit = !!editUser?.id;

  const handleSave = () => {
    const payload: any = { email, username, role, department: dept };
    if (!isEdit || password) payload.password = password;
    onSave(payload);
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-title">
          <Users size={18} color="var(--accent-blue)" />
          {isEdit ? 'Edit User' : 'Create User'}
        </div>

        <div className="form-field">
          <label className="form-label">Email</label>
          <input className="form-input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="user@company.com" />
        </div>

        <div className="form-field">
          <label className="form-label">Username</label>
          <input className="form-input" value={username} onChange={(e) => setUsername(e.target.value)} placeholder="john_doe" />
        </div>

        <div className="form-field">
          <label className="form-label">{isEdit ? 'New Password (leave blank to keep)' : 'Password'}</label>
          <input className="form-input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" />
        </div>

        <div className="form-field">
          <label className="form-label">Role</label>
          <select className="form-select" value={role} onChange={(e) => setRole(e.target.value)}>
            {currentUser.role === 'admin' && <option value="admin">Admin</option>}
            <option value="editor">Editor</option>
            <option value="user">User</option>
          </select>
        </div>

        <div className="form-field">
          <label className="form-label">Department</label>
          <select
            className="form-select"
            value={dept}
            onChange={(e) => setDept(e.target.value)}
            disabled={currentUser.role === 'editor'}
          >
            {DEPARTMENTS.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>

        <div className="modal-actions">
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" onClick={handleSave} disabled={!email || !username || (!isEdit && !password)}>
            <Check size={14} /> {isEdit ? 'Save Changes' : 'Create User'}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function UserManagement({ token, currentUser }: { token: string; currentUser: CurrentUser }) {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalUser, setModalUser] = useState<Partial<User> | null | undefined>(undefined);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => { fetchUsers(); }, []);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3000);
  };

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/admin/users`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) setUsers(await res.json());
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (data: any) => {
    const isEdit = !!modalUser?.id;
    const url = isEdit ? `${API_URL}/api/admin/users/${modalUser!.id}` : `${API_URL}/api/admin/users`;
    const method = isEdit ? 'PUT' : 'POST';

    try {
      const res = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(data),
      });
      if (!res.ok) {
        const err = await res.json();
        showToast(`Error: ${err.detail}`);
        return;
      }
      setModalUser(undefined);
      showToast(isEdit ? 'User updated.' : 'User created.');
      fetchUsers();
    } catch {
      showToast('Network error.');
    }
  };

  const handleDelete = async (user: User) => {
    if (!confirm(`Delete user ${user.username}? This cannot be undone.`)) return;
    try {
      const res = await fetch(`${API_URL}/api/admin/users/${user.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setUsers((prev) => prev.filter((u) => u.id !== user.id));
        showToast('User deleted.');
      } else {
        const err = await res.json();
        showToast(`Error: ${err.detail}`);
      }
    } catch {
      showToast('Network error.');
    }
  };

  return (
    <div className="admin-panel">
      {toast && (
        <div style={{ position: 'fixed', bottom: '20px', right: '20px', background: 'rgba(17,24,39,0.95)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '10px', padding: '12px 18px', fontSize: '0.84rem', color: 'var(--text-primary)', zIndex: 999, backdropFilter: 'blur(8px)' }}>
          {toast}
        </div>
      )}

      <div className="admin-section-header">
        <div className="admin-section-title">
          <Users size={20} color="var(--accent-blue)" />
          User Management
        </div>
        <button className="btn-primary" onClick={() => setModalUser({})}>
          <Plus size={14} /> Add User
        </button>
      </div>

      {loading ? (
        <div className="chat-loading" style={{ justifyContent: 'center', padding: '40px' }}>
          <div className="chat-loading-dot" />
          <div className="chat-loading-dot" />
          <div className="chat-loading-dot" />
        </div>
      ) : (
        <div style={{ overflow: 'auto', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-light)' }}>
          <table className="user-table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Email</th>
                <th>Role</th>
                <th>Department</th>
                <th>Joined</th>
                <th style={{ width: '80px' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.length === 0 ? (
                <tr><td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '32px' }}>No users found.</td></tr>
              ) : (
                users.map((user) => (
                  <tr key={user.id}>
                    <td style={{ fontWeight: 600 }}>{user.username}</td>
                    <td style={{ color: 'var(--text-muted)' }}>{user.email}</td>
                    <td><span className={`role-badge ${ROLE_COLORS[user.role] || 'user'}`}>{user.role}</span></td>
                    <td>{user.department}</td>
                    <td style={{ color: 'var(--text-dark)', fontSize: '0.76rem' }}>
                      {new Date(user.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                        <button className="icon-btn" title="Edit" onClick={() => setModalUser(user)}>
                          <Edit2 size={13} />
                        </button>
                        <button className="icon-btn danger" title="Delete" onClick={() => handleDelete(user)}
                          disabled={user.id === currentUser.id}>
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {modalUser !== undefined && (
        <UserModal
          editUser={modalUser}
          currentUser={currentUser}
          onSave={handleSave}
          onClose={() => setModalUser(undefined)}
        />
      )}
    </div>
  );
}
