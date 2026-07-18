# Multimodal RAG System

A production-style Retrieval-Augmented Generation (RAG) application that lets you
upload documents (PDF, DOCX, TXT, and images via OCR) and ask questions grounded
in their content. Built with **FastAPI + LangChain + FAISS** on the backend and
**React + Vite + Tailwind CSS** on the frontend.

This project is intentionally built with simple, readable code - no unnecessary
abstractions or design patterns - so it's easy to read end-to-end and easy to
explain in an interview.

---

## How it works (pipeline)

```
Upload → Loader Dispatcher → Chunker → Embeddings → FAISS → Retriever → Prompt Builder → LLM → Answer
```

1. **Upload** - user uploads a file through the React frontend.
2. **Loader Dispatcher** - routes the file to the correct loader based on its
   extension (PDF / DOCX / TXT / image), so there's never an if/else chain in
   the API layer.
3. **Chunker** - splits extracted text into overlapping chunks using
   LangChain's `RecursiveCharacterTextSplitter`, preserving metadata
   (source filename, file type, page number, chunk index) on every chunk.
4. **Embeddings** - each chunk is embedded locally using a BGE
   (`BAAI/bge-small-en-v1.5`) embedding model - no external API key required
   for this step.
5. **FAISS** - embeddings are stored in a FAISS vector index, persisted to
   disk so it survives a server restart.
6. **Retriever** - given a question, fetches the top-K most similar chunks.
7. **Prompt Builder** - formats the retrieved chunks into a numbered context
   block and a grounded instruction ("answer only from this context").
8. **LLM** - the prompt is sent to an LLM through **OpenRouter** (OpenAI-compatible
   API), which can point at any model OpenRouter supports.
9. **Answer** - returned to the frontend along with the exact source chunks
   used, so the user can verify where the answer came from.

---

## Folder structure

```
multimodal-rag-app/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app entrypoint
│   │   ├── config.py              # All settings, loaded from .env
│   │   ├── api/                   # Route handlers (thin, no business logic)
│   │   │   ├── upload.py
│   │   │   ├── chat.py
│   │   │   ├── evaluation.py
│   │   │   ├── health.py
│   │   │   └── schemas.py         # Pydantic request/response models
│   │   ├── loaders/                # One file per supported file type
│   │   │   ├── dispatcher.py       # Routes a file to the right loader
│   │   │   ├── pdf_loader.py
│   │   │   ├── docx_loader.py
│   │   │   ├── txt_loader.py
│   │   │   └── image_loader.py     # OCR via pytesseract
│   │   ├── chunkers/
│   │   │   └── text_chunker.py     # RecursiveCharacterTextSplitter wrapper
│   │   ├── embeddings/
│   │   │   └── embedder.py         # BGE embedding model (loaded once)
│   │   ├── vectorstore/
│   │   │   └── faiss_store.py      # FAISS index create/save/load/search
│   │   ├── retrieval/
│   │   │   └── retriever.py        # Top-K retrieval policy
│   │   ├── llm/
│   │   │   ├── prompt_builder.py    # Builds the grounded prompt
│   │   │   ├── llm_client.py        # Calls the LLM via OpenRouter
│   │   │   └── rag_pipeline.py      # Orchestrates retrieve -> prompt -> LLM
│   │   ├── evaluation/
│   │   │   ├── eval_dataset.json    # Sample eval questions (shipped default)
│   │   │   ├── eval_dataset_custom.json  # Your uploaded dataset (created at runtime, git-ignored)
│   │   │   ├── dataset_manager.py   # Validates/saves uploaded eval datasets
│   │   │   ├── metrics.py           # Hit Rate, Recall@K, MRR functions
│   │   │   └── evaluator.py         # Runs the eval set end-to-end
│   │   └── utils/
│   │       ├── logger.py
│   │       ├── exceptions.py
│   │       └── file_utils.py
│   ├── uploads/                    # Uploaded files land here
│   ├── vectorstore_data/           # Persisted FAISS index
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── api/client.js           # All backend API calls in one place
    │   ├── components/
    │   │   ├── FileUpload.jsx
    │   │   ├── ChatWindow.jsx
    │   │   ├── MessageBubble.jsx
    │   │   ├── SourceViewer.jsx
    │   │   ├── ChatHistorySidebar.jsx
    │   │   ├── EvaluationDashboard.jsx
    │   │   ├── LoadingSpinner.jsx
    │   │   └── ErrorBanner.jsx
    │   ├── App.jsx
    │   └── main.jsx
    ├── package.json
    └── .env.example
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
# Now edit .env and set OPENROUTER_API_KEY (get one at https://openrouter.ai/keys)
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

**Backend** (from the `backend/` folder, with your venv activated):
```bash
uvicorn app.main:app --reload
```
This starts the API at `http://localhost:8000`. Interactive API docs are
available at `http://localhost:8000/docs`.

**Frontend** (from the `frontend/` folder, in a separate terminal):
```bash
npm run dev
```
This starts the React app at `http://localhost:5173`.

Open `http://localhost:5173` in your browser, upload a document, and start
asking questions.

---

## Configuration (environment variables)

All configuration lives in `.env` files - nothing is hardcoded in the code.

**backend/.env**
| Variable | Description | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | *(required)* |
| `OPENROUTER_BASE_URL` | OpenRouter API base URL | `https://openrouter.ai/api/v1` |
| `OPENROUTER_MODEL` | Model ID to use for generation | `openai/gpt-4o-mini` |
| `EMBEDDING_MODEL` | HuggingFace embedding model (BGE or MiniLM etc.) | `BAAI/bge-small-en-v1.5` |
| `CHUNK_SIZE` | Characters per chunk | `500` |
| `CHUNK_OVERLAP` | Overlap between chunks | `50` |
| `TOP_K` | Number of chunks retrieved per query | `4` |
| `UPLOAD_DIR` | Where uploaded files are saved | `uploads` |
| `VECTORSTORE_DIR` | Where the FAISS index is saved | `vectorstore_data` |
| `MAX_FILE_SIZE_MB` | Max upload size | `20` |
| `ALLOWED_EXTENSIONS` | Comma-separated allowed file types | `.pdf,.docx,.txt,.png,.jpg,.jpeg` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173` |

**frontend/.env**
| Variable | Description | Default |
|---|---|---|
| `VITE_API_BASE_URL` | URL of the backend API | `http://localhost:8000` |

---

## Evaluation

The `/api/evaluate` endpoint (and the **Evaluation** tab in the UI) runs a set
of test questions through retrieval and reports:

- **Hit Rate** - did retrieval find *any* relevant chunk for the question?
- **Recall@K** - what fraction of relevant chunks were retrieved in the top K?
- **MRR (Mean Reciprocal Rank)** - how high up the ranking was the first
  relevant chunk?
- **Latency** - how long retrieval took, in milliseconds.

The project ships with a small generic sample dataset
(`backend/app/evaluation/eval_dataset.json`) so `/api/evaluate` works out of
the box. Because this is a portfolio project without a fixed corpus, each
question defines an `expected_keyword` - a word that should appear in a
genuinely relevant chunk, instead of hardcoding a specific chunk ID.

**To test against your own documents**, upload a custom test dataset from the
Evaluation tab (or via `POST /api/evaluate/dataset`) instead of editing the
sample file directly. Expected JSON shape:

```json
{
  "queries": [
    { "question": "What is the refund policy?", "expected_keyword": "refund" },
    { "question": "How long is the warranty?", "expected_keyword": "warranty" }
  ]
}
```

Once uploaded, `/api/evaluate` automatically uses your dataset instead of the
sample - use the **Reset to sample** button (or `DELETE /api/evaluate/dataset`)
to go back to the shipped default. The uploaded file is saved to
`backend/app/evaluation/eval_dataset_custom.json`, which is git-ignored since
it's runtime data, not source code.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/upload` | Upload and index a file |
| `POST` | `/api/chat` | Ask a question, get a grounded answer + sources |
| `GET`  | `/api/evaluate` | Run the evaluation suite |
| `POST` | `/api/evaluate/dataset` | Upload a custom evaluation dataset (.json) |
| `GET`  | `/api/evaluate/dataset` | Check which dataset is active and how many questions it has |
| `DELETE` | `/api/evaluate/dataset` | Discard the custom dataset, fall back to the shipped sample |
| `GET`  | `/api/health` | Health check |

Full interactive documentation (Swagger UI) is auto-generated by FastAPI at
`/docs` once the backend is running.

---

## Deployment

### Backend → Render

1. Push this repo to GitHub.
2. On [Render](https://render.com), create a new **Web Service** and point it
   at your repo, with root directory set to `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables from `backend/.env.example` in Render's
   dashboard (Environment tab) - especially `OPENROUTER_API_KEY` and
   `CORS_ORIGINS` (set this to your deployed Vercel frontend URL).
6. Render gives your backend a public URL like
   `https://your-app.onrender.com`.

> Note: Render's free tier has an ephemeral filesystem, meaning the FAISS
> index and uploaded files may be wiped on redeploy/restart. For a persistent
> production setup, attach a Render Disk (or use S3/an external vector DB).

> Note: image OCR needs the `tesseract-ocr` system package, which Render's
> native Python runtime does not install for you (only `pip` packages from
> `requirements.txt`). PDF/DOCX/TXT uploads work fine as-is; if you also need
> image uploads in production, switch the backend service to Render's Docker
> runtime with a Dockerfile that runs `apt-get install -y tesseract-ocr`.

### Frontend → Vercel

A `frontend/vercel.json` is already included (build command, output directory,
and SPA rewrites so React Router-style refreshes don't 404).

1. On [Vercel](https://vercel.com), import this repo and set the root
   directory to `frontend`.
2. Framework preset: **Vite**.
3. Build command: `npm run build`, output directory: `dist`.
4. Add an environment variable `VITE_API_BASE_URL` pointing to your Render
   backend URL (e.g. `https://your-app.onrender.com`).
5. Deploy. Vercel gives you a public URL for the frontend.

Once both are deployed, update the backend's `CORS_ORIGINS` env var on Render
to include your Vercel frontend URL, then redeploy the backend so it accepts
requests from it.

---

## Design notes / interview talking points

- **Loader Dispatcher pattern**: `loaders/dispatcher.py` maps file extensions
  to loader modules, so `api/upload.py` never contains an if/elif chain for
  file types. Adding a new file type means adding one line to a dictionary.
- **Metadata flows through the whole pipeline**: every chunk keeps its
  `source`, `file_type`, `page`, and `chunk_index` from the moment it's
  loaded, through chunking, embedding, and retrieval - which is what powers
  the Source Viewer in the frontend.
- **One shared FAISS index**: kept simple on purpose (a single global index
  persisted to disk) rather than per-user or per-session indexes, since this
  is a demo/portfolio project, not a multi-tenant SaaS product.
- **Custom exceptions over generic try/except**: `utils/exceptions.py`
  defines specific exception types (e.g. `UnsupportedFileTypeError`), so API
  routes can return the right HTTP status code and a clear message instead of
  a generic 500 error.
- **OpenRouter for the LLM**: using the OpenAI-compatible SDK pointed at
  OpenRouter means switching models is a one-line `.env` change, not a code
  change.
