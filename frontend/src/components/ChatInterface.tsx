import React, { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, ChevronDown, ChevronUp, FileText, Compass, AlertCircle } from 'lucide-react';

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

interface ChatInterfaceProps {
  activeConvoId: string | null;
  onConversationCreated: (id: string) => void;
}

export default function ChatInterface({ activeConvoId, onConversationCreated }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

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
      const res = await fetch(`${API_URL}/api/conversations/${convoId}`);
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
          headers: { 'Content-Type': 'application/json' },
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

      // 3. Send message to backend
      const res = await fetch(`${API_URL}/api/conversations/${convoId}/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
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
                element.style.borderColor = 'var(--accent-blue)';
                element.style.boxShadow = '0 0 10px rgba(59, 130, 246, 0.4)';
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
    <div className="chat-container">
      {/* Messages Scroll Area */}
      <div className="messages-scroll">
        {messages.length === 0 && !isLoading ? (
          <div className="search-empty" style={{ margin: 'auto' }}>
            <div className="logo-icon" style={{ width: '60px', height: '60px', borderRadius: '14px', fontSize: '1.5rem', marginBottom: '16px' }}>
              R
            </div>
            <div>
              <p style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '1.4rem', color: 'var(--text-primary)' }}>
                Production-Ready RAG Assistant
              </p>
              <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)', marginTop: '8px', maxWidth: '350px', lineHeight: 1.5 }}>
                Upload files (.txt, .docx, .md, .pdf) to feed knowledge base, and ask questions. Llama 3.3 will synthesis answers citing specific pages and sections.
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
              <div className="msg-header">{msg.role === 'user' ? 'You' : 'Assistant (Llama 3.3)'}</div>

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
    </div>
  );
}
