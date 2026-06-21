# AI-Powered Bus Ticketing System

A production-grade Bus Ticketing System featuring an AI-powered natural language search engine, built as a technical interview demo. This project showcases clean FastAPI architecture, SQLAlchemy atomic transactions, and explainable AI query intent extraction.

---

## 1. System Architecture

```
[React Frontend] ───────── HTTP ─────────▶ [FastAPI Backend] ───────── ORM ─────────▶ [SQLite DB]
(Vite + Axios)                             (Python 3.12)            (SQLAlchemy)     (Local Dev)
                                                │
                                                └───── SDK ─────▶ [OpenAI API] (gpt-3.5-turbo)
                                                                 (NL Intent Extraction)
```

---

## 2. Technical Choices & Reasoning

- **FastAPI**: Chosen over Flask for its native asynchronous support (`async/await`), out-of-the-box OpenAPI (Swagger) documentation at `/docs`, and automatic type validation using Pydantic v2.
- **SQLAlchemy ORM**: Restricts SQL injection vulnerability by parameterizing queries. Makes the application database-agnostic, enabling SQLite for simple local development and PostgreSQL in production without code changes.
- **Alembic**: Provides database migration versioning. Avoids direct schema manipulation and records structural modifications in clean versioned scripts.
- **JWT (Stateless Auth)**: Enables secure, scaleable, and stateless authentication. Eliminates the need to maintain session stores on the server.
- **OpenAI (GPT-3.5-Turbo)**: Standardized LLM integration for intent extraction. Extracting filters into structured JSON is significantly more resilient to typos and colloquial vocabulary than regular expressions or keyword matching.
- **Pytest**: Used for building robust integration tests, validating authorization checks, and simulating multi-threaded concurrency contentions.

---

## 3. Local Setup Instructions

### Backend Setup

1. **Navigate to the backend directory**:
   ```bash
   cd backend
   ```
2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure environment variables**:
   Create a `.env` file by copying the template:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and fill in your keys (including your `OPENAI_API_KEY` for LLM search, or leave it blank to automatically fallback to keyword matching).
5. **Apply database migrations**:
   ```bash
   alembic upgrade head
   ```
6. **Seed the database**:
   ```bash
   python seed_data.py
   ```
7. **Start the server**:
   ```bash
   uvicorn app.main:app --reload
   ```
   The backend API is now running at `http://localhost:8000`. You can inspect the interactive documentation at `http://localhost:8000/docs`.

### Frontend Setup

1. **Navigate to the frontend directory**:
   ```bash
   cd ../frontend
   ```
2. **Install node modules**:
   ```bash
   npm install
   ```
3. **Boot development server**:
   ```bash
   npm run dev
   ```
   The React client is now running at `http://localhost:5173`.

---

## 4. API Endpoints Reference

| Method | Endpoint | Auth | Role | Description |
| :--- | :--- | :--- | :--- | :--- |
| **POST** | `/auth/register` | Public | - | Registers a customer account. |
| **POST** | `/auth/login` | Public | - | Validates credentials and returns JWT token. |
| **GET** | `/buses` | Public | - | Lists active bus itineraries. |
| **GET** | `/buses/{id}` | Public | - | Fetches details of a specific bus. |
| **POST** | `/buses` | Private | `admin` | Registers a new bus service. |
| **PUT** | `/buses/{id}` | Private | `admin` | Updates details of a bus service. |
| **DELETE**| `/buses/{id}` | Private | `admin` | Soft-deletes a bus service (`is_active=False`). |
| **POST** | `/bookings` | Private | `customer`| Atomically reserves a ticket seat. |
| **GET** | `/bookings/me` | Private | `customer`| Retrieves booking history of logged-in user. |
| **PATCH** | `/bookings/{id}/cancel`| Private | `customer`/`admin`| Cancels booking and releases seat. |
| **POST** | `/search/nl` | Public | - | Performs natural language AI search. |
| **GET** | `/admin/dashboard` | Private | `admin` | Retrieves stats and routes summary. |

---

## 5. How Natural Language Search Works

The search utilizes a **two-stage pipeline** to fetch matching results:

```
[User Text Query]
       │
       ▼
┌────────────────────────────────────────────────────────┐
│ STAGE 1: LLM Intent Extraction                          │
│ - Call GPT-3.5-turbo with system instructions.         │
│ - Output strictly structured JSON (Origin, Date, etc.) │
│ - If LLM fails/no key, call Regex Keyword Fallback     │
└────────────────────────────────────────────────────────┘
       │
       ▼
┌────────────────────────────────────────────────────────┐
│ STAGE 2: Database Dynamic Query Filtering              │
│ - Apply case-insensitive contains matches on origin/dest│
│ - Match date and map time slot descriptors to hours    │
│ - Enforce available_seats > 0 and is_active == True    │
└────────────────────────────────────────────────────────┘
       │
       ▼
┌────────────────────────────────────────────────────────┐
│ STAGE 3: Matching Scoring and Sorting                  │
│ - Base score: +10                                      │
│ - Match bus type: +40, Match time slot window: +30     │
│ - Match exact date: +20                                │
│ - Sort results descending by score                     │
└────────────────────────────────────────────────────────┘
```

---

## 6. Known Limitations

- **SQLite Concurrency Select locks**: SQLite does not support true row-level locks. Using `.with_for_update()` in SQLite locks the entire database file for writes. To handle high-concurrency production throughput, migration to **PostgreSQL** is required.
- **Stateless Email Verification**: No email verification flow is active on registration for simplicity of demo.
- **LLM API Latency**: Outbound calls to OpenAI's API add 1-2 seconds of latency to search queries.

---

## 7. Future Production Improvements

1. **Redis Caching**: Cache bus schedule metadata and list endpoints to bypass database queries.
2. **WebSockets Integration**: Implement push events to update seat grids on the customer's browser in real-time when another user books.
3. **Database Migration**: Swap to PostgreSQL with connection pooling (e.g. pgBouncer) to fully benefit from row locking (`with_for_update`).
4. **Listing Pagination**: Implement page-token or limit-offset cursors on search results, bus listings, and history.
