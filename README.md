# Multimodal RAG System

A Retrieval-Augmented Generation (RAG) application that lets you upload
documents — PDF, DOCX, TXT, and images via OCR — and ask questions grounded
in their actual content, with every answer traceable back to the exact
chunk it came from. Backend: **FastAPI + LangChain + FAISS**. Frontend:
**React + Vite + Tailwind CSS**.

This document explains not just *how to run it*, but *what each piece does,
what it takes in and returns, and why it was built that way* — the kind of
detail worth knowing before walking into an interview about it.

---

## Table of Contents

1. [What this project actually does](#what-this-project-actually-does)
2. [Architecture at a glance](#architecture-at-a-glance)
3. [Pipeline deep dive - stage by stage](#pipeline-deep-dive---stage-by-stage)
4. [Configuration: what lives in `.env` vs `config.py`, and why](#configuration-what-lives-in-env-vs-configpy-and-why)
5. [API Reference - exact request/response shapes](#api-reference---exact-requestresponse-shapes)
6. [Frontend architecture](#frontend-architecture)
7. [Evaluation methodology](#evaluation-methodology)
8. [Folder structure](#folder-structure)
9. [Installation](#installation)
10. [Running locally](#running-locally)
11. [Deployment](#deployment)
12. [Known limitations & what a real production version would add](#known-limitations--what-a-real-production-version-would-add)
13. [Design decisions summary (interview cheat-sheet)](#design-decisions-summary-interview-cheat-sheet)

---

## What this project actually does

In one sentence: **you upload a file, the system reads its text, breaks it
into small searchable pieces, and later answers your questions by finding
the most relevant pieces and asking an LLM to answer *only* using them** —
not from the LLM's general training data.

This matters because a plain LLM will happily make up an answer that
*sounds* right. RAG (Retrieval-Augmented Generation) forces the LLM to
answer from real, retrievable text, and lets the user check the source.
That's the entire point of the "Source Viewer" panel in the frontend — it's
not a cosmetic feature, it's the actual verification mechanism that makes
this trustworthy.

**What you get back, concretely, from asking a question:**
```json
{
  "answer": "The refund window is 30 days from purchase [Source 1].",
  "sources": [
    {
      "content": "Customers may request a refund within 30 days...",
      "metadata": { "source": "policy.pdf", "file_type": "pdf", "page": 2, "chunk_index": 0 },
      "score": 0.8421
    }
  ],
  "latency_ms": 842.15
}
```
The answer is not just text — it comes with proof.

---

## Architecture at a glance

```
Upload -> Loader Dispatcher -> Chunker -> Embeddings -> FAISS -> Retriever -> Prompt Builder -> LLM -> Answer
```

Every arrow above is a real module boundary in `backend/app/`, not just a
conceptual diagram. Each stage:
- does exactly ONE job,
- takes a well-defined input,
- returns a well-defined output,
- and doesn't know or care how the stage before/after it works internally.

This is what makes the codebase debuggable: if retrieval returns garbage,
the bug is in exactly one of `chunkers/`, `embeddings/`, or
`vectorstore/` - never spread across the whole app.

---

## Pipeline deep dive - stage by stage

### 1. Upload - `api/upload.py`

**Responsibility:** receive a file over HTTP, validate it, hand it to the
pipeline, and return a clean summary.

**Input:** a multipart file upload (PDF, DOCX, TXT, PNG, JPG, or JPEG).

**Output:**
```json
{ "filename": "policy.pdf", "file_type": "pdf", "num_chunks": 14, "status": "success" }
```

**Why it's this thin:** the route itself contains zero parsing logic. It
only calls `validate_file()` -> `save_upload_file()` -> `load_document()` ->
`chunk_documents()` -> `faiss_store.add_documents()`, in that order, and
translates whatever comes back (or whatever exception is raised) into an
HTTP response. That's deliberate - an API layer's job is HTTP concerns
(status codes, request parsing), not business logic. If OCR logic lived
here too, testing or swapping OCR engines would mean touching the API
layer, which should never need to change just because a file parser
changed.

---

### 2. Loader Dispatcher - `loaders/dispatcher.py`

**Responsibility:** decide *which* loader handles a file, based on its extension.

**Input:** a file path, e.g. `uploads/8f2a1c.pdf`.
**Output:** `list[Document]` (LangChain's `Document` class - see below).

**The engineering decision here, explicitly:** without a dispatcher,
`upload.py` would need something like:
```python
if extension == ".pdf": ... 
elif extension == ".docx": ...
elif extension == ".txt": ...
elif extension in (".png", ".jpg", ".jpeg"): ...
```
This is exactly the kind of if/elif chain the architecture spec explicitly
banned, for a good reason: every time you add a new file type, you'd edit
the API route file, which is supposed to be about HTTP, not file formats.
Instead, `dispatcher.py` holds one dictionary:
```python
LOADER_MAP = {
    ".pdf": pdf_loader, ".docx": docx_loader, ".txt": txt_loader,
    ".png": image_loader, ".jpg": image_loader, ".jpeg": image_loader,
}
```
Adding a new file type (say `.csv`) later means: write `csv_loader.py`,
add one line to this dict. Nothing else in the entire codebase changes.
This is the Open/Closed Principle in its simplest possible form - open to
extension, closed to modification - without needing to name-drop design
patterns to justify it.

**Why every loader returns the same `Document` type:** LangChain's
`Document` (`page_content` + `metadata` dict) is reused instead of a custom
class, because the chunker, vector store, and retriever all already know
how to work with it natively. Building a custom `MyDocument` class would
mean writing adapter code at every boundary for no benefit.

---

### 3. Individual Loaders - `loaders/pdf_loader.py`, `docx_loader.py`, `txt_loader.py`, `image_loader.py`

| Loader | Input | Output | Why it's built this way |
|---|---|---|---|
| `pdf_loader.py` | `.pdf` path | One `Document` per page | PDFs have real page boundaries. Keeping one Document per page means `metadata["page"]` survives all the way to the answer, so the Source Viewer can say "page 3", not just "somewhere in this 40-page file". |
| `docx_loader.py` | `.docx` path | One `Document` for the whole file | `.docx` has no reliable page concept at the file-format level (pagination depends on fonts/rendering), so splitting is left entirely to the chunker instead of faking page numbers. |
| `txt_loader.py` | `.txt` path | One `Document` for the whole file | Plain text has no structure to preserve beyond the raw content. |
| `image_loader.py` | `.png`/`.jpg`/`.jpeg` path | One `Document` from OCR text | This is what makes the pipeline "multimodal" - an image is converted to text via Tesseract OCR (through `pytesseract`), and from that point on it flows through the exact same chunk -> embed -> retrieve pipeline as any text file. |

**Why OCR and not a vision-language model:** a VLM (like GPT-4V) would cost
an API call per image and add a second LLM dependency. OCR is local, free,
deterministic, and sufficient for the actual goal here - extracting
readable text from an image (e.g. a scanned receipt or screenshot), not
describing what the image depicts visually.

---

### 4. Chunker - `chunkers/text_chunker.py`

**Responsibility:** split each loaded `Document` into smaller, overlapping pieces.

**Input:** `list[Document]` (from a loader).
**Output:** `list[Document]`, each one a chunk, with metadata copied from the
original PLUS a `chunk_index`.

**Why chunking is necessary at all:** embedding models compress text into a
fixed-size vector. Embed an entire 40-page PDF as one vector, and that
vector becomes a blurry average of everything in the document - a specific
question about page 12 won't match it well. Small, focused chunks let
retrieval find the *specific* paragraph that answers the question.

**Why `RecursiveCharacterTextSplitter` specifically, not a naive fixed-size
split:** a naive splitter cuts every N characters, potentially slicing a
sentence (or a word) in half. `RecursiveCharacterTextSplitter` tries a
priority list of separators - paragraph breaks (`\n\n`), then line breaks
(`\n`), then sentence boundaries (`. `), then words, and only as an
absolute last resort, raw characters. This keeps chunks readable and
semantically coherent, which directly improves both embedding quality and
how good the chunk looks when a user reads it in the Source Viewer.

**Why metadata is copied, not regenerated:** every chunk keeps `source`,
`file_type`, and `page` (if present) from its parent Document, with
`chunk_index` added. This is the mechanism - not a side effect - that lets
metadata survive the entire pipeline: loader -> chunk -> embed -> FAISS ->
retrieved result -> API response -> frontend Source Viewer. If this copy
step didn't happen, the Source Viewer would have no way to say which file
or page an answer came from.

---

### 5. Embeddings - `embeddings/embedder.py`

**Responsibility:** turn text into a fixed-size numeric vector, once per
process (not once per request).

**Input:** a string (either a document chunk or a search query).
**Output:** a `list[float]` vector (384 dimensions for the default BGE/MiniLM models).

**Why BGE (`BAAI/bge-small-en-v1.5`) as the default, not a bigger/fancier
model:** BGE-small was specifically trained for retrieval tasks (it ranks
strongly on the MTEB retrieval benchmark) despite being small enough to run
on CPU with no GPU and no API key. This project also supports swapping to
`sentence-transformers/all-MiniLM-L6-v2` (smaller & faster, but not
retrieval-specialized) purely by changing `EMBEDDING_MODEL` in `.env` - the
code auto-detects which convention to use (see next point), no code changes
needed either way.

**Why there's an `InstructionAwareEmbeddings` wrapper class instead of just
calling `HuggingFaceEmbeddings` directly:** BGE models were trained with a
convention - prefix search *queries* (not stored documents) with the
instruction `"Represent this sentence for searching relevant passages: "`.
This measurably improves retrieval accuracy for BGE, but a non-BGE model
like MiniLM was never trained to expect this string, so blindly applying it
everywhere would only help one model and quietly hurt the other. The
wrapper checks `"bge" in EMBEDDING_MODEL.lower()` and only applies the
prefix when a BGE model is actually configured:
```python
def embed_query(self, text: str) -> list[float]:
    if _is_bge_model():
        text = BGE_QUERY_INSTRUCTION + text
    return super().embed_query(text)
```
Document chunks are never prefixed - only the live query at question time
- because BGE's convention is specifically about signaling "this is a
*query*, not a passage."

**Why the model loads once at import time, not per-request:** loading an
embedding model from disk/HuggingFace takes a few seconds and holds it in
memory. Reloading it on every `/api/upload` or `/api/chat` call would make
every single request slow for no reason. `embedding_model` is a
module-level singleton created once when `embedder.py` is first imported
(at server startup), and every other module (`faiss_store.py`) just reuses
that same object.

---

### 6. Vector Store - `vectorstore/faiss_store.py`

**Responsibility:** the only module that talks to FAISS directly - create,
save, load, and search the index.

**Input:** `list[Document]` (to add) or a query string (to search).
**Output:** for search - `list[(Document, similarity_score)]`, best match first.

**Why FAISS over a managed vector DB (Pinecone, Weaviate, etc.):** FAISS
runs entirely locally, in-process, with zero external service, zero
network calls, and zero additional cost or account setup. For a project
meant to `git clone` -> `pip install` -> run, that's a meaningfully better
default than requiring a third-party account just to try the app. FAISS
also happens to be exactly what the architecture spec called for.

**Why the index is one single global index, not per-user/per-session:**
this keeps the mental model simple - one knowledge base, built from
whatever's been uploaded so far - appropriate for a demo/portfolio project.
A real multi-tenant SaaS product would need per-user namespacing, but that
adds real complexity (isolating one user's documents from another's) that
would obscure the RAG mechanics this project exists to demonstrate.

**Why the index is persisted to disk after every upload, not just kept in
memory:** `_save_index()` runs immediately after `add_documents()`, and
`load_existing_index()` runs once at server startup (see `main.py`'s
`lifespan` function). Without this, restarting the server (e.g. during
development with `--reload`) would silently wipe out every previously
uploaded document, which would be a confusing, invisible data-loss bug.

---

### 7. Retriever - `retrieval/retriever.py`

**Responsibility:** the app's *retrieval policy* - how many chunks to fetch,
and what to do when nothing's indexed yet.

**Input:** a query string, optional `top_k` override.
**Output:** `list[(Document, score)]`.

**Why this is a separate file from `faiss_store.py`, when it's just a thin
wrapper today:** `faiss_store.py` knows *how* to search FAISS mechanically.
`retriever.py` knows *what this app's retrieval policy is* - e.g., raising
a clear `VectorStoreNotReadyError` if nothing's been uploaded yet, instead
of returning a confusing empty answer. If this project later added
re-ranking, metadata filtering (e.g. "only search this file"), or hybrid
keyword+vector search, that logic belongs here, not inside the FAISS
wrapper - keeping the FAISS-specific code untouched and swappable.

---

### 8. Prompt Builder - `llm/prompt_builder.py`

**Responsibility:** turn retrieved chunks + a question into the exact text sent to the LLM.

**Input:** the query string, `list[(Document, score)]` from the retriever.
**Output:** one formatted prompt string.

**Why chunks are numbered (`[Source 1]`, `[Source 2]`, ...) in the prompt:**
the system prompt explicitly instructs the LLM to cite which source number
it used. This isn't just cosmetic - it's what lets a user trust *which
specific chunk* backs a claim in the answer, rather than a vague "based on
the documents."

**Why the system prompt says "answer ONLY from the context, and say so if
you can't":** this is the actual grounding mechanism that separates RAG
from just chatting with an LLM. Without this instruction, the model
happily fills gaps with its own training knowledge, which defeats the
purpose of retrieval entirely - the answer would no longer be verifiably
tied to the user's documents.

---

### 9. LLM Client - `llm/llm_client.py`

**Responsibility:** send the built prompt to an LLM, get text back.

**Input:** a prompt string.
**Output:** the model's answer as plain text.

**Why OpenRouter instead of calling OpenAI/Anthropic directly:**
OpenRouter exposes many different providers (OpenAI, Anthropic, Meta,
Tencent, etc.) through one OpenAI-compatible API. That means the official
`openai` Python SDK can be reused as-is, just pointed at OpenRouter's
`base_url`. Switching the underlying model - from `openai/gpt-4o-mini` to
`anthropic/claude-3.5-haiku` to a free model like `tencent/hy3:free` - is a
one-line `.env` change, never a code change. This was a deliberate
trade-off to keep the LLM layer provider-agnostic.

**Why a low `temperature=0.2`:** grounded, factual answers should be
consistent and literal, not creative. A high temperature would encourage
the model to embellish beyond what the retrieved context actually supports.

**Why broad exception handling here specifically:** the `openai` SDK can
raise several different exception types (auth errors, rate limits,
timeouts, connection errors). Rather than importing and catching each one
individually, every failure is caught and re-raised as one domain-specific
`LLMGenerationError`, so the API layer only ever needs to handle one
predictable exception type.

---

### 10. RAG Pipeline (orchestrator) - `llm/rag_pipeline.py`

**Responsibility:** glue retrieve -> build prompt -> generate answer into one
callable function, `run_rag_query()`.

**Input:** a query string.
**Output:**
```json
{ "answer": "...", "sources": [...], "latency_ms": 842.15 }
```

**Why this file exists at all, when it contains no real logic of its own:**
both `api/chat.py` and `evaluation/evaluator.py` need to run the exact same
sequence of steps. Without this file, that three-step sequence would be
duplicated in two places, and any future change (e.g. adding a re-ranking
step) would need to be made twice and could silently drift out of sync.
This file is pure orchestration - its only job is to make sure both callers
run the identical pipeline. It's also where `latency_ms` is measured,
timing the entire retrieve+generate flow rather than just one piece of it,
because that's the number a user (or the eval suite) actually cares about.

---

## Configuration: what lives in `.env` vs `config.py`, and why

Two very different kinds of "configuration" get conflated a lot, so this
project deliberately separates them:

**`.env`** - values that differ per machine/deployment, or are secrets:
```dotenv
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=tencent/hy3:free
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
CORS_ORIGINS=http://localhost:5173
```
This file is never committed to git. Your laptop, a teammate's laptop, and
the Render production server can all have completely different values here
without touching a single line of code.

**`config.py`** - plain Python constants for values that tune *behavior*,
not *environment* - chunk size, retrieval top-K, upload limits:
```python
CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 50
TOP_K: int = 4
UPLOAD_DIR: str = "uploads"
VECTORSTORE_DIR: str = "vectorstore_data"
MAX_FILE_SIZE_MB: int = 20
ALLOWED_EXTENSIONS: list[str] = [".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"]
LOG_LEVEL: str = "INFO"
```
These rarely need to change between dev and production, so keeping them as
plain constants avoids one extra layer of indirection (`.env` -> parse ->
type-cast -> `settings.X`) for values that are effectively fixed decisions
about how the app behaves, not facts about where it's running.

**Why `pydantic-settings` for the env-backed half at all:** environment
variables are always strings. Without `pydantic-settings`, every module
that reads `os.environ["SOME_VAR"]` would need to remember to manually cast
types, handle missing values, and re-implement defaults. `pydantic-settings`
does all of that once, in one place (`Settings` class), and everything else
in the app imports the already-validated `settings` object instead of
touching `os.environ` directly.

---

## API Reference - exact request/response shapes

### `POST /api/upload`
Multipart file upload. Field name: `file`.
```json
{ "filename": "policy.pdf", "file_type": "pdf", "num_chunks": 14, "status": "success" }
```
`400` if the file type is unsupported, empty, or too large.

### `POST /api/chat`
```json
{ "question": "What is the refund policy?", "top_k": 4 }
```
`top_k` is optional - omit it to use the configured default (`TOP_K` in `config.py`).
```json
{
  "answer": "...",
  "sources": [{ "content": "...", "metadata": {"source": "policy.pdf", "file_type": "pdf", "page": 2, "chunk_index": 0}, "score": 0.84 }],
  "latency_ms": 842.15
}
```
`400` if no documents have been uploaded yet. `502` if the LLM call itself fails.

### `GET /api/evaluate`
Runs the currently active evaluation dataset through retrieval.
```json
{
  "hit_rate": 0.67, "recall_at_k": 0.67, "mrr": 0.5, "avg_latency_ms": 120.4,
  "num_queries": 3,
  "results": [{ "question": "...", "hit": 1.0, "recall": 1.0, "reciprocal_rank": 1.0, "latency_ms": 118.2, "retrieved_sources": ["policy.pdf"] }]
}
```

### `POST /api/evaluate/dataset`
Upload a custom test set (multipart, field name: `file`, must be `.json`):
```json
{ "queries": [{ "question": "What is the refund policy?", "expected_keyword": "refund" }] }
```
Returns `{ "num_queries": 1, "status": "success" }`. `400` if the JSON is malformed or missing required fields.

### `GET /api/evaluate/dataset`
```json
{ "is_custom": true, "num_queries": 1 }
```

### `DELETE /api/evaluate/dataset`
Discards the uploaded dataset, falls back to the shipped sample. Returns the same shape as above.

### `GET /api/health`
```json
{ "status": "ok", "vector_store_ready": true }
```

Full interactive docs (Swagger UI) are auto-generated by FastAPI at `/docs`
once the backend is running - every request/response schema above is also
browsable and testable there live.

---

## Frontend architecture

Same "one responsibility per file" rule applies on the frontend:

| File | Responsibility |
|---|---|
| `api/client.js` | The ONLY file that knows backend URLs/endpoints. Every component imports functions from here instead of calling `axios` directly - one place to update if an endpoint path ever changes. |
| `FileUpload.jsx` | Drag-and-drop/click upload UI + upload status. Doesn't know anything about chunking or FAISS. |
| `ChatWindow.jsx` | Renders message history + input box. Doesn't call the API itself - receives `messages`/`onSend` as props from `App.jsx`, which owns the actual API calls and session state. |
| `MessageBubble.jsx` | Renders one message. For assistant messages, shows a "View sources" button. |
| `SourceViewer.jsx` | Slide-over panel showing the retrieved chunks behind a specific answer - content, filename, page, similarity score. This is the actual trust/verification UI. |
| `ChatHistorySidebar.jsx` | Lists past chat sessions (persisted to `localStorage`, since this is a real standalone app, not a sandboxed artifact). |
| `EvaluationDashboard.jsx` | Triggers `/api/evaluate`, lets you upload/reset a custom test dataset, renders the four metrics + a per-question breakdown table. |
| `LoadingSpinner.jsx` / `ErrorBanner.jsx` | One consistent loading/error UI reused everywhere, instead of every component styling its own. |

**Why `App.jsx` owns session state instead of each component managing its
own:** `ChatHistorySidebar.jsx` needs to read the list of sessions, and
`ChatWindow.jsx` needs to read/append to the active session's messages.
Lifting that state up to the common parent (`App.jsx`) is the standard
React answer to "two sibling components need to share state" - no external
state library needed for an app this size.

---

## Evaluation methodology

The four metrics, and what each one actually tells you:

- **Hit Rate** - for a question, did retrieval find *any* relevant chunk in
  the top-K? A blunt "did retrieval work at all" signal.
- **Recall@K** - what fraction of the relevant chunks that exist were
  actually retrieved in the top-K? Where Hit Rate answers yes/no, Recall
  answers "how much of what mattered did we actually surface."
- **MRR (Mean Reciprocal Rank)** - not just *whether* a relevant chunk was
  found, but *how high up* the ranking it was. A relevant chunk at rank 1
  scores 1.0; at rank 4, it scores 0.25. This rewards good ranking, not just
  eventual retrieval.
- **Latency** - wall-clock time for retrieval, in milliseconds. Answers
  "is this fast enough to feel responsive," a real production concern
  distinct from correctness.

**Why relevance is judged by an `expected_keyword` instead of a hardcoded
chunk ID:** this is a portfolio project without a fixed, permanent corpus -
you upload whatever documents you want, whenever you want. There's no way
to pre-know "chunk #42 is the correct answer" for content that doesn't
exist yet. Instead, each test question defines a keyword that should appear
in a genuinely relevant chunk (e.g. question "What is the refund policy?"
-> `expected_keyword: "refund"`). A retrieved chunk counts as relevant if
that keyword appears in its text or source filename. It's a simpler,
honest proxy for relevance that works against arbitrary user-uploaded
content - not a substitute for human-labeled relevance judgments in a real
production eval, just an approach that makes sense given the constraint.

**Why the eval dataset is uploadable, not hardcoded:** the shipped
`eval_dataset.json` has generic placeholder questions so `/api/evaluate`
works immediately with zero setup. But those questions are meaningless
against *your* uploaded documents. `dataset_manager.py` lets you
`POST /api/evaluate/dataset` your own test questions (validated for the
right shape), which `evaluator.py` then uses automatically instead of the
sample - with a one-click reset back to the default. This turns evaluation
from "a static demo number" into an actual tool you'd use while iterating
on chunk size, top-K, or which embedding model to use.

---

## Folder structure

```
multimodal-rag-app/
+-- backend/
|   +-- app/
|   |   +-- main.py                # FastAPI app entrypoint
|   |   +-- config.py              # Settings (env-backed) + tuning constants
|   |   +-- api/                   # Route handlers (thin, no business logic)
|   |   |   +-- upload.py
|   |   |   +-- chat.py
|   |   |   +-- evaluation.py
|   |   |   +-- health.py
|   |   |   +-- schemas.py         # Pydantic request/response models
|   |   +-- loaders/               # One file per supported file type
|   |   |   +-- dispatcher.py      # Routes a file to the right loader
|   |   |   +-- base_loader.py
|   |   |   +-- pdf_loader.py
|   |   |   +-- docx_loader.py
|   |   |   +-- txt_loader.py
|   |   |   +-- image_loader.py    # OCR via pytesseract
|   |   +-- chunkers/
|   |   |   +-- text_chunker.py    # RecursiveCharacterTextSplitter wrapper
|   |   +-- embeddings/
|   |   |   +-- embedder.py        # Embedding model (loaded once, BGE/MiniLM aware)
|   |   +-- vectorstore/
|   |   |   +-- faiss_store.py     # FAISS index create/save/load/search
|   |   +-- retrieval/
|   |   |   +-- retriever.py       # Top-K retrieval policy
|   |   +-- llm/
|   |   |   +-- prompt_builder.py  # Builds the grounded prompt
|   |   |   +-- llm_client.py      # Calls the LLM via OpenRouter
|   |   |   +-- rag_pipeline.py    # Orchestrates retrieve -> prompt -> LLM
|   |   +-- evaluation/
|   |   |   +-- eval_dataset.json  # Sample eval questions (shipped default)
|   |   |   +-- eval_dataset_custom.json  # Your uploaded dataset (runtime, git-ignored)
|   |   |   +-- dataset_manager.py # Validates/saves uploaded eval datasets
|   |   |   +-- metrics.py         # Hit Rate, Recall@K, MRR functions
|   |   |   +-- evaluator.py       # Runs the eval set end-to-end
|   |   +-- utils/
|   |       +-- logger.py
|   |       +-- exceptions.py
|   |       +-- file_utils.py
|   +-- uploads/                   # Uploaded files land here
|   +-- vectorstore_data/          # Persisted FAISS index
|   +-- requirements.txt
|   +-- .env.example
+-- frontend/
    +-- src/
    |   +-- api/client.js          # All backend API calls in one place
    |   +-- components/
    |   |   +-- FileUpload.jsx
    |   |   +-- ChatWindow.jsx
    |   |   +-- MessageBubble.jsx
    |   |   +-- SourceViewer.jsx
    |   |   +-- ChatHistorySidebar.jsx
    |   |   +-- EvaluationDashboard.jsx
    |   |   +-- LoadingSpinner.jsx
    |   |   +-- ErrorBanner.jsx
    |   +-- App.jsx
    |   +-- main.jsx
    +-- package.json
    +-- .env.example
```

---

## Installation

### Prerequisites
- Python 3.11+
- Node.js 18+
- **Tesseract OCR** installed on your system (required for image uploads):
  - macOS: `brew install tesseract`
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`
  - Windows: install from https://github.com/UB-Mannheim/tesseract/wiki

### 1. Backend setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set OPENROUTER_API_KEY (get one at https://openrouter.ai/keys)
```

### 2. Frontend setup
```bash
cd frontend
npm install
cp .env.example .env
# Default .env already points to http://localhost:8000, only change if needed
```

---

## Running locally

**Backend** (from `backend/`, venv activated):
```bash
uvicorn app.main:app --reload
```
API at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

**Frontend** (from `frontend/`, separate terminal):
```bash
npm run dev
```
React app at `http://localhost:5173`.

Open `http://localhost:5173`, upload a document, and start asking questions.

---

## Deployment

### Backend -> Render
1. Push this repo to GitHub.
2. On [Render](https://render.com), create a new **Web Service**, root
   directory `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add env vars from `backend/.env.example` in Render's dashboard -
   especially `OPENROUTER_API_KEY` and `CORS_ORIGINS` (set to your Vercel URL).
6. Render gives you a public URL like `https://your-app.onrender.com`.

> Render's free tier has an ephemeral filesystem - the FAISS index and
> uploads may be wiped on redeploy/restart. For persistence, attach a
> Render Disk or use S3/an external vector DB.

> Image OCR needs the `tesseract-ocr` system package, which Render's native
> Python runtime doesn't install (only `pip` packages). PDF/DOCX/TXT work
> fine as-is; for image support in production, use Render's Docker runtime
> with a Dockerfile that runs `apt-get install -y tesseract-ocr`.

### Frontend -> Vercel
`frontend/vercel.json` is already included (build command, output
directory, SPA rewrites).
1. On [Vercel](https://vercel.com), import this repo, root directory `frontend`.
2. Framework preset: **Vite**. Build: `npm run build`, output: `dist`.
3. Env var `VITE_API_BASE_URL` -> your Render backend URL.
4. Deploy.

Then update the backend's `CORS_ORIGINS` on Render to include your Vercel
URL, and redeploy the backend.

---

## Known limitations & what a real production version would add

Being upfront about this is more useful than pretending the project has no
edges:

- **One global FAISS index, no multi-tenancy.** Fine for a single-user demo;
  a real product would need per-user/per-workspace index isolation.
- **Ephemeral storage on the free-tier deployment path.** Production would
  need persistent disk or an external vector DB (e.g. pgvector, Pinecone).
- **Keyword-based eval relevance is a proxy, not ground truth.** A real
  production eval pipeline would use human-labeled relevance judgments or a
  fixed, versioned test corpus.
- **No authentication.** Anyone with the URL can upload/query. A real
  deployment needs at minimum an API key or user auth in front of it.
- **Synchronous upload processing.** A very large PDF blocks the request
  until fully chunked and embedded. Production would move this to a
  background job queue (Celery/RQ) with a status-polling endpoint.
- **No re-ranking step.** Retrieval is single-stage vector similarity.
  Production RAG systems often add a cross-encoder re-ranker on top of the
  initial FAISS results to improve precision further.

---

## Design decisions summary (interview cheat-sheet)

- **Loader Dispatcher pattern** - a dictionary mapping extension -> loader
  module, so `upload.py` never has an if/elif chain, and adding a file type
  means adding one line, not touching the API layer.
- **Metadata flows through the entire pipeline** - every chunk keeps
  `source`, `file_type`, `page`, `chunk_index` from load, through chunking,
  embedding, and retrieval - this is what powers the Source Viewer.
- **`RecursiveCharacterTextSplitter`** over naive fixed-size chunking -
  splits on paragraph/sentence boundaries first, only hard-cutting
  characters as a last resort, to keep chunks coherent.
- **BGE embeddings with a conditional instruction wrapper** - applies
  BGE's query-instruction convention only when a BGE model is actually
  configured, so switching to MiniLM (or any other model) via one `.env`
  line doesn't silently apply an instruction that model was never trained on.
- **One shared FAISS index, persisted to disk** - simple by design for a
  single-tenant demo, and survives server restarts because it's saved
  immediately after every upload and reloaded at startup.
- **Custom exceptions over generic try/except** - `UnsupportedFileTypeError`,
  `VectorStoreNotReadyError`, etc. let API routes return the right HTTP
  status and a clear message instead of a generic 500.
- **OpenRouter + the OpenAI SDK** - one-line `.env` model swap across
  providers (OpenAI, Anthropic, Meta, Tencent, ...) with zero code changes.
- **`.env` for secrets/environment, plain constants for tuning knobs** -
  API keys and model choice differ per machine and are sensitive; chunk
  size and top-K are behavioral decisions that rarely change, so they're
  just code, not configuration to keep in sync across environments.
- **Uploadable evaluation dataset** - Hit Rate/Recall@K/MRR/Latency mean
  nothing against a fixed sample once you've uploaded your own content, so
  the eval dataset itself is swappable at runtime via API, not a file you
  have to hand-edit.
