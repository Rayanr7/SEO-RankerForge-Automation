RankForge: AI-Powered SEO Content Automation

RankForge is an SEO content automation MVP built from the project abstract. It uses a React frontend, FastAPI backend, SQLite storage, JWT-style auth, Groq blog generation, and optional Clipdrop image generation.

## Current MVP

- Signup, login, logout, and `/auth/me`
- Article generation from keyword, tone, length, and optional schedule
- Review/edit workflow with save draft, regenerate, and publish actions
- Published blog listing and detail pages
- AI Keyword Hunter for URL-based keyword extraction
- Analytics summary cards and workflow logs
- SQLite database created automatically at `Backend/rankforge.db`
- Offline deterministic article and cover fallback when AI provider keys are not configured or unavailable

## Run Backend

```bash
cd Backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Optional environment variables:

```bash
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
CLIPDROP_API_KEY=your_clipdrop_api_key
JWT_SECRET=replace_this_for_production
```

## Run Frontend

```bash
cd Frontend
npm install
npm run dev
```

The frontend defaults to `http://localhost:8000` for the API. Set `VITE_API_URL` if the backend runs elsewhere.

## Demo Flow

1. Create an account.
2. Generate an article from a keyword.
3. Review, edit, and publish it.
4. Open Blogs to view the published post.
5. Paste a URL in Keyword Hunter.
6. Open Analytics to see logs and counts.
