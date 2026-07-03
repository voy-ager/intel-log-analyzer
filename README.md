# Intel Log Analyzer

> RAG-powered firmware failure diagnosis for Intel platform validation engineers at UST Engineering.

---

## The Problem

When a firmware validation test fails, the engineer gets a raw log — hundreds of lines of error codes, stack traces, and hardware states. Diagnosing root cause requires cross-referencing past bugs, reading kernel documentation, and consulting teammates. This takes 2–4 hours per failure.

Intel Log Analyzer does it in under 30 seconds.

---

## What It Does

Paste or upload a failure log. The system runs a 4-node LangGraph pipeline:

1. **Classify** — identifies failure type (PCIe, UEFI, BMC, Memory, RAS, Thermal), component, and severity using pattern matching
2. **Retrieve** — searches a ChromaDB vector store of past Intel firmware failures using sentence embeddings, returning the top 5 most similar historical cases
3. **Analyze** — generates a structured root cause diagnosis grounded in the retrieved cases (Claude API or mock mode)
4. **Draft** — produces a ready-to-file bug report with title, description, affected components, and recommended actions

The engineer reviews the output, edits if needed, and approves. Approved diagnoses are automatically added to the knowledge base — the system improves with every use.

---

## Architecture
React Frontend (TypeScript + Framer Motion)
│
│ REST API
▼
FastAPI Backend
│
├── LangGraph Agent (4 nodes: classify → retrieve → analyze → draft)
├── ChromaDB (vector store, persistent local)
├── Sentence Transformers (all-MiniLM-L6-v2, local embeddings)
├── Anthropic Claude API (diagnosis + report drafting, mock mode available)
└── In-memory history store

---

## RAG Design

The knowledge base ships pre-seeded with 20 real Intel firmware failure cases covering PCIe enumeration timeouts, DDR5 ECC errors, BMC Redfish faults, UEFI NVRAM corruption, RAS machine check errors, Gaudi3 accelerator failures, and thermal events across SPR-HBM and ICX-SP platforms.

Each log is embedded using `all-MiniLM-L6-v2` and stored in ChromaDB with cosine similarity search. When a new log arrives, the top 5 most similar past cases are retrieved and passed to the LLM as grounding context — preventing hallucination and anchoring every diagnosis in real historical data.

Confidence score is computed from retrieval similarity: a 96% similar match produces ~95% confidence. A novel failure with no similar cases produces ~55% confidence, signaling to the engineer that manual investigation is needed.

---

## Tech Stack

**Backend** — Python 3.13, FastAPI, LangGraph, ChromaDB, Sentence Transformers, Anthropic SDK, slowapi

**Frontend** — React 18, TypeScript, Framer Motion, Tailwind CSS, React Query, Zustand

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/voy-ager/intel-log-analyzer.git
cd intel-log-analyzer

# 2. Backend
cd backend
pip install -r requirements.txt

# Create backend/.env
cp .env.example .env  # then edit with your values

# Seed the knowledge base
python reseed.py

# Start the server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8001

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`

---

## Environment Variables

```env
ANTHROPIC_API_KEY=          # Leave empty for mock mode
SECRET_KEY=                 # Min 32 chars, generate with: python -c "import secrets; print(secrets.token_hex(32))"
CHROMA_PERSIST_DIR=         # Absolute path to ChromaDB storage
EMBEDDING_MODEL=all-MiniLM-L6-v2
ENVIRONMENT=development
FRONTEND_URL=http://localhost:5173
```

---
Companion project: [ValReport](https://github.com/voy-ager/firmware-validation-report-engine) — AI-powered firmware validation report generator with human-in-the-loop approval workflow.
