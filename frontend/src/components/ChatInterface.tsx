import React, { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, ChevronDown, ChevronUp, AlertCircle, Download, Plus, Trash2 } from 'lucide-react';

interface Chunk {
  id: string;
  document_id: string;
  section_id: string | null;
  content: string;
  token_count: number;
  position: number;
  metadata_info: any;
  created_at: string;
  section?: { title: string; level: number } | null;
  document?: { filename: string } | null;
}

interface Citation {
  id: string;
  message_id: string;
  chunk_id: string;
  relevance_score: number;
  created_at: string;
  chunk?: Chunk | null;
}

interface Message {
  id: string;
  conversation_id: string;
  role: string;
  content: string;
  created_at: string;
  citations: Citation[];
}

interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

interface ChatInterfaceProps {
  activeConvoId: string | null;
  conversations: Conversation[];
  onConversationCreated: (id: string) => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (e: React.MouseEvent, id: string) => void;
  token: string;
  department?: string;
}

export default function ChatInterface({
  activeConvoId,
  conversations,
  onConversationCreated,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  token,
  department = 'Global'
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  const authHeaders = { Authorization: `Bearer ${token}` };

  const handleExport = (format: string) => {
    if (!activeConvoId) return;
    const url = `${API_URL}/api/conversations/${activeConvoId}/export?format=${format}&department=${encodeURIComponent(department)}&token=${encodeURIComponent(token)}`;
    window.open(url, '_blank');
  };

  // Fetch messages when active conversation changes
  useEffect(() => {
    if (activeConvoId) {
      fetchMessages(activeConvoId);
    } else {
      setMessages([]);
    }
    setApiError(null);
  }, [activeConvoId]);

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const fetchMessages = async (convoId: string) => {
    try {
      const res = await fetch(`${API_URL}/api/conversations/${convoId}`, { headers: authHeaders });
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } catch (err) {
      console.error('Failed to fetch messages:', err);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    let convoId = activeConvoId;
    setApiError(null);

    setIsLoading(true);
    const userQuery = inputValue;
    setInputValue('');

    try {
      // 1. Create a conversation if none is active
      if (!convoId) {
        const createRes = await fetch(`${API_URL}/api/conversations/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', ...authHeaders },
          body: JSON.stringify({ title: userQuery.substring(0, 30) + '...' }),
        });

        if (createRes.ok) {
          const newConvo = await createRes.json();
          convoId = newConvo.id;
          onConversationCreated(newConvo.id);
        } else {
          throw new Error('Failed to create chat session.');
        }
      }

      // 2. Optimistically add user message to list
      const tempUserMsg: Message = {
        id: 'temp-user',
        conversation_id: convoId!,
        role: 'user',
        content: userQuery,
        created_at: new Date().toISOString(),
        citations: [],
      };
      setMessages((prev) => [...prev, tempUserMsg]);

      // 3. Send message to backend with department scope
      const res = await fetch(`${API_URL}/api/conversations/${convoId}/messages?department=${encodeURIComponent(department)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders },
        body: JSON.stringify({ content: userQuery }),
      });

      if (res.ok) {
        const botResponse = await res.json();
        // Replace temp and add bot response
        setMessages((prev) => prev.filter((m) => m.id !== 'temp-user').concat([tempUserMsg, botResponse]));
      } else {
        const errDetails = await res.json();
        setApiError(errDetails.detail || 'Failed to generate response.');
        setMessages((prev) => prev.filter((m) => m.id !== 'temp-user'));
        setInputValue(userQuery); // Restore query
      }
    } catch (err: any) {
      setApiError(err.message || 'Network error occurred.');
      setMessages((prev) => prev.filter((m) => m.id !== 'temp-user'));
      setInputValue(userQuery); // Restore query
    } finally {
      setIsLoading(false);
    }
  };

  // Helper component to render the message body with interactive citations
  const MessageContent = ({ content, citations }: { content: string; citations: Citation[] }) => {
    // Compile a mapping of chunk UUIDs to sequential index numbers [1], [2], etc.
    const uuidToNumMap: { [uuid: string]: number } = {};
    let counter = 1;

    citations.forEach((c) => {
      if (c.chunk_id && !uuidToNumMap[c.chunk_id]) {
        uuidToNumMap[c.chunk_id] = counter++;
      }
    });

    // Regular expression to match inline [Source ID: <uuid>] tags
    const citationRegex = /\[Source ID:\s*([a-fA-F0-9\-]{36})\]/g;

    // Split the text by regex and insert buttons for the matches
    const parts = [];
    let lastIndex = 0;
    let match;

    // Reset regex index
    citationRegex.lastIndex = 0;

    while ((match = citationRegex.exec(content)) !== null) {
      const matchIndex = match.index;
      const citationUuid = match[1];

      // Add text before the match
      if (matchIndex > lastIndex) {
        parts.push(content.substring(lastIndex, matchIndex));
      }

      // Add citation button
      const sourceNum = uuidToNumMap[citationUuid];
      if (sourceNum) {
        parts.push(
          <span
            key={`cite-${matchIndex}`}
            className="citation-pill"
            title="Click to view reference details below"
            onClick={() => {
              const element = document.getElementById(`ref-drawer-${citationUuid}`);
              if (element) {
                element.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                element.style.borderColor = 'var(--primary)';
                element.style.boxShadow = '0 0 10px rgba(16, 185, 129, 0.4)';
                setTimeout(() => {
                  element.style.borderColor = 'rgba(255,255,255,0.03)';
                  element.style.boxShadow = 'none';
                }, 2000);
              }
            }}
          >
            [{sourceNum}]
          </span>
        );
      } else {
        // Fallback if UUID doesn't map (though it should)
        parts.push(<span key={`cite-fallback-${matchIndex}`} style={{ color: 'var(--text-dark)' }}>[*]</span>);
      }

      lastIndex = citationRegex.lastIndex;
    }

    // Add trailing text
    if (lastIndex < content.length) {
      parts.push(content.substring(lastIndex));
    }

    return (
      <div className="msg-body">
        {parts.length === 0 ? (
          <p style={{ whiteSpace: 'pre-wrap' }}>{content}</p>
        ) : (
          <p style={{ whiteSpace: 'pre-wrap' }}>
            {parts}
          </p>
        )}
      </div>
    );
  };

  // Assistant citations collapsible drawer
  const MessageCitationsDrawer = ({ citations }: { citations: Citation[] }) => {
    const [isOpen, setIsOpen] = useState(false);
    if (!citations || citations.length === 0) return null;

    // Deduplicate citations by chunk_id
    const uniqueCitations: Citation[] = [];
    const seen = new Set();

    citations.forEach((c) => {
      if (c.chunk_id && !seen.has(c.chunk_id)) {
        seen.add(c.chunk_id);
        uniqueCitations.push(c);
      }
    });

    const uuidToNumMap: { [uuid: string]: number } = {};
    let counter = 1;
    uniqueCitations.forEach((c) => {
      uuidToNumMap[c.chunk_id] = counter++;
    });

    return (
      <div className="citations-wrapper">
        <button className="citations-toggle" onClick={() => setIsOpen(!isOpen)}>
          {isOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          <span>{isOpen ? 'Hide Source Contexts' : `Show Source Contexts (${uniqueCitations.length})`}</span>
        </button>

        {isOpen && (
          <div className="citations-list">
            {uniqueCitations.map((cite) => {
              const chunk = cite.chunk;
              const sourceNum = uuidToNumMap[cite.chunk_id];
              const docName = chunk?.document?.filename || 'Unknown Document';
              const sectionName = chunk?.section?.title || 'General Content';

              return (
                <div key={cite.id} id={`ref-drawer-${cite.chunk_id}`} className="citation-ref-item" style={{ transition: 'all 0.4s' }}>
                  <div className="citation-ref-header">
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="citation-pill" style={{ margin: 0 }}>[{sourceNum}]</span>
                      <span className="ref-source-name">{docName}</span>
                      <span style={{ color: 'var(--text-dark)' }}>/</span>
                      <span className="ref-source-name" style={{ color: 'var(--text-muted)' }}>{sectionName}</span>
                    </div>
                    <span className="ref-score">Cosine Sim: {cite.relevance_score.toFixed(4)}</span>
                  </div>
                  <div className="ref-text">
                    {chunk?.content || '[Context snippet text missing]'}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="chatbot-layout">
      <aside className="chatbot-sidebar">
        <button className="new-chat-btn" onClick={onNewChat}>
          <Plus size={15} /> New Chat
        </button>

        <div className="chat-sessions-history">
          <span className="sec-label">Chat History</span>
          <div className="history-list chat-history-list">
            {conversations.length === 0 ? (
              <div className="chat-history-empty">No chats yet.</div>
            ) : (
              conversations.map((convo) => (
                <div
                  key={convo.id}
                  className={`history-item ${activeConvoId === convo.id ? 'active' : ''}`}
                  onClick={() => onSelectConversation(convo.id)}
                >
                  <div className="history-details">
                    <MessageSquare size={13} style={{ opacity: 0.5, flexShrink: 0 }} />
                    <span className="history-title" title={convo.title}>{convo.title}</span>
                  </div>
                  <button
                    className="delete-history-btn"
                    onClick={(e) => onDeleteConversation(e, convo.id)}
                    title="Delete chat"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </aside>

      <section className="chat-container">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', padding: '12px 20px', borderBottom: '1px solid var(--border-light)', background: 'rgba(255,255,255,0.01)', flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <MessageSquare size={16} color="var(--accent-blue)" />
            <span style={{ fontSize: '0.84rem', fontWeight: 600 }}>
              {activeConvoId ? 'Active Chat Session' : 'AI Assistant Chat'}
            </span>
          </div>
          {activeConvoId && (
          <div style={{ display: 'flex', gap: '8px' }}>
            <button className="btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.74rem', padding: '5px 10px', height: '28px' }}
              onClick={() => handleExport('docx')}>
              <Download size={12} /> DOCX
            </button>
            <button className="btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.74rem', padding: '5px 10px', height: '28px' }}
              onClick={() => handleExport('pptx')}>
              <Download size={12} /> Slides
            </button>
            <button className="btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.74rem', padding: '5px 10px', height: '28px' }}
              onClick={() => handleExport('qualitrix')}>
              <Download size={12} /> Brand Standard
            </button>
          </div>
          )}
        </div>
        {/* Messages Scroll Area */}
        <div className="messages-scroll">
        {messages.length === 0 && !isLoading ? (
          <div className="search-empty" style={{ margin: 'auto' }}>
            <div className="logo-icon" style={{ width: '60px', height: '60px', borderRadius: '14px', fontSize: '1.5rem', marginBottom: '16px' }}>
              Q
            </div>
            <div>
              <p style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, fontSize: '1.4rem', color: 'var(--text-primary)' }}>
                Qualitrix AI Knowledge Assistant
              </p>
              <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)', marginTop: '8px', maxWidth: '380px', lineHeight: 1.5 }}>
                Ask questions grounded in your company's verified documents. Answers are cited directly from indexed sources.
              </p>
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`message-bubble ${msg.role === 'user' ? 'message-user' : 'message-assistant'
                }`}
            >
              <div className="msg-header">{msg.role === 'user' ? 'You' : `Assistant · ${department === 'Global' ? 'All Departments' : department}`}</div>

              {/* Message Content Parser */}
              <MessageContent content={msg.content} citations={msg.citations} />

              {/* Citations Drawer */}
              {msg.role === 'assistant' && <MessageCitationsDrawer citations={msg.citations} />}
            </div>
          ))
        )}

        {/* Loading Indicator */}
        {isLoading && (
          <div className="message-bubble message-assistant">
            <div className="msg-header">Assistant (Llama 3.3)</div>
            <div className="chat-loading">
              <div className="chat-loading-dot"></div>
              <div className="chat-loading-dot"></div>
              <div className="chat-loading-dot"></div>
            </div>
          </div>
        )}

        {apiError && (
          <div style={{ alignSelf: 'center', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.25)', color: 'var(--accent-red)', padding: '12px 18px', borderRadius: '8px', fontSize: '0.8rem', display: 'flex', gap: '8px', alignItems: 'center', marginTop: '10px' }}>
            <AlertCircle size={16} /> {apiError}
          </div>
        )}

        <div ref={messagesEndRef} />
        </div>

        {/* Input Prompt bar */}
        <form onSubmit={handleSendMessage} className="chat-input-bar">
        <textarea
          className="chat-input-field"
          placeholder="Ask a question about the uploaded documents... (Shift+Enter for newline)"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSendMessage(e);
            }
          }}
        />
        <button type="submit" className="send-msg-btn" disabled={!inputValue.trim() || isLoading}>
          <Send size={18} />
        </button>
        </form>
      </section>
    </div>
  );
}
