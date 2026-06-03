import React, { useState, useEffect, useRef } from 'react';
import { Upload, FileText, Trash2, Folder, ChevronDown, ChevronRight, Server, FileCode, CheckCircle, AlertTriangle, Play } from 'lucide-react';

interface Section {
  id: string;
  document_id: string;
  parent_section_id: string | null;
  title: string;
  level: number;
  position: number;
  metadata_info: any;
  created_at: string;
}

interface Chunk {
  id: string;
  document_id: string;
  section_id: string | null;
  content: string;
  token_count: number;
  position: number;
  metadata_info: any;
  created_at: string;
}

interface Document {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  version: number;
  parent_document_id: string | null;
  metadata_info: any;
  created_at: string;
  updated_at: string;
}

interface DocumentDetails extends Document {
  sections: Section[];
  chunks: Chunk[];
}

export default function DocumentManager() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [docDetails, setDocDetails] = useState<DocumentDetails | null>(null);
  const [isDragActive, setIsDragActive] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

  // Fetch all documents
  const fetchDocuments = async () => {
    try {
      const res = await fetch(`${API_URL}/api/documents/`);
      if (res.ok) {
        const data = await res.json();
        setDocuments(data);
      }
    } catch (err) {
      console.error('Error fetching documents:', err);
    }
  };

  // Poll for document statuses if any is "processing"
  useEffect(() => {
    fetchDocuments();
  }, []);

  useEffect(() => {
    const hasProcessing = documents.some((d) => d.status === 'processing');
    if (hasProcessing) {
      const interval = setInterval(() => {
        fetchDocuments();
        // If the selected document is processing, refresh its details too
        if (selectedDocId) {
          fetchDocDetails(selectedDocId);
        }
      }, 2000);
      return () => clearInterval(interval);
    }
  }, [documents, selectedDocId]);

  // Fetch detailed view of a document
  const fetchDocDetails = async (id: string) => {
    try {
      const res = await fetch(`${API_URL}/api/documents/${id}`);
      if (res.ok) {
        const data = await res.json();
        setDocDetails(data);
      }
    } catch (err) {
      console.error('Error fetching document details:', err);
    }
  };

  useEffect(() => {
    if (selectedDocId) {
      fetchDocDetails(selectedDocId);
    } else {
      setDocDetails(null);
    }
  }, [selectedDocId]);

  // Handle file upload
  const handleUpload = async (files: FileList) => {
    setUploadError(null);
    const file = files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch(`${API_URL}/api/documents/upload`, {
        method: 'POST',
        body: formData,
      });

      if (res.ok) {
        const newDoc = await res.json();
        setDocuments((prev) => [newDoc, ...prev]);
        setSelectedDocId(newDoc.id);
      } else {
        const errorData = await res.json();
        setUploadError(errorData.detail || 'Failed to upload document.');
      }
    } catch (err) {
      setUploadError('Network error uploading document.');
      console.error(err);
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setIsDragActive(true);
    } else if (e.type === 'dragleave') {
      setIsDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleUpload(e.dataTransfer.files);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this document? All chunks will be purged.')) return;

    try {
      const res = await fetch(`${API_URL}/api/documents/${id}`, { method: 'DELETE' });
      if (res.ok) {
        setDocuments((prev) => prev.filter((d) => d.id !== id));
        if (selectedDocId === id) {
          setSelectedDocId(null);
          setDocDetails(null);
        }
      }
    } catch (err) {
      console.error('Failed to delete document:', err);
    }
  };

  // Format bytes
  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  // Hierarchical node renderer for sections and their chunks
  const renderTree = (sections: Section[], chunks: Chunk[]) => {
    // 1. Group sections by parent_section_id
    const sectionsByParent: { [key: string]: Section[] } = {};
    const rootSections: Section[] = [];

    sections.forEach((sec) => {
      if (sec.parent_section_id) {
        if (!sectionsByParent[sec.parent_section_id]) {
          sectionsByParent[sec.parent_section_id] = [];
        }
        sectionsByParent[sec.parent_section_id].push(sec);
      } else {
        rootSections.push(sec);
      }
    });

    // 2. Group chunks by section_id
    const chunksBySection: { [key: string]: Chunk[] } = {};
    const orphanedChunks: Chunk[] = [];

    chunks.forEach((chunk) => {
      if (chunk.section_id) {
        if (!chunksBySection[chunk.section_id]) {
          chunksBySection[chunk.section_id] = [];
        }
        chunksBySection[chunk.section_id].push(chunk);
      } else {
        orphanedChunks.push(chunk);
      }
    });

    // Component representing a section node
    const SectionNode = ({ section }: { section: Section }) => {
      const [isOpen, setIsOpen] = useState(true);
      const subSecs = sectionsByParent[section.id] || [];
      const secChunks = chunksBySection[section.id] || [];
      const hasChildren = subSecs.length > 0 || secChunks.length > 0;

      return (
        <div className="tree-node-section">
          <div className="tree-node-header" onClick={() => setIsOpen(!isOpen)}>
            {hasChildren ? (
              isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />
            ) : (
              <Play size={8} style={{ margin: '0 4px', opacity: 0.3 }} />
            )}
            <Folder size={14} style={{ color: 'var(--accent-cyan)', opacity: 0.8 }} />
            <span className="tree-node-title">
              {section.title} <span style={{ fontSize: '0.65rem', color: 'var(--text-dark)' }}>[lvl {section.level}]</span>
            </span>
          </div>

          {isOpen && hasChildren && (
            <div style={{ paddingLeft: '8px' }}>
              {/* Sub sections */}
              {subSecs.map((sub) => (
                <SectionNode key={sub.id} section={sub} />
              ))}
              {/* Section chunks */}
              {secChunks.length > 0 && (
                <div className="tree-node-chunks">
                  {secChunks.map((chunk) => (
                    <div key={chunk.id} className="tree-chunk-item">
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px', fontSize: '0.65rem', color: 'var(--accent-purple)', fontWeight: 600 }}>
                        <span>CHUNK #{chunk.position + 1}</span>
                        <span>{chunk.token_count} TOKENS</span>
                      </div>
                      {chunk.content}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      );
    };

    return (
      <div>
        {rootSections.map((sec) => (
          <SectionNode key={sec.id} section={sec} />
        ))}
        
        {orphanedChunks.length > 0 && (
          <div className="tree-node-section">
            <div className="tree-node-header">
              <span className="tree-node-title" style={{ color: 'var(--text-muted)' }}>Uncategorized Chunks</span>
            </div>
            <div className="tree-node-chunks" style={{ marginLeft: '12px' }}>
              {orphanedChunks.map((chunk) => (
                <div key={chunk.id} className="tree-chunk-item">
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px', fontSize: '0.65rem', color: 'var(--text-muted)' }}>
                    <span>CHUNK #{chunk.position + 1}</span>
                    <span>{chunk.token_count} TOKENS</span>
                  </div>
                  {chunk.content}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="doc-manager-grid">
      {/* Upload and list panel */}
      <div className="card-panel">
        <h2 className="card-title">
          <Upload size={20} style={{ color: 'var(--accent-blue)' }} /> Document Repository
        </h2>

        {/* Drag and Drop zone */}
        <div
          className={`dropzone-container ${isDragActive ? 'drag-active' : ''}`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            className="file-input-hidden"
            accept=".pdf,.docx,.txt,.md,.markdown"
            onChange={(e) => e.target.files && handleUpload(e.target.files)}
          />
          <div className="upload-icon-wrapper">
            <Upload size={28} />
          </div>
          <div>
            <p className="dropzone-title">Drag & drop your document here</p>
            <p className="dropzone-sub">Supports PDF, DOCX, TXT, or Markdown</p>
          </div>
        </div>

        {uploadError && (
          <div style={{ color: 'var(--accent-red)', fontSize: '0.8rem', marginTop: '10px', display: 'flex', gap: '6px', alignItems: 'center' }}>
            <AlertTriangle size={14} /> {uploadError}
          </div>
        )}

        {/* Document List */}
        <div className="doc-list-scroll">
          {documents.length === 0 ? (
            <div style={{ textAlign: 'center', color: 'var(--text-dark)', marginTop: '40px', fontSize: '0.9rem' }}>
              No documents uploaded yet.
            </div>
          ) : (
            documents.map((doc) => (
              <div
                key={doc.id}
                className={`doc-list-item ${selectedDocId === doc.id ? 'selected' : ''}`}
                onClick={() => setSelectedDocId(doc.id)}
              >
                <div className="doc-info">
                  <FileText size={18} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
                  <div className="doc-meta">
                    <span className="doc-name" title={doc.filename}>{doc.filename}</span>
                    <div className="doc-details">
                      <span>{formatBytes(doc.file_size)}</span>
                      <span>•</span>
                      <span className={`badge badge-${doc.status}`}>{doc.status}</span>
                    </div>
                  </div>
                </div>
                <button className="delete-doc-btn" onClick={(e) => handleDelete(e, doc.id)}>
                  <Trash2 size={16} />
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Hierarchical outline viewer panel */}
      <div className="card-panel">
        <h2 className="card-title">
          <Server size={20} style={{ color: 'var(--accent-cyan)' }} /> Context Extraction Tree
        </h2>

        <div className="tree-container">
          {!selectedDocId ? (
            <div className="tree-empty">
              <FileCode size={40} style={{ color: 'var(--text-dark)', strokeWidth: 1.5 }} />
              <div>
                <p style={{ fontWeight: 600, color: 'var(--text-primary)' }}>No Document Selected</p>
                <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '4px' }}>Select an uploaded document to inspect its parsed section hierarchies and vector chunks.</p>
              </div>
            </div>
          ) : docDetails ? (
            docDetails.status === 'processing' ? (
              <div className="tree-empty">
                <div className="chat-loading" style={{ marginBottom: '10px' }}>
                  <div className="chat-loading-dot"></div>
                  <div className="chat-loading-dot"></div>
                  <div className="chat-loading-dot"></div>
                </div>
                <p style={{ fontWeight: 500 }}>Vectorizing & Structuring...</p>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>Generating SentenceTransformer embeddings and resolving sections tree.</p>
              </div>
            ) : docDetails.status === 'failed' ? (
              <div className="tree-empty" style={{ color: 'var(--accent-red)' }}>
                <AlertTriangle size={32} />
                <p style={{ fontWeight: 600 }}>Extraction Failed</p>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px', maxWidth: '300px' }}>
                  Error: {docDetails.metadata_info?.error || 'Unknown parsing exception.'}
                </p>
              </div>
            ) : (
              <div>
                <div style={{ marginBottom: '14px', borderBottom: '1px solid var(--border-light)', paddingBottom: '12px' }}>
                  <p style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--accent-cyan)' }}>{docDetails.filename}</p>
                  <div style={{ display: 'flex', gap: '16px', fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '6px' }}>
                    <span>Sections: {docDetails.metadata_info?.total_sections || 0}</span>
                    <span>Chunks: {docDetails.metadata_info?.total_chunks || 0}</span>
                    <span>Dimension: {docDetails.metadata_info?.embedding_dimension || 0}</span>
                  </div>
                </div>
                {renderTree(docDetails.sections, docDetails.chunks)}
              </div>
            )
          ) : (
            <div className="tree-empty">
              <p style={{ fontSize: '0.85rem' }}>Loading extraction data...</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
