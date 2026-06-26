import os
import sys
import json
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pydantic import BaseModel

from backend.config import config
from backend.database import init_db, get_db_connection
from backend.pipelines.ingestion import IngestionPipeline, validate_ingestion_batch
from backend.pipelines.sentiment import SentimentPipeline
from backend.pipelines.forecasting import ForecastingPipeline
from backend.pipelines.synthesis import SynthesisPipeline
from backend.pipelines.briefing import BriefingPipeline

app = FastAPI(title="MarketPulse AI Intelligence API", version="1.0.0")

# Enable CORS for local dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipelines
ingestion_pipeline = IngestionPipeline()
sentiment_pipeline = SentimentPipeline()
forecasting_pipeline = ForecastingPipeline()
synthesis_pipeline = SynthesisPipeline()
briefing_pipeline = BriefingPipeline()

@app.on_event("startup")
def startup_event():
    init_db()
    # Pre-populate database with seed data if empty
    sentiment_pipeline.ingest_mock_reviews()
    # Populate initial snapshots if none
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM competitor_snapshots")
    if c.fetchone()[0] == 0:
        print("Populating initial crawl snapshots...")
        c.execute("SELECT competitor_id, name, official_website_url, news_search_query FROM competitors")
        comps = c.fetchall()
        for comp in comps:
            ingestion_pipeline.crawl_website(comp["competitor_id"], comp["official_website_url"])
            ingestion_pipeline.fetch_news_signals(comp["competitor_id"], comp["news_search_query"])
            ingestion_pipeline.fetch_job_postings(comp["competitor_id"])
            
    # Populate initial jobs if table is empty
    c.execute("SELECT COUNT(*) FROM competitor_jobs")
    if c.fetchone()[0] == 0:
        print("Populating initial competitor jobs...")
        c.execute("SELECT competitor_id FROM competitors")
        comps = c.fetchall()
        for comp in comps:
            ingestion_pipeline.fetch_job_postings(comp["competitor_id"])
    
    # Populate initial forecasts and synthesis if empty
    c.execute("SELECT COUNT(*) FROM strategic_insights")
    if c.fetchone()[0] == 0:
        print("Populating initial strategic synthesis...")
        signals_data = forecasting_pipeline.run_forecasting_pipeline()
        synthesis_pipeline.run_synthesis(
            competitor_signals=[],
            sentiment_summary={},
            trend_forecasts=signals_data["forecasts"],
            opportunity_map=signals_data["mappings"]
        )
        briefing_pipeline.assemble_weekly_briefing(
            (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
            datetime.now().strftime("%Y-%m-%d")
        )
    conn.close()

# API Endpoints
@app.get("/api/dashboard/stats")
def get_stats():
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM competitor_snapshots")
    snaps = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM review_raw_data")
    reviews = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM trend_signals")
    trends = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM strategic_insights")
    insights = c.fetchone()[0]
    
    # Calculate average scores
    c.execute("SELECT AVG(rating) FROM review_raw_data WHERE competitor_id = 'us'")
    our_sentiment = c.fetchone()[0] or 4.5
    
    conn.close()
    
    return {
        "snapshots_count": snaps,
        "reviews_count": reviews,
        "trends_count": trends,
        "insights_count": insights,
        "our_average_rating": round(our_sentiment, 2),
        "data_freshness": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

@app.get("/api/competitors")
def get_competitors():
    competitors_list = []
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM competitors")
    comps = c.fetchall()
    for comp in comps:
        comp_id = comp["competitor_id"]
        # Fetch current sentiment
        c.execute("SELECT AVG(rating), COUNT(review_id) FROM review_raw_data WHERE competitor_id = ?", (comp_id,))
        avg_rating, rev_count = c.fetchone()
        
        # Fetch recent snapshot status
        c.execute("SELECT crawl_status, content_diff_summary FROM competitor_snapshots WHERE competitor_id = ? ORDER BY ingestion_timestamp DESC LIMIT 1", (comp_id,))
        snap = c.fetchone()
        crawl_status = snap[0] if snap else "UNKNOWN"
        last_diff = snap[1] if snap else "No crawls yet"
        
        competitors_list.append({
            "id": comp_id,
            "name": comp["name"],
            "url": comp["official_website_url"],
            "priority": comp["monitoring_priority"],
            "avg_rating": round(avg_rating or 0.0, 2),
            "review_count": rev_count or 0,
            "crawl_status": crawl_status,
            "last_change": last_diff
        })
    conn.close()
    return competitors_list

class CompetitorCreate(BaseModel):
    name: str
    official_website_url: str
    news_search_query: Optional[str] = None
    monitoring_priority: Optional[str] = "MEDIUM"

@app.post("/api/competitors")
def add_competitor(comp: CompetitorCreate):
    comp_id = comp.name.lower().replace(" ", "_")
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM competitors WHERE competitor_id = ?", (comp_id,))
    if c.fetchone()[0] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Competitor already exists.")
        
    query = comp.news_search_query or f'{comp.name} "product update" OR "pricing" OR "feature"'
    
    c.execute("""
        INSERT INTO competitors (competitor_id, name, official_website_url, news_search_query, monitoring_priority)
        VALUES (?, ?, ?, ?, ?)
    """, (comp_id, comp.name, comp.official_website_url, query, comp.monitoring_priority))
    
    conn.commit()
    conn.close()
    
    # Run initial crawls, seed reviews, and refresh full synthesis in the background/inline
    try:
        # 1. Seed competitor G2/Trustpilot reviews
        sentiment_pipeline.seed_competitor_reviews(comp_id, comp.name)
        
        # 2. Ingest crawl website, news, and jobs
        ingestion_pipeline.crawl_website(comp_id, comp.official_website_url)
        ingestion_pipeline.fetch_news_signals(comp_id, query)
        ingestion_pipeline.fetch_job_postings(comp_id)
        
        # 3. Refresh synthesis models & briefing automatically so the entire dashboard has the data
        signals_data = forecasting_pipeline.run_forecasting_pipeline()
        synthesis_pipeline.run_synthesis(
            competitor_signals=[],
            sentiment_summary={},
            trend_forecasts=signals_data["forecasts"],
            opportunity_map=signals_data["mappings"]
        )
        briefing_pipeline.assemble_weekly_briefing(
            (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
            datetime.now().strftime("%Y-%m-%d")
        )
    except Exception as e:
        print(f"Error during initial ingestion and synthesis of new competitor {comp_id}: {e}")
        
    return {"success": True, "competitor_id": comp_id}

@app.get("/api/jobs")
def get_jobs(competitor_id: Optional[str] = None):
    conn = get_db_connection()
    c = conn.cursor()
    if competitor_id:
        c.execute("SELECT * FROM competitor_jobs WHERE competitor_id = ? ORDER BY ingestion_timestamp DESC", (competitor_id,))
    else:
        c.execute("SELECT * FROM competitor_jobs ORDER BY ingestion_timestamp DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.delete("/api/competitors/{competitor_id}")
def delete_competitor(competitor_id: str):
    conn = get_db_connection()
    c = conn.cursor()
    
    # Check if competitor exists
    c.execute("SELECT COUNT(*) FROM competitors WHERE competitor_id = ?", (competitor_id,))
    if c.fetchone()[0] == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Competitor not found.")
        
    # Delete competitor
    c.execute("DELETE FROM competitors WHERE competitor_id = ?", (competitor_id,))
    
    # Delete snapshots
    c.execute("DELETE FROM competitor_snapshots WHERE competitor_id = ?", (competitor_id,))
    
    # Delete jobs
    c.execute("DELETE FROM competitor_jobs WHERE competitor_id = ?", (competitor_id,))
    
    # Delete reviews and sentiment (sentiment_scores has foreign key references to review_raw_data(review_id))
    c.execute("SELECT review_id FROM review_raw_data WHERE competitor_id = ?", (competitor_id,))
    rev_ids = [r[0] for r in c.fetchall()]
    if rev_ids:
        placeholders = ",".join("?" for _ in rev_ids)
        c.execute(f"DELETE FROM sentiment_scores WHERE source_review_id IN ({placeholders})", rev_ids)
        c.execute("DELETE FROM review_raw_data WHERE competitor_id = ?", (competitor_id,))
        
    # Delete trend signals
    c.execute("DELETE FROM trend_signals WHERE signal_id LIKE ? OR signal_id LIKE ?", (f"news_{competitor_id}_%", f"jobs_{competitor_id}_%"))
    
    conn.commit()
    conn.close()
    
    # Re-run synthesis & briefings pipeline updates
    try:
        signals_data = forecasting_pipeline.run_forecasting_pipeline()
        synthesis_pipeline.run_synthesis(
            competitor_signals=[],
            sentiment_summary={},
            trend_forecasts=signals_data["forecasts"],
            opportunity_map=signals_data["mappings"]
        )
        briefing_pipeline.assemble_weekly_briefing(
            (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
            datetime.now().strftime("%Y-%m-%d")
        )
    except Exception as e:
        print(f"Error updating pipelines after deleting competitor {competitor_id}: {e}")
        
    return {"success": True}

@app.get("/api/snapshots")
def get_snapshots(competitor_id: Optional[str] = None):
    conn = get_db_connection()
    c = conn.cursor()
    if competitor_id:
        c.execute("SELECT * FROM competitor_snapshots WHERE competitor_id = ? ORDER BY ingestion_timestamp DESC", (competitor_id,))
    else:
        c.execute("SELECT * FROM competitor_snapshots ORDER BY ingestion_timestamp DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/reviews/sentiment")
def get_sentiment():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Aggregate sentiment by competitor
    c.execute("""
        SELECT r.competitor_id, AVG(s.overall_sentiment) as avg_sentiment, COUNT(r.review_id) as count
        FROM review_raw_data r
        LEFT JOIN sentiment_scores s ON r.review_id = s.source_review_id
        GROUP BY r.competitor_id
    """)
    rows = c.fetchall()
    
    competitors_sentiment = {}
    for r in rows:
        competitors_sentiment[r["competitor_id"]] = {
            "net_sentiment": round(r["avg_sentiment"] or 0.0, 2),
            "review_count": r["count"]
        }

    # Fetch recent reviews with themes
    c.execute("""
        SELECT r.review_id, r.competitor_id, r.rating, r.review_text, s.sentiment_label, s.key_themes
        FROM review_raw_data r
        LEFT JOIN sentiment_scores s ON r.review_id = s.source_review_id
        ORDER BY r.review_date DESC LIMIT 15
    """)
    reviews = []
    for r in c.fetchall():
        d = dict(r)
        d["key_themes"] = json.loads(d["key_themes"]) if d["key_themes"] else []
        reviews.append(d)
        
    conn.close()
    return {
        "metrics": competitors_sentiment,
        "recent_reviews": reviews
    }

@app.get("/api/trends")
def get_trends():
    # Run forecasting pipeline to get fresh calculations
    pipeline_res = forecasting_pipeline.run_forecasting_pipeline()
    return pipeline_res

@app.get("/api/insights")
def get_insights():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM strategic_insights ORDER BY urgency_score DESC")
    insights_rows = c.fetchall()
    conn.close()
    
    # Run simulated analysis parameters to get SWOT and Positioning Coordinate
    # (Matches standard report from synthesis.py)
    comp_profiles = []
    synthesis_res = synthesis_pipeline.run_synthesis([], {}, [], [])
    positioning_res = synthesis_pipeline.get_positioning_analysis(comp_profiles)
    
    return {
        "insights_list": [dict(r) for r in insights_rows],
        "swot": synthesis_res["swot_assessment"],
        "summary": synthesis_res["executive_intelligence_summary"],
        "watch_list": synthesis_res["watch_list"],
        "positioning": positioning_res
    }

@app.get("/api/briefings")
def get_briefings():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM weekly_briefings ORDER BY ingestion_timestamp DESC LIMIT 5")
    rows = c.fetchall()
    conn.close()
    
    briefs = []
    for r in rows:
        d = dict(r)
        d["variants_content"] = json.loads(d["variants_content"]) if d["variants_content"] else {}
        briefs.append(d)
    return briefs

@app.post("/api/pipelines/trigger")
def trigger_pipelines():
    """
    Phase 8.1 / 8.2 Run pipelines manually and return logs.
    """
    logs = []
    
    try:
        logs.append(f"[{datetime.now().isoformat()}] Starting Pipeline Run...")
        
        # 1. Ingest Crawl Websites & News
        logs.append(f"[{datetime.now().isoformat()}] Executing website crawls, news and jobs gathering...")
        batch_records = []
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM competitors")
        comps = c.fetchall()
        for comp in comps:
            comp_id = comp["competitor_id"]
            snap = ingestion_pipeline.crawl_website(comp_id, comp["official_website_url"])
            news = ingestion_pipeline.fetch_news_signals(comp_id, comp["news_search_query"])
            jobs = ingestion_pipeline.fetch_job_postings(comp_id)
            
            batch_records.append(snap)
            logs.append(f"[{datetime.now().isoformat()}] Crawled {comp['name']} website. Crawl status: {snap['crawl_status']}")
            logs.append(f"[{datetime.now().isoformat()}] Fetched {len(news)} news signals for {comp['name']}")
            logs.append(f"[{datetime.now().isoformat()}] Fetched {len(jobs)} job listings for {comp['name']}")

        # Ingestion Quality Verification
        logs.append(f"[{datetime.now().isoformat()}] Initiating Data Quality Validation Gate...")
        val_res = validate_ingestion_batch(batch_records, len(comps), "1.0")
        logs.append(f"[{datetime.now().isoformat()}] Quality Passed: {val_res['quality_passed']} | Quality Score: {val_res['overall_quality_score']}")
        if not val_res["quality_passed"]:
            logs.append(f"[{datetime.now().isoformat()}] Validation Issues: {val_res['issues']}")
            raise HTTPException(status_code=400, detail="Data ingestion validation failed.")
            
        # 2. Run Trend Forecasting
        logs.append(f"[{datetime.now().isoformat()}] Initiating Trend Signal Forecasting & Mapping...")
        forecasting_res = forecasting_pipeline.run_forecasting_pipeline()
        logs.append(f"[{datetime.now().isoformat()}] Generated {len(forecasting_res['forecasts'])} forecasts and {len(forecasting_res['mappings'])} opportunity mappings.")
 
        # 3. Run Gemini Strategic Synthesis
        logs.append(f"[{datetime.now().isoformat()}] Initiating Gemini strategic synthesis...")
        synthesis_res = synthesis_pipeline.run_synthesis(
            competitor_signals=batch_records,
            sentiment_summary={},
            trend_forecasts=forecasting_res["forecasts"],
            opportunity_map=forecasting_res["mappings"]
        )
        logs.append(f"[{datetime.now().isoformat()}] Strategic recommendations generated. Confidence Level: {synthesis_res['confidence_level']}")
 
        # 4. Generate Weekly Intelligence Briefing
        logs.append(f"[{datetime.now().isoformat()}] Compiling weekly briefing report & stakeholder variants...")
        briefing_res = briefing_pipeline.assemble_weekly_briefing(
            (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
            datetime.now().strftime("%Y-%m-%d")
        )
        logs.append(f"[{datetime.now().isoformat()}] Weekly briefing completed successfully. Briefing ID: {briefing_res['briefing_id']}")
        
        logs.append(f"[{datetime.now().isoformat()}] Pipeline execution completed successfully.")
        
        conn.close()
        return {
            "success": True,
            "logs": logs,
            "briefing_id": briefing_res["briefing_id"]
        }
    except Exception as e:
        logs.append(f"[{datetime.now().isoformat()}] Pipeline failed with critical error: {e}")
        try:
            conn.close()
        except:
            pass
        return {
            "success": False,
            "logs": logs,
            "error": str(e)
        }

@app.get("/api/news/search")
def search_news(q: Optional[str] = ""):
    if not q:
        return []

    api_key = config.GEMINI_API_KEY
    use_real_gemini = bool(api_key) and not api_key.startswith("AQ.Ab8RN")
    
    if use_real_gemini:
        try:
            import httpx
            prompt = f"""
            You are a real-time tech industry intelligence engine. Retrieve and synthesize recent tech industry news, product announcements, and articles for the search query: "{q}".

            Analyze the query and return a list of 3-5 news articles/signals. For each article, provide:
            1. headline: The title of the article
            2. source: The news publisher/source (e.g. TechCrunch, VentureBeat, Reuters, Bloomberg)
            3. publication_date: Format as YYYY-MM-DD
            4. url: A realistic URL for the article
            5. summary: 2-3 sentences explaining the news content
            6. strategic_implication: 2-3 sentences explaining what this means for a competitor product in Enterprise Collaboration & Team Communication (like Slack, Microsoft Teams, Zoom or MarketPulse Connect)
            7. relevance_score: A float between 1.0 and 10.0 indicating importance.

            Return a valid JSON array of objects matching this schema. Output ONLY valid raw JSON. Do not include markdown fences, code blocks, or formatting.
            [
              {{
                "headline": "...",
                "source": "...",
                "publication_date": "...",
                "url": "...",
                "summary": "...",
                "strategic_implication": "...",
                "relevance_score": 8.5
              }}
            ]
            """
            headers = {
                "Content-Type": "application/json",
                "X-goog-api-key": api_key
            }
            body = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.3
                }
            }
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                resp_json = resp.json()
                raw_text = resp_json["candidates"][0]["content"]["parts"][0]["text"]
            
            return json.loads(raw_text)
        except Exception as e:
            print(f"Error calling Gemini in news search: {e}. Falling back to simulation mode.")

    q_lower = q.lower()
    simulated_news = []
    
    if "slack" in q_lower:
        simulated_news = [
            {
                "headline": "Slack rolls out Pro pricing adjustment alongside new workflow automation tools",
                "source": "TechCrunch",
                "publication_date": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "url": "https://techcrunch.com/slack-pro-pricing-adjustments-workflows",
                "summary": "Slack announced a minor price increase for its Pro subscription model, citing the development and integration of native workflow builders and AI summarizers.",
                "strategic_implication": "This creates pricing friction for small-to-medium teams. MarketPulse Connect should launch campaigns focusing on its fixed, competitive tier pricing.",
                "relevance_score": 8.2
            },
            {
                "headline": "Security audits flag third-party app leaks in Slack workspace integrations",
                "source": "VentureBeat",
                "publication_date": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"),
                "url": "https://venturebeat.com/slack-workspace-integrations-security-audit",
                "summary": "Recent security compliance audits reveal that external webhook integrations in legacy Slack workspaces are leaking metadata. Recommendation is to restrict permissions.",
                "strategic_implication": "This directly validates our differentiator of native, end-to-end encrypted collaboration. We must target security-sensitive prospects.",
                "relevance_score": 9.0
            },
            {
                "headline": "Slack Huddles gets native live translation and transcription features",
                "source": "Bloomberg",
                "publication_date": (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d"),
                "url": "https://bloomberg.com/slack-huddles-live-transcription-translation",
                "summary": "Slack introduced real-time live transcribing for its Huddles voice feature to compete directly with Zoom's AI Companion and Microsoft's Copilot.",
                "strategic_implication": "This puts pressure on our low-latency audio rooms. We should highlight our local-first caching and zero-trust logging capability.",
                "relevance_score": 7.5
            }
        ]
    elif "teams" in q_lower or "microsoft" in q_lower:
        simulated_news = [
            {
                "headline": "European Commission formalizes Microsoft Teams bundling investigation",
                "source": "Reuters",
                "publication_date": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
                "url": "https://reuters.com/eu-microsoft-teams-bundling-investigation",
                "summary": "The European Commission is moving forward with antitrust actions against Microsoft for bundling Teams with Office 365, forcing them to offer standalone licenses.",
                "strategic_implication": "This unbundling opens a direct sales window in European enterprises. Large clients will actively evaluate independent messaging solutions.",
                "relevance_score": 9.5
            },
            {
                "headline": "Microsoft Teams launches low-bandwidth AI audio compression codec",
                "source": "ZDNet",
                "publication_date": (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d"),
                "url": "https://zdnet.com/teams-ai-audio-compression-codec",
                "summary": "Microsoft is rolling out a proprietary audio compression codec that uses machine learning to ensure high-fidelity voice transmission even at 60% packet loss.",
                "strategic_implication": "Our low-latency rooms will face stiff competition in regions with poor connectivity. Engineering should benchmark our performance against this new update.",
                "relevance_score": 8.0
            }
        ]
    elif "zoom" in q_lower:
        simulated_news = [
            {
                "headline": "Zoom Workplace compliance suite achieves FedRAMP High Authorization status",
                "source": "Federal Computer Week",
                "publication_date": (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d"),
                "url": "https://fcw.com/zoom-workplace-achieves-fedramp-high",
                "summary": "Zoom has successfully completed the rigorous audit process to secure FedRAMP High status, allowing federal agencies to use Zoom Workplace for highly sensitive data.",
                "strategic_implication": "Zoom is locking down the government sector. We must focus our federal sales strategies on specific encrypted niches they cannot serve.",
                "relevance_score": 8.8
            },
            {
                "headline": "Zoom integrates multi-language translation into Workplace workspace",
                "source": "TechCrunch",
                "publication_date": (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
                "url": "https://techcrunch.com/zoom-workplace-multi-language-translation",
                "summary": "Zoom added real-time translation for 15 additional languages in meetings and chats to support global hybrid collaboration teams.",
                "strategic_implication": "This matches standard localization pipelines. We should evaluate if third-party translation API integrations are needed in our roadmap.",
                "relevance_score": 7.0
            }
        ]
    elif "security" in q_lower or "encrypt" in q_lower:
        simulated_news = [
            {
                "headline": "Financial regulators double down on messaging compliance and security audits",
                "source": "Wall Street Journal",
                "publication_date": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
                "url": "https://wsj.com/sec-fines-unapproved-messaging-channels",
                "summary": "The SEC and CFTC have levied new fines against major banking firms for using non-compliant channels. Security audits are enforcing strict workspace logging.",
                "strategic_implication": "Directly supports MarketPulse Connect's secure auditing feature set. Perfect campaign hook for financial sales pipeline.",
                "relevance_score": 9.2
            },
            {
                "headline": "Zero-Trust enterprise communications architecture becomes default compliance standard",
                "source": "Wired",
                "publication_date": (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d"),
                "url": "https://wired.com/zero-trust-communications-compliance-standard",
                "summary": "A coalition of tech firms and standards bodies have published guidelines designating zero-trust, client-side encrypted channels as the benchmark standard.",
                "strategic_implication": "Validates our design choices. We can position our platform as ahead of the regulatory curve.",
                "relevance_score": 8.7
            }
        ]
    elif "ai" in q_lower or "chat" in q_lower or "generative" in q_lower:
        simulated_news = [
            {
                "headline": "Generative AI agent orchestration layers face security reviews in SaaS",
                "source": "InfoQ",
                "publication_date": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"),
                "url": "https://infoq.com/generative-ai-agents-saas-security",
                "summary": "Experts warn that generative AI chat agents integrated directly into team threads can execute arbitrary commands or leak files if prompts are hijacked.",
                "strategic_implication": "We must verify that our native AI agents have strict sandbox permissions and cannot read encrypted databases unauthorized.",
                "relevance_score": 8.9
            },
            {
                "headline": "Industry report predicts AI summaries will replace 40% of channel browsing",
                "source": "Gartner",
                "publication_date": (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d"),
                "url": "https://gartner.com/ai-summaries-replace-channel-browsing-report",
                "summary": "Research suggests that context-aware AI summary dashboards are dramatically reducing active chat room browsing by delivering structured highlights.",
                "strategic_implication": "Reinforces our focus on high-fidelity summaries. We should continue optimizing our synthesis pipeline.",
                "relevance_score": 8.1
            }
        ]
    else:
        simulated_news = [
            {
                "headline": f"Tech industry reports breakthrough developments in {q} solutions",
                "source": "TechCrunch",
                "publication_date": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                "url": f"https://techcrunch.com/tech-breakthroughs-in-{q.replace(' ', '-')}",
                "summary": f"Industry analysis indicates rapid evolution in services around {q}, showing high adoption rates in enterprises seeking to optimize operational efficiency.",
                "strategic_implication": f"This trend highlights the market importance of {q}. We should assess how our product Connect can integrate or support this technology.",
                "relevance_score": 7.8
            },
            {
                "headline": f"Analysts debate the long-term impact of {q} on team productivity",
                "source": "VentureBeat",
                "publication_date": (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d"),
                "url": f"https://venturebeat.com/analysts-debate-{q.replace(' ', '-')}-productivity",
                "summary": f"A roundtable of technology officers discussed how {q} is restructuring digital workplace communication, highlighting security and cost as the main factors.",
                "strategic_implication": f"To stay ahead, we should position our solutions to address the security concerns associated with adopting {q}.",
                "relevance_score": 7.2
            }
        ]

    return simulated_news

# Serve static dashboard frontend
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

# CLI Commands runner
def run_cli():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "server"
    if cmd == "seed":
        init_db()
        sentiment_pipeline.ingest_mock_reviews()
        print("Database seeded with customer reviews.")
    elif cmd == "run-all":
        init_db()
        print("Executing pipeline triggers via CLI...")
        res = trigger_pipelines()
        print("Pipeline outcome:")
        print(json.dumps(res, indent=2))
    elif cmd == "server":
        uvicorn.run("backend.main:app", host="127.0.0.1", port=config.PORT, reload=True)
    else:
        print(f"Unknown command: {cmd}")
        print("Usage: python backend/main.py [seed | run-all | server]")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_cli()
    else:
        # Default: run server
        uvicorn.run("backend.main:app", host="127.0.0.1", port=config.PORT, reload=True)
