# RankForge architecture

This note gives the code-level view of the current system. Setup steps, provider configuration, API routes, limitations, and the user flow live in the root [README](../Readme.md).

## Runtime boundary

```text
React browser app (frontend/)
  pages → frontend/utils/api.js → JSON + Authorization bearer token
                                      ↓
FastAPI app (backend/main.py)
  routers → services/tools → agent orchestrator → SQLite
```

The frontend is a Vite application. FastAPI initializes the local SQLite schema at startup, checks due schedule status at startup and during requests, then registers the auth, articles, keywords, analytics, blogs, and credentials routers.

## Article generation sequence

`POST /articles/generate` authenticates and validates the request, then calls `OrchestratorAgent.generate_article()`. The orchestrator initializes state with the account, topic, tone, length, optional target URL, publisher, and agent result list. `ArticleWorkflow` creates a linear LangGraph `StateGraph`:

```text
START → KeywordResearchAgent → ResearchAgent → ContentPlannerAgent
      → WriterAgent → SEOOptimizationAgent → ImageAgent
      → PublishingAgent → AnalyticsAgent → END
```

Each `BaseAgent.run()` records execution time, status, and a short output summary in `agent_logs`. If LangGraph cannot be imported or compiled, the workflow calls the same agents in the same order in a normal Python loop.

The writer receives the planning and research state and calls the service in `services/gemini_service.py` (a legacy class name). Provider order is OpenRouter, Grok, Groq, Gemini, then a deterministic local fallback. SEO checks and ranking projections are local heuristics.

## Cover selection and generation

`ImageAgent` passes article context to `ImageTool`. `BlogImageFinder` runs the vendored finder script in `tools/blog_image_finder/`, searches Pexels/Pixabay/Openverse/Wikimedia, and requests a no-credit license. If OpenRouter is configured it enables a vision judge; a lexical topic match is the fallback guard. An acceptable stock image is embedded into the article with source and license metadata.

When stock search has no acceptable result, `DiffusersImageService` adds `backend/diffusers-main/src` to Python's import path, loads the configured Hugging Face DiffusionPipeline (default SD-Turbo), and generates a 512×512 PNG. It uses CUDA when available and float32 CPU otherwise. Subsequent fallbacks are OpenAI Images, Clipdrop, and a locally generated SVG cover. Image provider failures are logged and allow the next fallback to run.

## Persistence and publishing boundary

`database.py` owns SQLite connections, schema initialization, and log writes. `PublishingAgent` saves the article and cover data, and `WordPressTool` prepares CMS handoff information. Remote WordPress, Ghost, and Webflow APIs are not called. Publishing and scheduled publishing update local database status only.

Passwords are PBKDF2-HMAC-SHA256 hashes with random salts. `utils/security.py` issues and validates project-local HS256 bearer tokens. Publisher credentials are currently persisted as plaintext in SQLite, so this implementation is for local/demo use until credential encryption and deployment controls are added.
