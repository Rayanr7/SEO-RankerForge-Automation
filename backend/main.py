from fastapi import FastAPI  # type: ignore[reportMissingImports]
from fastapi.middleware.cors import CORSMiddleware  # type: ignore[reportMissingImports]

from database import init_db, publish_due_articles
from routes import analytics, articles, auth, blogs, credentials, keywords

app = FastAPI(title="RankForge API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://seo-ranker-forge-automation.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()
    publish_due_articles()


@app.middleware("http")
async def scheduled_publish_check(request, call_next):
    publish_due_articles()
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(articles.router, prefix="/articles", tags=["articles"])
app.include_router(keywords.router, prefix="/keywords", tags=["keywords"])
app.include_router(analytics.router, tags=["analytics"])
app.include_router(blogs.router, prefix="/blogs", tags=["blogs"])
app.include_router(credentials.router, prefix="/credentials", tags=["credentials"])
