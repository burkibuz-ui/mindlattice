# MindLattice

[![CI](https://github.com/burkibuz-ui/mindlattice/actions/workflows/ci.yml/badge.svg)](https://github.com/burkibuz-ui/mindlattice/actions/workflows/ci.yml)

**Find out *why* a student can't learn a topic, not just *that* they can't.**

When a student keeps failing at `for` loops, the problem is often somewhere else: they may not
understand that `total = total + n` builds on the old value. MindLattice reads the student's code,
detects the misconception, walks a **knowledge dependency graph** to find the most fundamental
missing concept (the *root cause*), and generates targeted **micro exercises** for it.

```
Student code ──► misconception ──► knowledge graph ──► root cause ──► micro exercises
 total = n        "accumulator      variable-update      "updating a      3 short questions
                   overwritten"      → loop-logic          variable"       on that concept
                                     → for-loops
```

## Features

- **Static code analysis** with Python's `ast` module. Student code is parsed, **never executed**.
  Rules detect overwritten accumulators, `=` vs `==`, exclusive `range` stops, off-by-one indexing,
  infinite `while` loops, `print` inside a loop, and `return` inside a loop.
- **Run code in the browser** with [Pyodide](https://pyodide.org) (CPython compiled to WebAssembly)
  inside a Web Worker. Output is compared with the expected result; code that runs longer than
  5 seconds (e.g. an infinite `while` loop) is stopped by terminating the worker. The server never
  executes student code.
- **Knowledge graph** of 18 Python-basics concepts with prerequisite edges (validated acyclic).
- **Student model**: one mastery score per concept, updated with an exponential moving average.
  The update rate reflects how strong the evidence is (a pinpointed misconception counts more than
  a plain wrong answer).
- **Root-cause diagnosis**: among the weak concepts under the target, pick the most fundamental one
  whose own prerequisites are fine; break ties by misconception frequency. Returns a confidence
  level and "probe" concepts that have no evidence yet.
- **Personalised learning path**: every concept the target depends on that isn't solid yet, in
  prerequisite order, with an estimate of how many correct exercises each one needs. The estimate is
  derived in closed form from the mastery update rule (see `services/learning_path.py`).
- **Spaced repetition** for concepts the student already knows. Recall is modelled as exponential
  forgetting, `recall(t) = 2^(-t / h)`, where the half life `h` doubles with every piece of evidence
  (capped at 64 days). A concept is due again when its estimated recall drops below 80%, and the
  review queue lists the most forgotten ones first (see `services/review.py`).
- **Probe questions**: when the diagnosis depends on prerequisites the student was never tested on,
  the student gets one quick question per untested concept before committing to a root cause.
- **Micro exercises** chosen for the root cause; answers update mastery and the diagnosis. Asking for
  *new exercises* makes the LLM write fresh ones (validated before they are stored: the answer must be
  one of the options, the shape must match); offline, the bank is reshuffled instead.
- **Teacher dashboard**: most common root causes in the class, with per-student status, plus
  **edge strengths learned from the class**: for each prerequisite edge, how often a student who is weak
  in the topic is also weak in the prerequisite (Beta(1, 1) smoothed, see `services/edge_stats.py`).
- **Accounts and roles**: students register and only see their own data; teachers see the whole class.
  Passwords are hashed with scrypt, sessions use signed JWTs.
- **Pluggable LLM layer**: everything "intelligent" goes through an `LLMProvider` interface. The
  default `MockLLM` works offline with no API key. `ClaudeLLM` (`LLM_PROVIDER=claude`) writes the
  student-facing explanation with Claude, grounded only in the diagnosis and the evidence; finding
  misconceptions stays deterministic. Any API error falls back to the offline explanation.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript<br/>Vite] -->|REST /api| API[FastAPI routers]
  UI -->|postMessage| W[Web Worker<br/>Pyodide]
  API --> A[auth<br/>JWT + roles]
  API --> T[tutor service<br/>use cases]
  T --> LLM[LLMProvider<br/>MockLLM / ClaudeLLM]
  T --> D[diagnosis]
  T --> M[mastery]
  D --> G[ConceptGraph]
  T --> DB[(SQLAlchemy<br/>SQLite / PostgreSQL)]
```

| Layer | Path | Responsibility |
|---|---|---|
| Routers | `backend/app/routers/` | HTTP only: validate input, check access, call a use case, shape the response |
| Auth | `services/auth.py`, `routers/deps.py` | Password hashing, tokens, "teacher or the student themselves" checks |
| Use cases | `backend/app/services/tutor.py` | Submit attempt, diagnose, practice, class overview |
| Domain | `services/graph.py`, `mastery.py`, `diagnosis.py`, `learning_path.py`, `review.py`, `edge_stats.py`, `code_analysis.py` | Pure logic, unit-tested without HTTP |
| LLM | `services/llm.py` | `LLMProvider` protocol, `MockLLM`, `ClaudeLLM` |
| Data | `models.py`, `seed_data.py` | ORM models; concepts, problems and exercises as seed content |

### Design decisions

- **Never execute student code.** Running arbitrary code on a server needs a real sandbox. Static
  analysis is safe, fast and gives line-level feedback.
- **The graph is data, not code.** Concepts and edges live in the database, so new subjects can be
  added without touching the algorithms.
- **Explainable over clever.** Every diagnosis comes with the chain of concepts and the evidence
  (the finding in the student's code) that led to it.
- **Thin routers, testable services.** The domain modules have no FastAPI imports.
- **Never trust model output.** Generated exercises go through `clean_exercise` before they reach the
  database; a bad reply just means no new exercises.

## Getting started

### With Docker (recommended)

Requirements: Docker with Compose.

```bash
cp .env.example .env        # set SECRET_KEY to a long random string
docker compose up --build
```

Open http://localhost:8080. This starts PostgreSQL, the API and the frontend (nginx serving the build
and proxying `/api`). Data lives in the `pgdata` volume.

With `SEED_DEMO_DATA=true` you can sign in with the demo accounts:

| Role | Email | Password |
|---|---|---|
| Teacher | `teacher@mindlattice.demo` | `demo-teacher` |
| Student | `student-a@mindlattice.demo` (… `student-h`) | `demo-student` |

For real use, set `SEED_DEMO_DATA=false`, set `TEACHER_EMAIL` / `TEACHER_PASSWORD` for the first teacher,
and set `ALLOW_REGISTRATION=false` if students should only get accounts from a teacher.

### Local development

Requirements: Python 3.11+, Node.js 20+.

```bash
# 1. Backend  (http://localhost:8000, interactive docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload

# 2. Frontend  (http://localhost:5173, proxies /api to the backend)
cd frontend
npm install
npm run dev
```

Locally the API uses SQLite. If you have a `mindlattice.db` from an older version, delete it once so the
new tables and columns are created.

`npm run dev` and `npm run build` first copy the Pyodide runtime from `node_modules` into
`public/pyodide` (see `frontend/scripts/copy-pyodide.mjs`), so the app works without a CDN.

On first start the database is created and seeded with the concept graph, five coding tasks,
27 micro exercises and a demo class of eight students (set `SEED_DEMO_DATA=false` to skip it).

Configuration (environment variables, see `.env.example` and `backend/.env.example`):

| Variable | Default | |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./mindlattice.db` | Any SQLAlchemy URL, e.g. `postgresql+psycopg://...` |
| `SECRET_KEY` | dev value | Signs the login tokens. **Set this in production** |
| `TOKEN_TTL_MINUTES` | `10080` | How long a login lasts (7 days) |
| `TEACHER_EMAIL`, `TEACHER_PASSWORD` | | Creates the first teacher account on startup |
| `ALLOW_REGISTRATION` | `true` | Let students create their own accounts |
| `LLM_PROVIDER` | `mock` | `mock` (offline) or `claude` |
| `ANTHROPIC_API_KEY` | | Required when `LLM_PROVIDER=claude` |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | Model used for explanations and new exercises |
| `SEED_DEMO_DATA` | `true` | Create the demo class and demo accounts |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated |

## API

All endpoints except auth, `/api/health` and the content endpoints need `Authorization: Bearer <token>`.
Students can only use their own `/api/students/{id}/...` routes; teachers can use all of them.

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Create a student account, returns a token |
| POST | `/api/auth/login` | Email + password, returns a token |
| GET | `/api/auth/me` | The signed-in user |
| GET | `/api/graph` | Concepts and prerequisite edges |
| GET | `/api/problems` | Coding tasks |
| GET | `/api/students` | All students (teacher) |
| POST | `/api/students` | Create a student, optionally with a login (teacher) |
| GET | `/api/students/{id}/mastery` | Mastery per concept |
| POST | `/api/students/{id}/attempts` | Submit code → findings, score changes, diagnosis |
| GET | `/api/students/{id}/diagnosis/{concept}` | Current root-cause diagnosis |
| GET | `/api/students/{id}/learning-path/{concept}` | Ordered study plan with effort estimates |
| GET | `/api/students/{id}/reviews` | Spaced repetition queue: estimated recall and due date per concept |
| POST | `/api/students/{id}/practice` | Micro exercises for a concept (answers hidden); `fresh: true` for new ones |
| POST | `/api/students/{id}/probe` | One question per untested prerequisite of a target concept |
| POST | `/api/students/{id}/exercises/{ex}/answer` | Check an answer, update mastery |
| GET | `/api/teacher/overview` | Class-wide root causes and student status |
| GET | `/api/teacher/edges` | Prerequisite edge strengths learned from the class |

## Tests

```bash
cd backend && pytest          # graph, analyser rules, mastery, diagnosis, learning path, reviews, auth, API flows
TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost/mindlattice_test pytest   # same suite on PostgreSQL
cd frontend && npm run build  # type-check + production build
```

## Roadmap

- [x] Real LLM provider (Claude) for explanations, with offline fallback
- [x] LLM-generated exercises
- [x] Probe questions for untested prerequisites
- [x] Learn edge strengths from class data
- [x] Spaced repetition for mastered concepts
- [x] PostgreSQL + Docker Compose, authentication
- [ ] Use the edge strengths inside the diagnosis itself
- [ ] Use the LLM to find subtler misconceptions in code
- [ ] Database migrations (Alembic) instead of `create_all`
