# JAHAZI AI Field Mapping

## Task Information

- Phase: Phase 0 — AI Foundation
- Owner: Maryam Mohammed Khamis
- Status: Ready for Review

## Purpose

This document defines how the current Zanzibar tourism dataset will be used by
the JAHAZI AI system.

The AI must use approved tourism records when answering questions, generating
recommendations, and preparing itineraries. It must not invent missing facts.

## Current Dataset

Primary prototype dataset:

`backend/data/places.json`

The current dataset contains tourism places and attractions in Zanzibar.

## Current Data Fields

| Field | Data Type | Embedded | Filterable | Returned to User | Required | Purpose |
|---|---|---:|---:|---:|---:|---|
| `id` | Integer | No | Yes | Yes | Yes | Connects every AI result to a real dataset record |
| `name` | String | Yes | No | Yes | Yes | Name of the attraction or place |
| `category` | String | Yes | Yes | Yes | Yes | Supports semantic search and category filtering |
| `location` | String | Yes | Yes | Yes | Yes | Supports location-based retrieval and display |
| `description` | String | Yes | No | Yes | Yes | Main semantic content used during retrieval |
| `estimated_cost_tzs` | Integer or null | No | Yes | Yes | No | Supports budget-aware recommendations |
| `budget_level` | String | Yes | Yes | Yes | Yes | Supports low, medium, or future high-budget filtering |
| `interests` | List of strings | Yes | Yes | Yes | Yes | Matches user interests with suitable places |
| `website` | String or null | No | No | Yes | No | Provides an external link when available |
| `source` | String | No | Yes | Optional | Yes | Supports traceability and grounding |

## Fields Used for Embeddings

The first embedding representation should combine:

- `name`
- `category`
- `location`
- `description`
- `budget_level`
- `interests`

Example embedding text:

```text
Name: Jozani Forest
Category: Nature Attraction
Location: Central South Zanzibar
Description: Jozani Forest is a protected forest area known for nature walks,
mangroves and the Zanzibar red colobus monkey.
Budget level: medium
Interests: nature, wildlife, walking, photography

## Prototype-to-Official Backend Schema Mapping

The current AI prototype uses `backend/data/places.json`.

The shared backend defines its official attraction response fields in:

- `backend/backend_lead/app/schemas/attraction.py`
- `backend/backend_lead/docs/contracts/m0-api-contracts.md`
- `backend/backend_lead/docs/database/database_dictionary.md`

The following table explains how the prototype fields relate to the official
backend attraction schema.

| Prototype AI field | Official backend field | Mapping status | AI use |
|---|---|---|---|
| `id` | `id` | Type conversion required | Prototype uses integers, while the official backend uses UUID strings |
| `name` | `name` | Direct mapping | Embedded, displayed and used for grounding |
| No current equivalent | `slug` | Missing from prototype | Returned to frontend but not required for embeddings |
| `category` | `category` | Direct mapping | Embedded and filterable |
| `location` | `area` | Rename required | Embedded, filterable and displayed |
| `description` | `description` | Direct mapping | Main semantic retrieval content |
| `description` | `short_description` | Derived mapping | A shortened version may be returned on attraction cards |
| No current equivalent | `image_url` | Missing from prototype | Display-only field |
| `budget_level` | `price_band` | Rename required | Used for budget filtering |
| `estimated_cost_tzs` | No confirmed official field | Backend decision required | Used by the prototype for budget-aware recommendations |
| `interests` | No confirmed official field | Backend decision required | Used for semantic matching and preference filtering |
| `website` | Not automatically equal to `source_url` | Meaning must be confirmed | A place website and a source URL are different concepts |
| `source` | `source_name` | Rename required | Source traceability |
| No current equivalent | `source_url` | Missing from prototype | Source traceability |
| No current equivalent | `latitude` | Missing from prototype | Future geographic filtering |
| No current equivalent | `longitude` | Missing from prototype | Future geographic filtering |
| No current equivalent | `opening_info` | Missing from prototype | Future itinerary planning |
| No current equivalent | `video_url` | Missing from prototype | Display-only field |
| No current equivalent | `is_active` | Missing from prototype | Determines whether a record may be recommended |

## Official AI Field Groups

### Fields used in embedding text

- `name`
- `category`
- `area`
- `description`
- `price_band`, when useful
- `interests`, if the backend approves an interests or tags field

### Fields used as retrieval filters

- `id`
- `category`
- `area`
- `price_band`
- `is_active`
- `latitude`
- `longitude`
- `interests`, if approved

### Fields used for grounding and traceability

- `id`
- `source_name`
- `source_url`
- Source-record identifiers supplied by the backend

### Fields returned to the frontend

- `id`
- `name`
- `slug`
- `category`
- `area`
- `short_description`
- `description`
- `image_url`
- `price_band`
- `opening_info`
- `video_url`
- `source_url`
- `source_name`

## Data Rules

1. Only active and approved attraction records may be recommended.
2. Every AI result must retain the official attraction ID.
3. A prototype integer ID must not be treated as the final official UUID.
4. `location` must be mapped to the official `area` field.
5. `budget_level` must be mapped to the official `price_band` field.
6. `website` and `source_url` must not be assumed to mean the same thing.
7. Missing opening hours, coordinates, prices and links must not be invented.
8. `estimated_cost_tzs` and `interests` require a decision from the Backend
   and Data teams because they are not currently part of the official
   attraction response schema.

## Decisions Required from the Team

- Where should `interests` or attraction tags be stored?
- Should `estimated_cost_tzs` be added to the database?
- Is `website` a place website, booking URL or source URL?
- Which source-record fields must be attached to vector records?
- Should inactive attractions be excluded before embedding or during retrieval?