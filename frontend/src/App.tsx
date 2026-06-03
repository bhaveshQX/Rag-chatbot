import React, { useState, useEffect } from 'react';
import { MessageSquare, Folder, Compass, Plus, Trash2, ShieldAlert } from 'lucide-react';
import DocumentManager from './components/DocumentManager';
import SemanticSearch from './components/SemanticSearch';
import ChatInterface from './components/ChatInterface';
import './styles/main.css';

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

export default function App() {
  const [activeTab, setActiveTab] = useState<'chat' | 'documents' | 'search'>('chat');
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvoId, setActiveConvoId] = useState<string | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);

  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

  // Fetch status info
  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_URL}/`);
      if (res.ok) {
        const data = await res.json();
        setSystemStatus(data);
      }
    } catch (err) {
      console.error('System is offline or degraded:', err);
    }
  };

  // Fetch conversations list
  const fetchConversations = async () => {
    try {
      const res = await fetch(`${API_URL}/api/conversations/`);
      if (res.ok) {
        const data = await res.json();
        setConversations(data);
      }
    } catch (err) {
      console.error('Error fetching conversations:', err);
    }
  };

  useEffect(() => {
    fetchStatus();
    fetchConversations();
    // Refresh status and conversations occasionally
    const timer = setInterval(() => {
      fetchStatus();
    }, 10000);
    return () => clearInterval(timer);
  }, []);

  const handleCreateConversation = async () => {
    try {
      const res = await fetch(`${API_URL}/api/conversations/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: 'New Conversation' }),
      });
      if (res.ok) {
        const data = await res.json();
        setConversations((prev) => [data, ...prev]);
        setActiveConvoId(data.id);
        setActiveTab('chat');
      }
    } catch (err) {
      console.error('Error creating conversation:', err);
    }
  };

  const handleDeleteConversation = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm('Delete this conversation history?')) return;

    try {
      const res = await fetch(`${API_URL}/api/conversations/${id}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        setConversations((prev) => prev.filter((c) => c.id !== id));
        if (activeConvoId === id) {
          setActiveConvoId(null);
        }
      }
    } catch (err) {
      console.error('Error deleting conversation:', err);
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar navigation */}
      <div className="sidebar">
        <div className="sidebar-header">
          <div className="logo-icon">R</div>
          <span className="logo-text">Hierarchical RAG</span>
        </div>

        <div className="sidebar-actions">
          <button className="new-chat-btn" onClick={handleCreateConversation}>
            <Plus size={16} /> New Chat
          </button>
        </div>

        {/* Conversations History List */}
        <div className="history-list">
          <div style={{ padding: '0 12px 8px 12px', fontSize: '0.7rem', textTransform: 'uppercase', color: 'var(--text-dark)', fontWeight: 700, letterSpacing: '0.5px' }}>
            Chats History
          </div>
          {conversations.length === 0 ? (
            <div style={{ padding: '12px', textAlign: 'center', fontSize: '0.75rem', color: 'var(--text-dark)' }}>
              No chats recorded.
            </div>
          ) : (
            conversations.map((convo) => (
              <div
                key={convo.id}
                className={`history-item ${activeConvoId === convo.id ? 'active' : ''}`}
                onClick={() => {
                  setActiveConvoId(convo.id);
                  setActiveTab('chat');
                }}
              >
                <div className="history-details">
                  <MessageSquare size={14} style={{ opacity: 0.6 }} />
                  <span className="history-title" title={convo.title}>
                    {convo.title}
                  </span>
                </div>
                <button
                  className="delete-history-btn"
                  onClick={(e) => handleDeleteConversation(e, convo.id)}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))
          )}
        </div>

        {/* Sidebar Footer indicating health state */}
        <div className="sidebar-footer">
          <div className="status-indicator">
            {systemStatus?.database_connected ? (
              <>
                <div className="dot-pulse" />
                <span>RAG DB Connected</span>
              </>
            ) : (
              <>
                <ShieldAlert size={14} style={{ color: 'var(--accent-red)' }} />
                <span style={{ color: 'var(--accent-red)' }}>Connection Degraded</span>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Main View Area */}
      <div className="main-content">
        {/* Navigation bar */}
        <div className="main-header">
          <div className="tabs-navigation">
            <button
              className={`nav-tab ${activeTab === 'chat' ? 'active' : ''}`}
              onClick={() => setActiveTab('chat')}
            >
              <MessageSquare size={16} /> Chat
            </button>
            <button
              className={`nav-tab ${activeTab === 'documents' ? 'active' : ''}`}
              onClick={() => setActiveTab('documents')}
            >
              <Folder size={16} /> Document Manager
            </button>
            <button
              className={`nav-tab ${activeTab === 'search' ? 'active' : ''}`}
              onClick={() => setActiveTab('search')}
            >
              <Compass size={16} /> Semantic Search Lab
            </button>
          </div>

          {systemStatus && (
            <div className="connection-pill">
              {systemStatus.embedding_provider} ({systemStatus.embedding_dimension}d) • {systemStatus.llm_provider}
            </div>
          )}
        </div>

        {/* View panels routing */}
        <div className="tab-panel">
          {activeTab === 'chat' && (
            <ChatInterface
              activeConvoId={activeConvoId}
              onConversationCreated={(id) => {
                setActiveConvoId(id);
                fetchConversations();
              }}
            />
          )}

          {activeTab === 'documents' && <DocumentManager />}

          {activeTab === 'search' && <SemanticSearch />}
        </div>
      </div>
    </div>
  );
}
