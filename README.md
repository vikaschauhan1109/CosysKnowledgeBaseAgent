# COSYS Knowledge Base Agent

An AI-powered assistant for the COSYS application.
This project is currently in active development with a working FastAPI + Next.js foundation for report ingestion, browsing, and chat.

---

## Current Status

### Implemented (Current)
- HTML execution report upload (`.html`, `.htm`, max 30 MB)
- Extraction of execution rows from Status / Timestamp / Details tables
- Extraction and storage of embedded screenshots from report data URLs
- Local document manifest storage and retrieval
- Saved report listing with pagination
- Execution row search (details, timestamp, status text)
- Screenshot viewing per execution step
- Chat endpoint connected to a model gateway API
- Next.js frontend for upload, browsing, and chat

### Planned (Next)
- PostgreSQL integration
- pgvector integration
- Embedding generation and vector retrieval
- Retrieval-augmented chat grounded in uploaded COSYS documents

---

## Tech Stack

### Backend
- Python
- FastAPI
- Pydantic
- Requests
- BeautifulSoup4

### Frontend
- Next.js
- React
- Tailwind CSS

### Planned Data Layer
- PostgreSQL
- pgvector

---

## Project Structure

```text
COSYS-Knowledge-Assistant
├── api/
├── core/
├── database/
├── docs/
├── frontend/
├── schemas/
├── scripts/
├── services/
├── storage/
├── tests/
├── app.py
├── ingest.py
└── requirements.txt
```

---

## Setup

### 1) Clone repository

```bash
git clone https://github.com/vikaschauhan1109/CosysKnowledgeBaseAgent.git
cd CosysKnowledgeBaseAgent
```

### 2) Backend setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3) Frontend setup

```bash
cd frontend
npm install
npm run dev
```

---

## Configuration

Create a `.env` file at project root:

```env
API_URL=https://your-model-gateway-endpoint
API_KEY=your_api_key
MODEL_NAME=your_model_name
```

These names match the current backend config in `core/config.py`.

---

## Run the Application

### Start backend (from project root)

```bash
uvicorn app:app --reload
```

Backend health check:

```text
GET http://127.0.0.1:8000/health
```

### Start frontend (from `frontend/`)

```bash
npm run dev
```

Frontend runs on:

```text
http://localhost:3000
```

---

## API Overview (Current)

- `POST /documents` - Upload and extract HTML execution report
- `GET /documents` - List saved reports (pagination)
- `GET /documents/{document_id}` - Get report summary
- `GET /documents/{document_id}/steps` - Get/search execution rows
- `GET /documents/{document_id}/steps/{step_number}/screenshots/{screenshot_number}` - View screenshot
- `POST /chat` - Ask assistant (currently not retrieval-grounded)

---

## Notes

- Chat currently returns `knowledge_base_connected: false`.
- Uploaded reports are parsed and stored locally.
- Vector retrieval will be connected after PostgreSQL + pgvector setup is complete.

---

## Next Implementation Order

1. Finalize repository structure consistency (backend + frontend)
2. Add retrieval service abstraction (`services/retrieval.py`)
3. Add API and ingestion test coverage (`tests/`)
4. Integrate PostgreSQL models and connection
5. Integrate pgvector embeddings + retrieval into chat flow

---

## Future Enhancements

- Microsoft Teams integration
- Multi-document retrieval
- Test case generation assistance
- Automation script generation
- Document summarization
- QE Copilot capabilities

---

## Author

Vikas Chauhan