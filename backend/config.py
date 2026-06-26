import os
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class CompetitorConfig(BaseModel):
    competitor_id: str
    name: str
    official_website_url: str
    known_social_handles: Dict[str, str] = Field(default_factory=dict)
    known_review_platform_profiles: Dict[str, str] = Field(default_factory=dict)
    news_search_query: str
    monitoring_priority: str  # HIGH | MEDIUM | LOW

class AppConfig:
    # Business Domain & Product
    BUSINESS_DOMAIN: str = "Enterprise Collaboration & Team Communication"
    OUR_PRODUCT_NAME: str = "MarketPulse Connect"
    OUR_PRODUCT_DESCRIPTION: str = "An AI-powered real-time team messaging and document collaboration platform for remote and hybrid teams."
    OUR_PRODUCT_FOCUS: str = "AI-powered summaries, channel organisation, and low-latency audio/video rooms."
    OUR_DIFFERENTIATORS: str = "Local-first caching, end-to-end encryption by default, and context-aware AI agents natively integrated into chat threads."
    OUR_ICP: str = "Mid-market to large enterprises in highly regulated industries (finance, healthcare, legal) requiring high security and productivity."
    OUR_GAPS: str = "Fewer third-party integrations compared to Slack; smaller developer ecosystem."

    # Competitors
    COMPETITORS: List[CompetitorConfig] = [
        CompetitorConfig(
            competitor_id="slack",
            name="Slack",
            official_website_url="https://slack.com",
            known_social_handles={
                "twitter": "https://twitter.com/slackhq",
                "linkedin": "https://linkedin.com/company/slack"
            },
            known_review_platform_profiles={
                "g2": "https://www.g2.com/products/slack/reviews",
                "capterra": "https://www.capterra.com/p/132415/Slack/",
                "trustpilot": "https://www.trustpilot.com/review/slack.com"
            },
            news_search_query='Slack "product update" OR "pricing" OR "feature" OR "acquisition"',
            monitoring_priority="HIGH"
        ),
        CompetitorConfig(
            competitor_id="teams",
            name="Microsoft Teams",
            official_website_url="https://microsoft.com/microsoft-teams",
            known_social_handles={
                "twitter": "https://twitter.com/microsoftteams",
                "linkedin": "https://linkedin.com/showcase/microsoft-teams"
            },
            known_review_platform_profiles={
                "g2": "https://www.g2.com/products/microsoft-teams/reviews",
                "capterra": "https://www.capterra.com/p/164741/Microsoft-Teams/",
                "trustpilot": "https://www.trustpilot.com/review/teams.microsoft.com"
            },
            news_search_query='Microsoft Teams "new features" OR "bundling" OR "outage" OR "enterprise"',
            monitoring_priority="HIGH"
        ),
        CompetitorConfig(
            competitor_id="zoom",
            name="Zoom",
            official_website_url="https://zoom.us",
            known_social_handles={
                "twitter": "https://twitter.com/zoom",
                "linkedin": "https://linkedin.com/company/zoom-video-communications"
            },
            known_review_platform_profiles={
                "g2": "https://www.g2.com/products/zoom-workplace/reviews",
                "capterra": "https://www.capterra.com/p/129759/Zoom/",
                "trustpilot": "https://www.trustpilot.com/review/zoom.us"
            },
            news_search_query='Zoom "Workplace" OR "AI Companion" OR "pricing" OR "compliance"',
            monitoring_priority="MEDIUM"
        )
    ]

    # Geographies
    GEOGRAPHIES: List[str] = ["North America", "Europe", "Asia-Pacific"]

    # Monitoring Keywords
    KEYWORD_LIST: List[str] = [
        "AI summarizing", "channel collaboration", "video conferencing latency",
        "enterprise security compliance", "pricing increase", "features roadmap",
        "layoffs", "executive departure", "funding round"
    ]

    # Analyst Sources
    ANALYST_SOURCES: List[Dict[str, str]] = [
        {"name": "Gartner Research", "url": "https://www.gartner.com/en/newsroom/rss"},
        {"name": "Forrester Blog", "url": "https://www.forrester.com/blogs/feed/"},
        {"name": "IDC Press Releases", "url": "https://www.idc.com/rss/pr"}
    ]

    # API Keys & Paths
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")
    GOOGLE_CLOUD_NL_KEY: Optional[str] = os.getenv("GOOGLE_CLOUD_NL_KEY")
    
    # Storage settings
    DB_PATH: str = os.getenv("DATABASE_PATH", "marketpulse.db")
    PORT: int = int(os.getenv("PORT", "8000"))

config = AppConfig()
