from __future__ import annotations

from agents.analytics_agent import AnalyticsAgent
from agents.image_agent import ImageAgent
from agents.keyword_agent import KeywordResearchAgent
from agents.planner_agent import ContentPlannerAgent
from agents.publishing_agent import PublishingAgent
from agents.research_agent import ResearchAgent
from agents.seo_agent import SEOOptimizationAgent
from agents.writer_agent import WriterAgent
from workflows.article_workflow import ArticleWorkflow


class OrchestratorAgent:
    name = "SEO Orchestrator Agent"

    def __init__(self):
        self.workflow = ArticleWorkflow(
            [
                KeywordResearchAgent(),
                ResearchAgent(),
                ContentPlannerAgent(),
                WriterAgent(),
                SEOOptimizationAgent(),
                ImageAgent(),
                PublishingAgent(),
                AnalyticsAgent(),
            ]
        )

    def generate_article(
        self,
        *,
        user_id: int,
        topic: str,
        tone: str,
        length: str,
        target_url: str | None = None,
        publisher: str = "wordpress",
    ) -> dict:
        state = {
            "user_id": user_id,
            "topic": topic,
            "tone": tone,
            "length": length,
            "target_url": target_url,
            "publisher": publisher,
            "agent_results": [],
        }
        result = self.workflow.run(state)
        return result["article"]
