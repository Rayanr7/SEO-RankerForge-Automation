from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class ArticleGenerateRequest(BaseModel):
    keyword: str = Field(min_length=2, max_length=120)
    tone: str = "Professional"
    length: str = "Medium"
    target_url: str | None = Field(default=None, max_length=500)
    publisher: Literal["wordpress", "ghost", "webflow"] = "wordpress"
    scheduled_at: str | None = None


class ArticleCreate(BaseModel):
    keyword: str
    tone: str = "Professional"
    length: str = "Medium"
    title: str
    content: str
    status: str = "Draft"
    target_url: str | None = Field(default=None, max_length=500)
    publisher: Literal["wordpress", "ghost", "webflow"] = "wordpress"
    scheduled_at: str | None = None


class ArticleUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    generation_source: str | None = None
    status: str | None = None
    target_url: str | None = Field(default=None, max_length=500)
    publisher: Literal["wordpress", "ghost", "webflow"] | None = None
    scheduled_at: str | None = None


class ArticleImageRegenerateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=50000)


class KeywordRequest(BaseModel):
    url: str = Field(min_length=8, max_length=500)
    count: int = Field(default=20, ge=1, le=100)


class WebsiteTargetRequest(BaseModel):
    url: str = Field(min_length=3, max_length=500)


class PublisherCredentialUpsert(BaseModel):
    publisher: Literal["wordpress", "ghost", "webflow"]
    site_url: str | None = Field(default=None, max_length=500)
    username: str | None = Field(default=None, max_length=160)
    secret: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)
    site_id: str | None = Field(default=None, max_length=160)
    collection_id: str | None = Field(default=None, max_length=160)


class ArticlePublishRequest(BaseModel):
    publisher: Literal["wordpress", "ghost", "webflow"] = "wordpress"
    title: str | None = None
    content: str | None = None
    generation_source: str | None = None
