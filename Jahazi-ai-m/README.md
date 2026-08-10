# Jahazi AI - Tourism Intelligence Module

An AI-powered tourism assistant for Zanzibar that helps tourists discover attractions, receive recommendations, and generate travel itineraries using Retrieval-Augmented Generation (RAG).

## Current Features

- FastAPI backend
- Structured Zanzibar tourism dataset
- ChromaDB semantic search
- Retrieval-Augmented Generation (RAG)
- Gemini AI integration
- Tourism recommendation engine
- Budget-aware itinerary planner
- English and Swahili support (initial version)
- Source-aware responses

## Project Structure

```
Jahazi-ai-m/
│
├── backend/
│   ├── data/
│   ├── database/
│   ├── scripts/
│   ├── services/
│   └── main.py
│
├── frontend/
│
├── .env.example
└── README.md
```

Install Python dependencies from the repository root using the single
`requirements.txt` file:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Technologies

- Python
- FastAPI
- ChromaDB
- Google Gemini API
- JSON (temporary dataset)
- MySQL (planned)

## Current AI Workflow

```
User Question
      ↓
FastAPI Backend
      ↓
Retrieve Relevant Tourism Information
      ↓
Structured Tourism Data + ChromaDB
      ↓
Gemini AI
      ↓
Grounded Response
```

## Planned Features

- MySQL integration
- User profiles
- Conversation memory
- Hotel recommendation engine
- Interactive map support
- Booking links
- Live tourism information
- Advanced itinerary optimisation

