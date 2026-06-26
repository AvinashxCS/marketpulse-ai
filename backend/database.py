import sqlite3
import json
from datetime import datetime
from backend.config import config

def get_db_connection():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. competitor_snapshots
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS competitor_snapshots (
        competitor_id TEXT NOT NULL,
        page_url TEXT NOT NULL,
        raw_html_hash TEXT,
        content_diff_summary TEXT,
        detected_changes TEXT, -- JSON array of strings
        crawl_status TEXT,
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0
    )
    """)

    # 2. review_raw_data
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS review_raw_data (
        review_id TEXT PRIMARY KEY,
        platform TEXT,
        competitor_id TEXT,
        rating REAL,
        review_text TEXT,
        reviewer_location TEXT,
        review_date TEXT,
        verified_purchase INTEGER, -- BOOLEAN (0 or 1)
        helpful_votes INTEGER,
        response_text TEXT,
        response_date TEXT,
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0
    )
    """)

    # 3. sentiment_scores
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sentiment_scores (
        source_review_id TEXT PRIMARY KEY,
        overall_sentiment REAL,
        magnitude REAL,
        sentiment_label TEXT, -- POSITIVE/NEGATIVE/MIXED/NEUTRAL
        entity_sentiments TEXT, -- JSON string array of records {entity: str, sentiment: float}
        key_themes TEXT, -- JSON string array of strings
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0,
        FOREIGN KEY (source_review_id) REFERENCES review_raw_data(review_id)
    )
    """)

    # 4. trend_signals
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trend_signals (
        signal_id TEXT PRIMARY KEY,
        signal_text TEXT,
        signal_source TEXT,
        signal_date TEXT,
        relevance_score REAL,
        trend_category TEXT,
        velocity REAL,
        forecast_horizon_days INTEGER,
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0
    )
    """)

    # 5. strategic_insights
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS strategic_insights (
        insight_id TEXT PRIMARY KEY,
        insight_type TEXT, -- THREAT/OPPORTUNITY/WEAKNESS/STRENGTH
        insight_summary TEXT,
        supporting_evidence TEXT, -- JSON array of strings
        recommended_action TEXT,
        urgency_score REAL,
        gemini_model_version TEXT,
        human_reviewed INTEGER DEFAULT 0,
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0
    )
    """)

    # 6. weekly_briefings
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS weekly_briefings (
        briefing_id TEXT PRIMARY KEY,
        week_start_date TEXT,
        week_end_date TEXT,
        briefing_content TEXT, -- JSON representation of assembly
        variants_content TEXT, -- JSON representation of stakeholder variants
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_id TEXT,
        data_quality_score REAL,
        is_processed INTEGER DEFAULT 0
    )
    """)

    # 7. competitors
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS competitors (
        competitor_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        official_website_url TEXT NOT NULL,
        news_search_query TEXT,
        monitoring_priority TEXT DEFAULT 'MEDIUM',
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 8. competitor_jobs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS competitor_jobs (
        competitor_id TEXT NOT NULL,
        title TEXT NOT NULL,
        department TEXT,
        location TEXT,
        description TEXT,
        ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (competitor_id, title)
    )
    """)

    # Seed default competitors if table is empty
    cursor.execute("SELECT COUNT(*) FROM competitors")
    if cursor.fetchone()[0] == 0:
        defaults = [
            ("slack", "Slack", "https://slack.com", 'Slack "product update" OR "pricing" OR "feature" OR "acquisition"', "HIGH"),
            ("teams", "Microsoft Teams", "https://microsoft.com/microsoft-teams", 'Microsoft Teams "new features" OR "bundling" OR "outage" OR "enterprise"', "HIGH"),
            ("zoom", "Zoom", "https://zoom.us", 'Zoom "Workplace" OR "AI Companion" OR "pricing" OR "compliance"', "MEDIUM")
        ]
        cursor.executemany("""
            INSERT INTO competitors (competitor_id, name, official_website_url, news_search_query, monitoring_priority)
            VALUES (?, ?, ?, ?, ?)
        """, defaults)

    # Commit and close
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
