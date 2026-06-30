import React, { useState } from 'react';
import { Search, Info, Sliders, FileText } from 'lucide-react';

interface SearchResult {
  chunk_id: string;
  document_id: string;
  document_name: string;
  section_id: string | null;
  section_title: string;
  section_level: number;
  content: string;
  similarity_score: number;
  position: number;
  metadata_info: any;
}

export default function SemanticSearch({ token }: { token?: string }) {
  const [query, setQuery] = useState('');
  const [limit, setLimit] = useState(5);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  const authHeaders: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setIsLoading(true);
    setHasSearched(true);

    try {
      const res = await fetch(`${API_URL}/api/search/?q=${encodeURIComponent(query)}&limit=${limit}`, {
        headers: authHeaders,
      });
      if (res.ok) {
        const data = await res.json();
        setResults(data);
      }
    } catch (err) {
      console.error('Semantic search error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="search-container">
      {/* Search Header Controls */}
      <form className="search-controls" onSubmit={handleSearch}>
        <div className="search-input-wrapper">
          <Search size={18} className="search-icon-inside" />
          <input
            type="text"
            className="search-field"
            placeholder="Search documents semantically... (e.g., What are our growth projections?)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        <div className="search-slider-box">
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span>Retrieve chunks:</span>
            <span className="slider-val">{limit}</span>
          </div>
          <input
            type="range"
            min="1"
            max="15"
            value={limit}
            onChange={(e) => setLimit(parseInt(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent-blue)' }}
          />
        </div>

        <button type="submit" className="search-trigger-btn" disabled={isLoading}>
          {isLoading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {/* Results Viewport */}
      <div className="search-results-scroll">
        {isLoading ? (
          <div className="search-empty">
            <div className="chat-loading">
              <div className="chat-loading-dot"></div>
              <div className="chat-loading-dot"></div>
              <div className="chat-loading-dot"></div>
            </div>
            <p>Querying pgvector index...</p>
          </div>
        ) : results.length === 0 ? (
          <div className="search-empty">
            <Search size={40} style={{ color: 'var(--text-dark)', strokeWidth: 1.5 }} />
            <div>
              <p style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                {hasSearched ? 'No results found' : 'Semantic Search Lab'}
              </p>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '4px', maxWidth: '350px' }}>
                {hasSearched
                  ? 'Your query did not return any chunks. Check if you have uploaded and processed documents.'
                  : 'Enter a conceptual question to see how the mathematical vector embeddings locate relevant text across your entire library.'}
              </p>
            </div>
          </div>
        ) : (
          results.map((res, index) => (
            <div key={res.chunk_id} className="search-card-result">
              <div className="card-result-header">
                <div className="card-result-sources">
                  <FileText size={14} style={{ color: 'var(--accent-cyan)' }} />
                  <span className="source-doc-pill">{res.document_name}</span>
                  <span style={{ color: 'var(--text-dark)' }}>/</span>
                  <span className="source-sec-pill">{res.section_title}</span>
                </div>
                <div className="score-badge">
                  Sim Score: {res.similarity_score.toFixed(4)}
                </div>
              </div>

              <div className="card-result-text">
                {res.content}
              </div>

              {/* Collapsible Metadata info */}
              <details style={{ fontSize: '0.72rem', color: 'var(--text-dark)' }}>
                <summary style={{ cursor: 'pointer', userSelect: 'none', display: 'flex', alignItems: 'center', gap: '4px', fontWeight: 600 }}>
                  <Info size={12} /> Inspect Vector Metadata
                </summary>
                <div style={{ backgroundColor: 'rgba(0,0,0,0.2)', padding: '10px', borderRadius: '6px', marginTop: '6px', border: '1px solid var(--border-light)' }}>
                  <p style={{ marginBottom: '4px' }}><strong>Chunk ID:</strong> {res.chunk_id}</p>
                  <p style={{ marginBottom: '4px' }}><strong>Section ID:</strong> {res.section_id || 'N/A'}</p>
                  <p style={{ marginBottom: '4px' }}><strong>Position index:</strong> {res.position}</p>
                  <p style={{ marginBottom: '4px' }}><strong>File type:</strong> {res.document_name.split('.').pop()}</p>
                  <p style={{ wordBreak: 'break-all' }}><strong>Raw Character range:</strong> {res.metadata_info?.char_start}-{res.metadata_info?.char_end}</p>
                </div>
              </details>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
