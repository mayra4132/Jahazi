# JAHAZI

## 📖 Overview

Jahazi is a smart tourism mobile application designed to support tourists before and during their visit to Zanzibar. The platform aims to bring travel planning, local service discovery, tourism information, AI assistance and vendor visibility into one centralized mobile experience.

The application will help tourists explore Zanzibar attractions, hotels, restaurants, tours, taxis, events, festivals, and cultural experiences. Users will be able to generate personalized travel plans based on their budget, trip duration, interests, and preferences. Jahazi will also include an AI-powered travel assistant to answer tourism-related questions, suggest places to visit, support translation, and help visitors navigate Zanzibar more confidently.

## Current repository

```text
jahazi/
├── docs/
├── services/
│   └── api/
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

See `services/api/README.md` for local startup and API routes, and `docs/STRUCTURE_AUDIT.md` for the implementation audit.

## Docker

```bash
docker compose up --build
```

The API is served on port `8000`, and the MySQL container is on host port `3306`.
