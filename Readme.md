# RankForge — Multi-Agent AI SEO Content Engine

RankForge is a full-stack application for researching a topic, drafting an SEO-oriented blog article, finding or generating a relevant cover image, and managing the result in a local workspace. The browser UI is built with React and Vite; a FastAPI backend coordinates the workflow; SQLite stores users, articles, keywords, credentials, and activity logs.

The article workflow is an ordered sequence of eight agents. LangGraph connects the steps, but each step currently runs once, in order. Model calls and image services have fallbacks so the workflow can still produce an article when some external providers are unavailable.

## Project at a glance

```text
Browser (React 19 / React Router / Vite)
       | JSON API + bearer token
       v
FastAPI (Python)
  ├─ Auth, article, keyword, blog, credentials, analytics routes
  ├─ LangGraph workflow: keyword → research → plan → write → SEO → image → publish → analytics
  ├─ LLM services: OpenRouter → Grok → Groq → Gemini → local article fallback
  ├─ Image path: relevant stock search → local Diffusers → OpenAI Images → Clipdrop → local SVG
  └─ Scraping: Crawl4AI Cloud when configured, otherwise direct HTTP
       |
       v
SQLite (backend/rankforge.db)
```

The frontend dev server normally runs at `http://localhost:5173`; the API normally runs at `http://127.0.0.1:8000`. FastAPI's interactive documentation is at `/docs` while the backend is running.

## Technology stack

| Layer | Technology | Role in this project |
| --- | --- | --- |
| UI | React 19 | Renders the landing, account, dashboard, article, keyword, analytics, blogs, and credentials screens. |
| Browser routing | React Router 7 | Maps URLs to pages and protects signed-in workspace routes. |
| Frontend tooling | Vite 6, `@vitejs/plugin-react` | Runs the frontend in development and creates the production bundle. |
| Icons | lucide-react | Supplies interface icons. |
| HTTP client | Browser `fetch` in `frontend/utils/api.js` | Sends JSON, attaches the bearer token, and retries localhost connection failures using the equivalent loopback host. |
| API | FastAPI | Defines REST endpoints, CORS, authentication dependencies, startup hooks, and route registration. |
| ASGI server | Uvicorn | Serves the FastAPI application. |
| Input validation | Pydantic 2 | Defines and validates API request and response data. |
| Workflow orchestration | LangGraph `StateGraph` | Connects the eight agent functions into a linear graph. The same agent list runs in a normal Python loop if graph setup fails. |
| Language model access | OpenRouter, xAI/Grok, Groq, Google Gemini | Generates article text, keyword suggestions, and short cover labels. Provider access is implemented with HTTP requests for OpenRouter, xAI, and Groq; the Google GenAI SDK is used for Gemini. |
| Website research | Crawl4AI Cloud API or Python standard-library HTTP | Retrieves page content and metadata for keyword research and target-site context. |
| Stock image discovery | Vendored Blog Image Finder | Searches Pexels, Pixabay, Openverse, and Wikimedia Commons with a no-credit license filter. Optional keys expand Pexels/Pixabay access. |
| Stock image relevance | OpenRouter vision model plus lexical guard | When configured, asks an image-capable model to score candidate relevance. A title/tag topic match is still required for candidates without a passing vision score. |
| Generated images | Hugging Face Diffusers source, PyTorch, Transformers, SD-Turbo | Runs local text-to-image generation when no acceptable stock image is found. Uses CUDA when available and CPU otherwise. |
| Hosted image fallbacks | OpenAI Images, Clipdrop | Used in order after local Diffusers if generation is configured and available. |
| Persistence | SQLite via Python `sqlite3` | Stores account data and workflow results without a separate database server or ORM. |
| Passwords and sessions | PBKDF2-HMAC-SHA256 and project-local HS256 token code | Hashes passwords with per-password salts and issues 24-hour bearer tokens. |

`langchain-core` is listed in `backend/requirements.txt`, but the current workflow does not directly call its APIs. The project does not currently use MCP, a vector database, an embedding store, or a hosted database.

## How a generated article is made

1. **The frontend submits a brief.** A signed-in user enters a topic, tone, length, and optionally a target website and publisher. `frontend/utils/api.js` sends the request to `POST /articles/generate`.
2. **FastAPI checks the session and input.** The route validates the bearer token and Pydantic request. The orchestrator creates a shared state dictionary with the user ID and article brief.
3. **Keyword Research Agent** keeps the submitted topic as the primary keyword and asks the keyword tool for supporting ideas.
4. **Research Agent** validates the optional target URL and prepares site context from the scraper result. It can use Crawl4AI Cloud or direct HTTP, depending on configuration and availability.
5. **Content Planner Agent** creates a lightweight outline and selects supporting terms from the keyword ideas.
6. **Writer Agent** sends the brief, outline, tone, target length, and available site context to the text-generation service. Provider order is OpenRouter, Grok, Groq, Gemini, then a deterministic in-code article fallback. The service normalizes the response into title, content, and generation source.
7. **SEO Optimization Agent** applies local checks to word count, Markdown headings, keyword placement, title, and opening. These are editorial heuristics, not a Google audit.
8. **Image Agent** first asks Blog Image Finder for a relevant stock image. It builds searches from the title, primary keyword, summary, and supporting terms. The finder filters for its `no-credit` policy, downloads a candidate, and stores license/source metadata. If configured, an OpenRouter vision model helps reject visually unrelated results; a text/tag topic match is the fallback relevance gate.
9. **Image generation fallbacks** run only when stock search does not return an acceptable result: local Diffusers with `stabilityai/sd-turbo`, then OpenAI Images, then Clipdrop, then a local SVG cover. Generated images are stored in article data as data URLs.
10. **Publishing Agent** writes a draft and image metadata to SQLite and prepares a publisher handoff payload.
11. **Analytics Agent** calculates an estimated score from local rules and records the final agent log. The API returns the saved article to the frontend.
12. **The user reviews the result.** Regenerate blog reruns the text generation path; regenerate image reruns image selection/generation while preserving the other article fields.

Every agent inherits from `backend/agents/base.py`. The base runner times the call and writes an `agent_logs` entry. The graph is sequential; it does not currently branch, run agents concurrently, or use graph checkpoints.

## Image pipeline details

The image subsystem is intentionally part of the article workflow, so `backend/diffusers-main` is required by the local Diffusers integration and is retained in this repository.

```text
Article title + keyword + summary + supporting terms
   ↓
Blog Image Finder: Pexels / Pixabay / Openverse / Wikimedia
   ↓ acceptable candidate?
   ├─ yes → downloaded image + provider/license metadata
   └─ no  → Diffusers local model → OpenAI Images → Clipdrop → local SVG
```

The finder searches up to three query phrases, asks for a 16:9 image at least 1200 pixels wide, and uses a per-account usage ledger in ignored `backend/.data/`. Openverse and Wikimedia can be searched without API keys; Pexels and Pixabay keys are optional. Unsplash is not included because the finder stores image bytes in the article rather than hotlinking.

Diffusers loads its Python package from the vendored `backend/diffusers-main/src` source tree. The default model is `stabilityai/sd-turbo`; `DIFFUSERS_MODEL_ID` can override it. The integration requests a 512 × 512 image with four inference steps. CUDA is used if `torch.cuda.is_available()`; CPU uses float32 and may be substantially slower. The first run needs the model weights from Hugging Face unless they are already cached. A failed model load is retried after a short cooldown, then the image path continues to hosted providers or the SVG fallback.

The image finder records source, provider, license, author, and judge fields when supplied. Review each provider's current license terms before using an image commercially. Generated image data URLs can make SQLite records large; a production version should move binary assets to object storage.

## Repository layout

```text
.
├── Readme.md
├── docs/architecture.md
├── backend/
│   ├── .env.example
│   ├── main.py, database.py, schemas.py
│   ├── agents/                 # Eight workflow agents and base runner
│   ├── workflows/              # Linear LangGraph workflow
│   ├── routes/                 # FastAPI route modules
│   ├── services/               # LLM, scraping, article, and Diffusers services
│   ├── tools/                  # Image finder, image, keyword, scraper, publisher tools
│   ├── utils/                  # Authentication helpers
│   ├── diffusers-main/         # Vendored Diffusers source required by local image generation
│   ├── requirements.txt
│   └── requirements-image-generation.txt
└── frontend/
    ├── App.jsx, main.jsx, package.json
    ├── pages/                  # Application screens
    ├── components/             # Shared content and landing components
    ├── utils/api.js            # API client
    └── public/logos/           # WordPress, Ghost, and Webflow logos
```

## Application routes

| Path | Screen |
| --- | --- |
| `/`, `/login`, `/signup` | Public landing and account screens |
| `/dashboard` | Workflow overview |
| `/new-article` | Submit and generate an article |
| `/review-article/:id` | Review, edit, save, schedule, publish locally, or regenerate |
| `/review-article/:id/preview` | Article preview |
| `/keyword-hunter` | Scrape a page and generate keyword ideas |
| `/analytics` | Account and workflow metrics |
| `/blogs`, `/blogs/:id` | Published-in-app articles and details |
| `/credentials` | WordPress, Ghost, and Webflow credential form |

## API overview

All routes except `/health`, `/auth/signup`, and `/auth/login` require a bearer token.

| Route | Purpose |
| --- | --- |
| `GET /health` | Health response |
| `POST /auth/signup`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` | Account/session operations |
| `POST /articles/validate-target`, `POST /articles/generate` | Validate a destination and generate the full workflow result |
| `/articles` and `/articles/{id}` | Create, list, read, update, and delete account articles |
| `/articles/{id}/regenerate/blog`, `/articles/{id}/regenerate/image` | Regenerate article text or cover separately |
| `/articles/{id}/publishing`, `/articles/{id}/publish` | Prepare handoff details and mark an article published in the local app |
| `/articles/{id}/preview`, `/articles/{id}/download/{markdown,html,image}` | Preview and download article assets |
| `/keywords` | Create keyword ideas from a scraped page and list saved ideas |
| `/blogs`, `/blogs/{id}` | Read locally published articles |
| `/credentials`, `/credentials/{publisher}` | Read configured publisher names or save publisher fields |
| `/analytics`, `/logs`, `/logs/agents` | Read metrics, activity logs, and agent logs |

## Data and authentication

SQLite is initialized at API startup in `backend/rankforge.db`. Tables are `users`, `articles`, `keywords`, `logs`, `agent_logs`, and `publisher_credentials`. Existing databases receive selected additive columns through `_ensure_column`; this is a small project-local schema update mechanism, not a full migration framework.

Passwords are PBKDF2-HMAC-SHA256 hashes with per-password random salts. The backend issues project-local HS256 bearer tokens with a 24-hour expiry. The browser stores the session object in `localStorage` under `rankforge_session`. Logout clears the browser session and records an event; there is no server-side token revocation list.

## Setup (Windows PowerShell)

### Backend

```powershell
Set-Location .\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` with your provider keys and a strong private `JWT_SECRET`. Start the API from `backend/`:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

In a second terminal:

```powershell
Set-Location .\frontend
npm install
npm run dev
```

Open the local address printed by Vite. To point the frontend at another API, create `frontend/.env.local` with `VITE_API_URL=http://127.0.0.1:8000`. This is public configuration; never put provider secrets in frontend variables.

### Optional local image generation

The backend requirements include the vendored Diffusers package and a Torch extra. On Windows, install them from `backend/` with:

```powershell
python -m pip install -r requirements-image-generation.txt
```

Model weights are downloaded from Hugging Face on first use unless cached. The default setup may use CPU-only PyTorch. A compatible NVIDIA/CUDA Torch build can speed up inference; install the build that matches your machine and PyTorch's currently supported wheel index. If Diffusers or its model is unavailable, the image pipeline proceeds to configured hosted providers and then the local SVG fallback.

## Environment variables

The template is [`backend/.env.example`](./backend/.env.example). Actual secrets belong in a private `.env` or process environment.

| Variable | Purpose | Default or behavior |
| --- | --- | --- |
| `JWT_SECRET` | Signs bearer tokens | Set a strong private value in the process environment. |
| `OPENROUTER_API_KEY` | Article/keyword/cover-label calls and optional image judging | OpenRouter model variables below. |
| `OPENROUTER_MODEL` | Main text model | `openai/gpt-4o-mini` |
| `OPENROUTER_IMAGE_JUDGE_MODEL` | Image-capable relevance judge | `openai/gpt-4o-mini` |
| `XAI_API_KEY` or `GROK_API_KEY` | Grok fallback for article text | `XAI_MODEL` selects model (`grok-4.7` in the template). |
| `GROQ_API_KEY` | Groq fallback for article and keyword generation | `GROQ_MODEL` defaults to `llama-3.3-70b-versatile`. |
| `GEMINI_API_KEY` | Gemini fallback | Read from the backend process environment by the current service. |
| `CRAWL4AI_API_KEY` | Crawl4AI Cloud scraping | If absent/unavailable, direct HTTP is attempted. |
| `PEXELS_API_KEY`, `PIXABAY_API_KEY` | Optional stock image providers | Openverse and Wikimedia remain available without these keys. |
| `DIFFUSERS_MODEL_ID` | Local image model | Defaults to `stabilityai/sd-turbo`. |
| `OPENAI_API_KEY`, `OPENAI_IMAGE_MODEL` | Hosted image fallback | Used after Diffusers; model defaults in code to `gpt-image-2.6-flare`. |
| `CLIPDROP_API_KEY` | Final hosted image fallback | Used after OpenAI Images. |
| `VITE_API_URL` | Browser API base URL | Defaults to `http://localhost:8000`; set in frontend environment only. |

Some services read provider keys from the backend `.env` using a small local reader; Gemini and JWT read from the process environment in their current code paths. Set both the file and process environment consistently when those two providers are needed.

## Current product boundaries

- Keyword trend and market signals, SEO scores, and rank estimates are model output or local heuristics. RankForge does not query Google Keyword Planner, Search Console, or live search-ranking APIs.
- The Blog Image Finder applies a no-credit filter, but licensing terms can change. Confirm the selected source's terms and preserve required metadata before publication.
- WordPress, Ghost, and Webflow settings can be saved and a handoff payload can be prepared. The app does not send article content to those remote CMS platforms. “Publish” changes local SQLite status and makes an article appear under Blogs.
- Scheduled articles are marked published when the API startup or request middleware checks due items. There is no durable scheduler or remote CMS publishing job.
- Publisher credential fields are stored as plaintext in SQLite. Use test credentials only until encryption and deployment-grade secret management are added.
- Authentication uses browser `localStorage`; logout has no server-side revocation. The included development JWT fallback is not suitable for deployment.
- SQLite is appropriate for local development and a small single-instance demo. A hosted multi-user deployment needs a managed database, migrations, backups, HTTPS, explicit CORS, request throttling, and reviewed URL-fetching protections.

## GitHub preparation

The repository ignore rules exclude virtual environments, `node_modules`, frontend build output, local databases, `.env` files, bytecode, and the image finder's runtime ledger. Keep `backend/.env.example` as a placeholder template; never commit `backend/.env`, real API keys, local model caches, or a populated database. `backend/diffusers-main` is retained because the local image service imports its source tree.

The three publisher logo assets are in `frontend/public/logos/`. The vendored Diffusers folder is a substantial dependency; review its upstream license and include its license notices when publishing the repository.
