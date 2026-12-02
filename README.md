# Multimodal Disease Research Intelligence and Literature Explorer

An end-to-end biomedical NLP and multimodal literature intelligence web application. It integrates real-time literature ingestion (PubMed & Europe PMC), multi-modal hybrid retrieval (BM25 + TF-IDF + Sentence Transformers + FAISS), extractive summarization with missing data disclosures, source-grounded RAG research assistance with verifiable paper citations, image-based research exploration (vision embeddings + cross-modal concept ranking), structured paper comparisons, interactive biomedical knowledge graph visualization, and preliminary research gap analysis.

> **Research and Educational Disclaimer:** Experimental system intended strictly for scientific research, literature exploration, and academic analysis. Not a medical diagnosis, clinical decision support, or treatment recommendation system.

---

## Architecture Overview

```mermaid
flowchart TD
  subgraph Frontend ["Frontend (React 19 + TypeScript + Vite)"]
    UI[Web UI / Dashboard / Image Explorer / Knowledge Graph]
  end

  subgraph Backend ["Backend (FastAPI + Uvicorn)"]
    API[REST Endpoints]
    RAG[Extractive RAG Assistant]
    COMP[Paper Comparison Matrix]
    KG[Knowledge Graph Builder]
    GAP[Research Gap Analyzer]
    VIS[Vision Feature Pipeline]
    RET[Hybrid Search Service]
  end

  subgraph Storage ["Storage & Index Layer"]
    DB[(SQLite: Papers, Entities, Edges, History)]
    FAISS[FAISS Vector Index: 384D]
    BM25[BM25 Inverted Index]
    TFIDF[TF-IDF N-Gram Vectorizer]
  end

  subgraph External ["External Repositories & Models"]
    PUB[NCBI PubMed E-Utilities]
    EPMC[Europe PMC REST API]
    HF[Sentence Transformers & CLIP]
  end

  UI <-->|HTTP / REST| API
  API --> RET
  API --> RAG
  API --> COMP
  API --> KG
  API --> GAP
  API --> VIS
  RET --> DB
  RET --> FAISS
  RET --> BM25
  RET --> TFIDF
  VIS --> HF
  RET --> HF
  API --> PUB
  API --> EPMC
```

---

## Key Modules & Capabilities

1. **Dual Literature Ingestion & Deduplication:**
   - Real-time ingestion from **NCBI PubMed** and **Europe PMC**.
   - Multi-tier deduplication by PMID, DOI (case-insensitive), and normalized title matching.
   - Preserves abstract text, publication year, journal, Mesh terms, and external URL citations.

2. **Hybrid Search Pipeline:**
   - **BM25:** Lexical term frequency scoring using `rank-bm25`.
   - **TF-IDF:** Statistical n-gram weighting with sublinear TF scaling.
   - **Semantic:** Dense dense-vector search via `sentence-transformers/all-MiniLM-L6-v2` and FAISS IndexFlatIP.
   - **Hybrid:** Reciprocal Rank Fusion (RRF) and normalized score blending across all retrieval modes.

3. **Image-Based Research Explorer:**
   - Drag-and-drop clinical and scientific image upload (Chest X-rays, Histopathology, Brain MRI, Dermoscopy, General Biomedical).
   - Validation for dimensions, file size, corruption, format (PNG/JPEG), and contrast statistics.
   - Pretrained 512-dimensional feature embedding via vision-language projection.
   - Zero-shot candidate concept ranking across modalities with confidence similarity scores.
   - User editing interface for extracted concepts with manual fallback and cross-modal literature retrieval.

4. **Source-Grounded RAG Research Assistant:**
   - Multi-document extractive answering strictly grounded in indexed abstracts.
   - Every claim in the generated answer text is tied to an inline marker `[i]` mapped to verified database records in `citations` (`paper_id`, `doi`, `pmid`, `title`, `year`).
   - Rejection of hallucination: queries lacking indexed evidence return empty citation lists with explicit insufficient evidence notices.
   - Transparent `missing_information` disclosures (study design, sample sizes, dosage, statistical $p$-values).

5. **Structured Paper Comparison:**
   - Side-by-side matrices comparing 2 to 5 papers across objectives, disease/topic, sample sizes, methodologies, interventions, evaluation metrics, findings, and limitations.
   - Unreported fields are explicitly labeled as `[Not reported in abstract]`.
   - Generates cross-paper synthesis highlighting shared clinical conditions, timeline spans, and study divergence.

6. **Biomedical Knowledge Graph:**
   - Rule-based and pattern-based NER extracting Diseases, Genes/Proteins, Drugs/Chemicals, Symptoms, Processes, and Diagnostics.
   - Verifiable statistical co-occurrence edges pointing to underlying `evidence_paper_ids`.
   - Interactive 1-hop neighbor expansion: queries for concepts like `metformin` or `diabetes` expand to display connected entities, degrees, and graph density.

7. **Preliminary Research Gap Analyzer:**
   - Unsupervised TF-IDF + KMeans clustering to discover literature themes and sparse clusters.
   - Disconnected entity detection identifying conditions without investigated therapeutics in the local index.
   - Detection of divergent or conflicting findings across abstracts with linked positive and critical papers.
   - Clear corpus boundary disclaimers contextualized to indexed publication count.

---

## Windows Prerequisites & Installation

### 1. Prerequisites
- **Operating System:** Windows 10 or Windows 11 (64-bit).
- **Python:** Python 3.11, 3.12, or 3.13 (installed from [python.org](https://www.python.org/downloads/) with *"Add Python to PATH"* enabled).
- **Node.js:** Node.js v20+ and npm (installed from [nodejs.org](https://nodejs.org/)).
- **PowerShell:** PowerShell 5.1+ or PowerShell 7 (Run as Administrator to set script execution policy if needed):
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

### 2. Clone or Navigate to Project
```powershell
cd C:\path\to\NLP_CIE3
```

### 3. Environment Configuration
Copy the template configuration file:
```powershell
Copy-Item .env.example .env
```
Key variables inside `.env`:
- `NCBI_EMAIL`: Contact email required by NCBI PubMed guidelines (e.g., `researcher@example.com`).
- `LITERATURE_REQUEST_TIMEOUT`: HTTP client timeout for remote paper fetches (default: `15.0`).
- `SEMANTIC_MODEL`: Sentence transformer model (default: `sentence-transformers/all-MiniLM-L6-v2`).
- `DATA_DIR`: SQLite and FAISS storage directory (default: `data`).

### 4. Backend Setup
Create and activate a virtual environment, then install dependencies:
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Upgrade pip and install requirements
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> **Windows Note on Python DLLs:** If running external network calls against PubMed or Europe PMC using Python 3.13, ensure Python's DLL directory is accessible in your PowerShell session:
> ```powershell
> $env:PATH = "$env:LOCALAPPDATA\Programs\Python\Python313;$env:LOCALAPPDATA\Programs\Python\Python313\DLLs;$env:PATH"
> ```

### 5. Frontend Setup
In a separate PowerShell terminal:
```powershell
cd frontend
npm install
```

---

## Running the Application

### 1. Seed or Ingest Initial Literature
To populate your local SQLite database and rebuild FAISS/BM25 indexes:
```powershell
# In root directory with .venv activated:
$env:PYTHONPATH="backend"
python scripts\seed_corpus.py
```
*(Alternatively, you can ingest papers dynamically through the **Settings** page in the web UI).*

### 2. Start the Backend API Server
```powershell
$env:PYTHONPATH="backend"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/health`

### 3. Start the Frontend Development Server
In the `frontend` directory:
```powershell
npm run dev
```
Open your browser to: `http://localhost:5173`

---

## Running Verification & Tests

### Backend Test Suite (Pytest)
Run all 43 unit and integration tests:
```powershell
$env:PYTHONPATH="backend"
pytest backend/tests -v
```
All tests verify:
- API endpoints (`/api/health`, `/api/papers/search`, `/api/research/ask`, `/api/research/compare`, `/api/research/gaps`, `/api/knowledge-graph`, `/api/images/analyze`).
- Deduplication by DOI, PMID, and title normalization.
- Hybrid ranking and score fusion across BM25, TF-IDF, and FAISS.
- Biomedical entity extraction and normalization.
- Extractive summarization and missing data labeling.
- Strict citation grounding with no hallucinated references.
- Image preprocessing, validation, embedding generation, and prompt ranking.

### Frontend Type Check & Production Build
```powershell
cd frontend
npm run build
```
Executes `tsc` and Vite production bundling, verifying zero TypeScript or JSX syntax errors.

---

## Project Structure

```text
NLP_CIE3/
├── backend/
│   ├── app/
│   │   ├── api/              # REST routes and dependency injection
│   │   ├── core/             # Configuration settings
│   │   ├── database/         # SQLite session management
│   │   ├── models/           # SQLAlchemy database schemas
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── dashboard/    # Corpus analytics and trends
│   │   │   ├── knowledge_graph/ # Co-occurrence and neighbor expansion
│   │   │   ├── literature/   # PubMed, Europe PMC, normalization
│   │   │   ├── nlp/          # Entity extraction, extractive summarization
│   │   │   ├── research/     # Source-grounded RAG & paper comparison
│   │   │   ├── research_gaps/# KMeans clustering & gap analysis
│   │   │   ├── retrieval/    # BM25, TF-IDF, FAISS, hybrid search
│   │   │   └── vision/       # Preprocessing, CLIP, prompt ranking
│   │   └── utils/            # String normalization, sentence chunking
│   └── tests/                # 43 end-to-end and unit test suites
├── frontend/
│   ├── src/
│   │   ├── components/       # Layout, Navbar, shared UI elements
│   │   ├── pages/            # Dashboard, Search, ImageExplorer, Assistant,
│   │   │                     # Compare, Graph, Gaps, Library, Settings
│   │   └── services/         # Typed API client
│   ├── package.json
│   └── vite.config.ts
├── data/                     # SQLite database and FAISS index files
├── scripts/                  # Corpus seed and retrieval evaluation scripts
├── requirements.txt
└── README.md
```

---

## Troubleshooting Guide

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| `ImportError: DLL load failed while importing _ssl` | Windows Python 3.13 OpenSSL DLL lookup | Prepend Python's root and `DLLs` directory to your PowerShell `$env:PATH`. |
| `[Errno 11001] getaddrinfo failed` | Network connectivity or sandbox restriction | Ensure your machine has active internet access for PubMed / Europe PMC API calls. In sandboxed tools, run with network elevation. |
| `Execution of scripts is disabled on this system` | Windows PowerShell execution policy | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` in PowerShell. |
| `No search results found` | Corpus not yet indexed | Visit **Settings** $\rightarrow$ *Ingest Papers* or run `python scripts/seed_corpus.py`. |
| `Hugging Face model download retry delay` | Offline execution | Models load automatically from cache with `local_files_only=True`. For complete offline runs, set `$env:HF_HUB_OFFLINE="1"`. |
| Frontend `npm run dev` fails to connect to backend | Backend server not running | Ensure `uvicorn` is active on port 8000 before launching Vite. |

---

## License & Attribution

Distributed under the MIT License for educational and academic research. Literature metadata is sourced via public APIs from the National Library of Medicine (NCBI) and the European Bioinformatics Institute (Europe PMC) in accordance with their respective API usage guidelines.
