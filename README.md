

# COSYS Knowledge Base Agent

An AI-powered knowledge assistant for the COSYS application that leverages Retrieval-Augmented Generation (RAG) to provide accurate answers from application documentation, workflows, test artifacts, and operational knowledge.

## Features

- Intelligent document search
- Context-aware Q&A
- OpenAI integration
- PostgreSQL + pgvector support
- Knowledge retrieval using embeddings
- FastAPI backend
- Next.js frontend
- Extensible architecture for Microsoft Teams integration
- Automation and testing assistance

## Tech Stack

### Backend
- Python
- FastAPI
- PostgreSQL
- pgvector
- OpenAI API

### Frontend
- Next.js
- React
- Tailwind CSS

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

## Setup

### Clone Repository

```bash
git clone https://github.com/vikaschauhan1109/CosysKnowledgeBaseAgent.git
cd CosysKnowledgeBaseAgent
```

### Backend Setup

```bash
python -m venv venv
```

Activate virtual environment:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Configuration

Create a `.env` file and configure:

```env
OPENAI_API_KEY=your_api_key
DATABASE_URL=your_database_connection
```

## Future Enhancements

- Microsoft Teams Integration
- Multi-document knowledge retrieval
- Test case generation
- Automation script generation
- AI-powered document summarization
- QE Copilot capabilities

## Author

Vikas Chauhan