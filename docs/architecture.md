# RankForge Multi-Agent SEO AI Engine Architecture

RankForge is organized as a FastAPI backend, React frontend, and SQLite datastore. The backend now uses a multi-agent article workflow coordinated by a central orchestrator.

## Backend Layout

```text
Backend/
├── agents/
│   ├── orchestrator.py
│   ├── keyword_agent.py
│   ├── research_agent.py
│   ├── planner_agent.py
│   ├── writer_agent.py
│   ├── seo_agent.py
│   ├── image_agent.py
│   ├── publishing_agent.py
│   └── analytics_agent.py
├── workflows/
│   └── article_workflow.py
├── tools/
│   ├── scraper_tool.py
│   ├── keyword_tool.py
│   ├── image_tool.py
│   └── wordpress_tool.py
├── services/
├── routes/
└── main.py
```

The existing `Backend` directory is the backend root. On case-insensitive Windows filesystems this is equivalent to the requested `backend/` path.

## Agent Workflow

```text
User Topic
-> Keyword Research Agent
-> Research Agent
-> Content Planner Agent
-> Writer Agent
-> SEO Optimization Agent
-> Image Agent
-> Publishing Agent
-> Analytics Agent
```

`agents/orchestrator.py` creates the ordered agent list and calls `workflows/article_workflow.py`. The workflow uses LangGraph when installed and falls back to the same sequential execution path if the dependency is not available, so local development remains resilient.

## Agent Responsibilities

- Keyword Research Agent: selects the primary topic keyword and creates supporting keyword ideas.
- Research Agent: validates the target publishing URL and prepares website context.
- Content Planner Agent: prepares outline and supporting keyword structure.
- Writer Agent: drafts the article through the AI content service.
- SEO Optimization Agent: analyzes word count, headings, and readability signals.
- Image Agent: selects or creates a cover image and alt text.
- Publishing Agent: persists the generated draft and prepares publisher handoff data.
- Analytics Agent: estimates ranking lift and records performance metadata.

## Extensibility

Agents inherit from `BaseAgent` and expose a single `execute(state)` method. New agents can be added by creating a new file in `agents/` and registering it in `OrchestratorAgent` without modifying existing agents.

Tool wrappers isolate external capabilities:

- `ScraperTool` wraps scraping, URL validation, and previews.
- `KeywordTool` wraps keyword generation.
- `ImageTool` wraps cover label and image creation.
- `WordPressTool` is the publishing abstraction for future CMS API posting.

## Execution Logs

Each agent run writes to `agent_logs` with:

- agent name
- task performed
- execution time in milliseconds
- output summary
- status

The existing `logs` table remains for user workflow activity. Analytics exposes both regular logs and agent execution logs.
