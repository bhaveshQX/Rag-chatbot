# Hierarchical Retrieval-Augmented Generation (RAG) Application

A production-ready RAG application featuring a FastAPI backend, a React/Vite/TS frontend, and a PostgreSQL database with the `pgvector` extension. 

The application utilizes a **hierarchical data mapping** to trace vector chunks back to their parent sections, headers, or pages, providing clear, traceable citations in conversational synthesis.

---

## Technical Architecture

### 1. The Hierarchical Data Model
We maintain structural connections across three distinct layers:
- **Documents**: Stores file characteristics, statuses, version indexes, and version-lineage connections (`parent_document_id`).
- **Sections**: Preserves the structural layout (e.g., Markdown headers like H1/H2, Word paragraph structures, or PDF page divisions). Sections support self-referential relations (`parent_section_id`) to model document trees.
- **Chunks**: The leaf-node text fragments that are embedded. Each chunk references both its parent `document_id` and the immediate `section_id` it was extracted from, enabling accurate visual citations.

### 2. The Retrieval & Chat Pipeline
- **Parsing & Chunking**: When a document is uploaded, it is parsed by format-specific readers (supporting `.pdf`, `.docx`, `.md`, and `.txt`). The text is partitioned respecting section boundaries (chunks don't overlap across different sections/pages) and sent to the database.
- **Vector Indexing**: Text chunks are embedded using **SentenceTransformers** (`all-MiniLM-L6-v2`, 384 dimensions) locally inside the container (no keys needed!) or **OpenAI embeddings** (`text-embedding-3-small`, 1536 dimensions) if configured.
- **Semantic Search**: Retrieval queries utilize the `pgvector` cosine distance operator (`<=>`) to fetch context chunks with similarity scores.
- **Answer Synthesis**: Context chunks are packed into a prompt with unique inline citation IDs. **Groq's Llama 3.3 (70b-versatile)** model parses the prompt, generates a comprehensive answer, and references the source IDs. The database records citation associations for auditability.

---

## Quick Start Setup

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed on your machine.

### Step 1: Clone & Configure Keys
Create a `.env` file in the root workspace folder (or modify the pre-created `.env`):
```ini
# Core LLM API Key (Provide this to enable Llama 3.3 chat answers)
GROQ_API_KEY=your-groq-api-key-here

# Embedding settings (Set 'local' to use HuggingFace sentence-transformers out-of-the-box)
EMBEDDING_PROVIDER=local
```

*Note: If no `GROQ_API_KEY` is provided, the application runs in a mock-demo mode. It will parse and embed documents, perform actual pgvector semantic queries, and return mock RAG summaries explaining what details were fetched. This allows offline dry-running.*

### Step 2: Spin Up Containers
From the root workspace directory, run:
```bash
docker-compose up --build
```
This builds and starts three services:
1. `db`: PostgreSQL 16 image compiling the `pgvector` extension.
2. `backend`: FastAPI API server on `http://localhost:8000`. Runs Alembic database schema migrations automatically on boot.
3. `frontend`: React/TypeScript SPA running on `http://localhost:5173`.

---

## Verifying the Features

1. **Document Management**: Open `http://localhost:5173`, click **Document Manager** tab. Upload a test PDF, Markdown, or Docx file. Inspect the **Context Extraction Tree** to see the hierarchy of sections, headers, and text chunks generated in the database.
2. **Semantic Search Lab**: Click **Semantic Search Lab** tab, select the max number of chunks to retrieve, and type a query. You will see similarity scores and can expand the JSON metadata to inspect page/position offsets.
3. **Chat**: Click **Chat** tab, type questions. Llama 3.3 will reply with inline citation pills like `[1]`, which link to the collapsible **Source Contexts** below, highlighting the exact chunk retrieved from the database.
