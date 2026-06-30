import React, { useState, useEffect } from 'react';
import {
  Folder, FolderPlus, Upload, Trash2, ChevronRight,
  FileText, AlertTriangle, RefreshCw, Clock, X
} from 'lucide-react';

interface FolderItem {
  id: string;
  name: string;
  parent_folder_id: string | null;
  department: string;
  owner_id: string | null;
  created_at: string;
}

interface DocumentItem {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  version: number;
  parent_folder_id: string | null;
  department: string;
  metadata_info: any;
  created_at: string;
}

interface CurrentUser {
  id: string;
  role: string;
  department: string;
}

const DEPARTMENTS = ['HR', 'TA', 'Presales', 'Sales', 'TCoE', 'Delivery-AiDP', 'Delivery-GTI', 'Delivery-EFS'];
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const FILE_ICONS: Record<string, string> = {
  pdf: '📄', docx: '📝', txt: '📃', md: '📋', markdown: '📋'
};

function formatBytes(bytes: number) {
  if (!bytes) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

export default function FolderExplorer({ token, currentUser }: { token: string; currentUser: CurrentUser }) {
  const [folders, setFolders] = useState<FolderItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [activeFolderId, setActiveFolderId] = useState<string | null>(null);
  const [activeDept, setActiveDept] = useState(currentUser.role === 'admin' ? 'HR' : currentUser.department);
  const [showNewFolderModal, setShowNewFolderModal] = useState(false);
  const [newFolderName, setNewFolderName] = useState('');
  const [versions, setVersions] = useState<{ doc: DocumentItem; list: DocumentItem[] } | null>(null);
  const [uploading, setUploading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const canModify = currentUser.role === 'admin' || (currentUser.role === 'editor' && currentUser.department === activeDept);

  useEffect(() => { loadAll(); }, [activeDept]);
  useEffect(() => { loadDocuments(); }, [activeFolderId, activeDept]);

  const showToast = (msg: string) => { setToast(msg); setTimeout(() => setToast(null), 3000); };

  const headers = { Authorization: `Bearer ${token}` };

  const loadAll = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/folders/`, { headers });
      if (res.ok) setFolders(await res.json());
    } finally { setLoading(false); }
    loadDocuments();
  };

  const loadDocuments = async () => {
    const url = new URL(`${API_URL}/api/documents/`);
    const res = await fetch(url.toString(), { headers });
    if (res.ok) setDocuments(await res.json());
  };

  const visibleFolders = folders
    .filter(f => f.department === activeDept && f.parent_folder_id === (activeFolderId || null));

  const visibleDocs = documents
    .filter(d => d.department === activeDept && d.parent_folder_id === (activeFolderId || null));

  // Build breadcrumb trail
  const buildBreadcrumb = () => {
    const trail: FolderItem[] = [];
    let curr = activeFolderId;
    while (curr) {
      const f = folders.find(x => x.id === curr);
      if (!f) break;
      trail.unshift(f);
      curr = f.parent_folder_id;
    }
    return trail;
  };
  const breadcrumb = buildBreadcrumb();

  const handleCreateFolder = async () => {
    if (!newFolderName.trim()) return;
    try {
      const res = await fetch(`${API_URL}/api/folders/`, {
        method: 'POST',
        headers: { ...headers, 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newFolderName.trim(), department: activeDept, parent_folder_id: activeFolderId }),
      });
      if (res.ok) {
        const f = await res.json();
        setFolders(prev => [...prev, f]);
        setNewFolderName('');
        setShowNewFolderModal(false);
        showToast('Folder created.');
      } else {
        const err = await res.json();
        showToast(`Error: ${err.detail}`);
      }
    } catch { showToast('Network error.'); }
  };

  const handleDeleteFolder = async (f: FolderItem) => {
    if (!confirm(`Delete folder "${f.name}" and all its contents? This cannot be undone.`)) return;
    try {
      const res = await fetch(`${API_URL}/api/folders/${f.id}`, { method: 'DELETE', headers });
      if (res.ok) {
        setFolders(prev => prev.filter(x => x.id !== f.id));
        if (activeFolderId === f.id) setActiveFolderId(f.parent_folder_id);
        loadDocuments();
        showToast('Folder deleted.');
      }
    } catch { showToast('Network error.'); }
  };

  const handleUpload = async (file: File) => {
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    if (activeFolderId) formData.append('parent_folder_id', activeFolderId);
    formData.append('department', activeDept);

    try {
      const res = await fetch(`${API_URL}/api/documents/upload`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });
      if (res.ok) {
        const doc = await res.json();
        setDocuments(prev => [doc, ...prev.filter(d => d.id !== doc.id)]);
        showToast(`Uploaded: ${doc.filename} (v${doc.version})`);
      } else {
        const err = await res.json();
        showToast(`Upload error: ${err.detail}`);
      }
    } catch { showToast('Upload failed.'); } 
    finally { setUploading(false); }
  };

  const handleDeleteDoc = async (doc: DocumentItem) => {
    if (!confirm(`Delete "${doc.filename}" and all its versions?`)) return;
    try {
      const res = await fetch(`${API_URL}/api/documents/${doc.id}`, { method: 'DELETE', headers });
      if (res.ok) {
        setDocuments(prev => prev.filter(d => d.id !== doc.id));
        showToast('Document deleted.');
      }
    } catch { showToast('Network error.'); }
  };

  const loadVersions = async (doc: DocumentItem) => {
    try {
      const res = await fetch(`${API_URL}/api/documents/${doc.id}/versions`, { headers });
      if (res.ok) setVersions({ doc, list: await res.json() });
    } catch { showToast('Failed to load versions.'); }
  };

  const leftFolders = folders.filter(f => f.department === activeDept && !f.parent_folder_id);

  return (
    <div className="explorer-layout">
      {toast && (
        <div style={{ position: 'fixed', bottom: '20px', right: '20px', background: 'rgba(17,24,39,0.95)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '10px', padding: '12px 18px', fontSize: '0.84rem', zIndex: 999, backdropFilter: 'blur(8px)' }}>
          {toast}
        </div>
      )}

      {/* Left: Folder tree */}
      <div className="folder-tree-panel">
        <div className="folder-tree-header">
          <span className="folder-tree-title">Folders</span>
          {canModify && (
            <button className="icon-btn" title="New Folder" onClick={() => { setActiveFolderId(null); setShowNewFolderModal(true); }}>
              <FolderPlus size={15} />
            </button>
          )}
        </div>

        {/* Department selector for admin */}
        {currentUser.role === 'admin' && (
          <select
            className="dept-select"
            style={{ width: '100%', marginBottom: '8px' }}
            value={activeDept}
            onChange={(e) => { setActiveDept(e.target.value); setActiveFolderId(null); }}
          >
            {DEPARTMENTS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>
        )}

        {/* Root level entry */}
        <div
          className={`folder-item ${!activeFolderId ? 'active' : ''}`}
          onClick={() => setActiveFolderId(null)}
        >
          <Folder size={15} color="var(--accent-cyan)" />
          <span style={{ flex: 1 }}>{activeDept} Root</span>
        </div>

        {/* Root folders */}
        {leftFolders.map(f => (
          <FolderTreeNode
            key={f.id}
            folder={f}
            allFolders={folders.filter(x => x.department === activeDept)}
            activeFolderId={activeFolderId}
            onSelect={setActiveFolderId}
            onNewFolder={(parentId) => { setActiveFolderId(parentId); setShowNewFolderModal(true); }}
            onDelete={handleDeleteFolder}
            canModify={canModify}
            indent={1}
          />
        ))}
      </div>

      {/* Right: Content panel */}
      <div className="folder-content-panel">
        {/* Breadcrumb */}
        <div className="folder-breadcrumb">
          <span className="breadcrumb-item" onClick={() => setActiveFolderId(null)}>{activeDept}</span>
          {breadcrumb.map((f, i) => (
            <React.Fragment key={f.id}>
              <ChevronRight size={12} />
              <span
                className={`breadcrumb-item ${i === breadcrumb.length - 1 ? 'current' : ''}`}
                onClick={() => setActiveFolderId(f.id)}
              >
                {f.name}
              </span>
            </React.Fragment>
          ))}
        </div>

        {/* Toolbar */}
        <div className="folder-toolbar">
          <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            {visibleFolders.length} folder(s) · {visibleDocs.length} document(s)
          </span>
          <div style={{ display: 'flex', gap: '8px' }}>
            {canModify && (
              <>
                <button className="btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.78rem', padding: '6px 12px' }}
                  onClick={() => setShowNewFolderModal(true)}>
                  <FolderPlus size={13} /> New Folder
                </button>
                <label style={{ cursor: 'pointer' }}>
                  <input type="file" style={{ display: 'none' }}
                    accept=".pdf,.docx,.txt,.md,.markdown"
                    onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])} />
                  <span className="btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.78rem', padding: '6px 12px' }}>
                    {uploading ? <RefreshCw size={13} style={{ animation: 'spin 1s linear infinite' }} /> : <Upload size={13} />}
                    {uploading ? 'Uploading…' : 'Upload File'}
                  </span>
                </label>
              </>
            )}
          </div>
        </div>

        {/* Content grid */}
        <div className="docs-grid">
          {/* Folders */}
          {visibleFolders.map(f => (
            <div key={f.id} className="doc-card" onClick={() => setActiveFolderId(f.id)}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <div className="doc-card-icon" style={{ background: 'rgba(6,182,212,0.1)' }}>
                  <Folder size={18} color="var(--accent-cyan)" />
                </div>
                <span className="doc-card-name">{f.name}</span>
              </div>
              <div className="doc-card-meta">
                <span>{new Date(f.created_at).toLocaleDateString()}</span>
              </div>
              {canModify && (
                <div className="doc-card-actions">
                  <button className="icon-btn danger" title="Delete folder"
                    onClick={(e) => { e.stopPropagation(); handleDeleteFolder(f); }}>
                    <Trash2 size={13} />
                  </button>
                </div>
              )}
            </div>
          ))}

          {/* Documents */}
          {visibleDocs.map(doc => (
            <div key={doc.id} className="doc-card">
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
                <div className="doc-card-icon" style={{ background: 'rgba(59,130,246,0.1)', fontSize: '1.2rem' }}>
                  {FILE_ICONS[doc.file_type] || '📁'}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="doc-card-name">{doc.filename}</div>
                  <div className="doc-card-meta">
                    <span>{formatBytes(doc.file_size)}</span>
                    <span className={`badge badge-${doc.status}`}>{doc.status}</span>
                    {doc.version > 1 && <span className="version-badge">v{doc.version}</span>}
                  </div>
                </div>
              </div>
              <div className="doc-card-actions">
                {doc.version > 1 && (
                  <button className="icon-btn" title="Version history" onClick={(e) => { e.stopPropagation(); loadVersions(doc); }}>
                    <Clock size={13} />
                  </button>
                )}
                {canModify && (
                  <button className="icon-btn danger" title="Delete document" onClick={(e) => { e.stopPropagation(); handleDeleteDoc(doc); }}>
                    <Trash2 size={13} />
                  </button>
                )}
              </div>
            </div>
          ))}

          {visibleFolders.length === 0 && visibleDocs.length === 0 && (
            <div className="empty-folder">
              <Folder size={40} style={{ opacity: 0.3 }} />
              <p style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Empty</p>
              <p style={{ fontSize: '0.8rem' }}>
                {canModify ? 'Upload files or create folders to get started.' : 'No documents in this location.'}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* New Folder Modal */}
      {showNewFolderModal && (
        <div className="modal-backdrop" onClick={() => setShowNewFolderModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-title"><FolderPlus size={18} color="var(--accent-cyan)" /> New Folder</div>
            <div className="form-field">
              <label className="form-label">Folder Name</label>
              <input
                className="form-input"
                autoFocus
                value={newFolderName}
                onChange={(e) => setNewFolderName(e.target.value)}
                placeholder="e.g. Q3 Reports"
                onKeyDown={(e) => e.key === 'Enter' && handleCreateFolder()}
              />
            </div>
            <div className="modal-actions">
              <button className="btn-secondary" onClick={() => setShowNewFolderModal(false)}>Cancel</button>
              <button className="btn-primary" onClick={handleCreateFolder} disabled={!newFolderName.trim()}>
                Create
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Version History Modal */}
      {versions && (
        <div className="modal-backdrop" onClick={() => setVersions(null)}>
          <div className="modal-card" style={{ width: '520px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-title" style={{ justifyContent: 'space-between' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Clock size={18} color="var(--accent-purple)" /> Version History — {versions.doc.filename}
              </span>
              <button className="icon-btn" onClick={() => setVersions(null)}><X size={16} /></button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '300px', overflowY: 'auto' }}>
              {/* Current version */}
              <div style={{ background: 'rgba(59,130,246,0.08)', border: '1px solid rgba(59,130,246,0.2)', borderRadius: '8px', padding: '12px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 600, fontSize: '0.84rem' }}>v{versions.doc.version} (Current)</span>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{new Date(versions.doc.created_at).toLocaleString()}</span>
              </div>
              {/* Historical versions */}
              {versions.list.length === 0 ? (
                <p style={{ textAlign: 'center', color: 'var(--text-dark)', fontSize: '0.82rem', padding: '16px' }}>No older versions.</p>
              ) : (
                versions.list.map(v => (
                  <div key={v.id} style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid var(--border-light)', borderRadius: '8px', padding: '12px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '0.84rem', color: 'var(--text-muted)' }}>v{v.version}</span>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-dark)' }}>{new Date(v.created_at).toLocaleString()}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Recursive sidebar folder tree node
function FolderTreeNode({
  folder, allFolders, activeFolderId, onSelect, onNewFolder, onDelete, canModify, indent
}: {
  folder: FolderItem;
  allFolders: FolderItem[];
  activeFolderId: string | null;
  onSelect: (id: string) => void;
  onNewFolder: (parentId: string) => void;
  onDelete: (f: FolderItem) => void;
  canModify: boolean;
  indent: number;
}) {
  const children = allFolders.filter(f => f.parent_folder_id === folder.id);

  return (
    <>
      <div
        className={`folder-item ${activeFolderId === folder.id ? 'active' : ''}`}
        style={{ paddingLeft: `${12 + indent * 14}px` }}
        onClick={() => onSelect(folder.id)}
      >
        <Folder size={13} color={activeFolderId === folder.id ? 'var(--accent-blue)' : 'var(--text-dark)'} />
        <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{folder.name}</span>
        {canModify && (
          <div className="folder-item-actions">
            <button className="icon-btn" title="New subfolder" onClick={(e) => { e.stopPropagation(); onNewFolder(folder.id); }}>
              <FolderPlus size={11} />
            </button>
            <button className="icon-btn danger" title="Delete" onClick={(e) => { e.stopPropagation(); onDelete(folder); }}>
              <Trash2 size={11} />
            </button>
          </div>
        )}
      </div>
      {children.map(child => (
        <FolderTreeNode key={child.id} folder={child} allFolders={allFolders}
          activeFolderId={activeFolderId} onSelect={onSelect} onNewFolder={onNewFolder}
          onDelete={onDelete} canModify={canModify} indent={indent + 1} />
      ))}
    </>
  );
}
