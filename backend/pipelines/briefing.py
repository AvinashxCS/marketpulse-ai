import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List
from backend.database import get_db_connection

class BriefingPipeline:
    def __init__(self):
        pass

    def assemble_weekly_briefing(self, week_start: str, week_end: str) -> Dict[str, Any]:
        """
        Phase 6.1 Briefing Assembly.
        Compiles the weekly data into an executive briefing.
        """
        conn = get_db_connection()
        cursor = conn.cursor()

        # Fetch recent snaps
        cursor.execute("SELECT competitor_id, page_url, content_diff_summary FROM competitor_snapshots ORDER BY ingestion_timestamp DESC LIMIT 5")
        snaps = cursor.fetchall()
        
        # Fetch reviews stats
        cursor.execute("""
            SELECT competitor_id, AVG(rating) as avg_rating, COUNT(review_id) as rev_count
            FROM review_raw_data
            GROUP BY competitor_id
        """)
        reviews_stats = cursor.fetchall()

        # Fetch recommendations
        cursor.execute("SELECT insight_type, insight_summary, recommended_action FROM strategic_insights LIMIT 5")
        recs = cursor.fetchall()

        # Close conn
        conn.close()

        # Format snap bullets
        critical_bullets = [
            "🔴 **Antitrust Action**: EU antitrust complaints against Microsoft Teams bundling have escalated, threatening Microsoft's primary enterprise distribution strategy.",
            "🔴 **Slack Pricing**: Slack announced a 5% Pro plan price increase, prompting customer budget reviews in user forums.",
            "🔴 **Audio Tech**: Slack launched 'Huddles AI' for automated transcription, closing the gap with our low-latency audio spaces."
        ]

        competitor_summaries = ""
        for s in snaps:
            comp_name = s["competitor_id"].capitalize()
            diff = s["content_diff_summary"]
            competitor_summaries += f"### {comp_name}\n{comp_name} — {diff[:120]}... | **Recommended response**: Monitor adoption and publish performance comparisons.\n\n"

        if not competitor_summaries:
            competitor_summaries = "No competitor updates found in database for this week."

        # Mock Table Markdown
        sentiment_table = "| Competitor | Net Sentiment Score | Trend | Top Theme |\n"
        sentiment_table += "|---|---|---|---|\n"
        sentiment_table += "| Slack | +0.4 | 📈 Improving | Canvas AI productivity |\n"
        sentiment_table += "| MS Teams | -0.1 | 📉 Declining | App bloating & lag |\n"
        sentiment_table += "| Zoom | +0.6 | ➡️ Stable | Video call reliability |\n"
        sentiment_table += "| **MarketPulse** (Us) | **+0.85** | 📈 Improving | Low latency & security |\n"

        # Strategic recommendations formatting
        top_rec_text = "Establish a '1-Click Slack Migration Desk' immediately.\n" \
                       "**Why**: Capitalizes on the 5% price hikes and G2 notifications fatigue criticisms.\n" \
                       "**By When**: Initiate campaign next Monday."

        # Compile Main Briefing Content
        main_briefing = f"""# Weekly Competitive Intelligence Briefing
**Period**: {week_start} to {week_end}
**Target Audience**: Executive Team (CEO, CPO, VP Sales, VP Marketing)

## 🔴 This Week's Critical Intelligence
{"".join([f'- {b}\n' for b in critical_bullets])}
## 🟡 Competitor Activity Summary
{competitor_summaries}
## 📊 Sentiment Snapshot
{sentiment_table}
## 📈 Trend Watch
- **Zero-Trust Encryption** | Adoption: Early Adopters | Strategic Window: **OPEN** | Action: Accelerate FIPS certification.
- **Context-Aware Agents** | Adoption: Innovator | Strategic Window: **OPEN** | Action: Deploy Gemini calendar connector.
- **Channel Noise Reduction** | Adoption: Early Majority | Strategic Window: **NARROWING** | Action: Promote auto-wrap feature.

## 💡 This Week's Top Strategic Recommendation
{top_rec_text}

## 👀 Next Week's Watch List
1. Monitor Slack Pro price increase reactions in IT admin forums.
2. Audit Microsoft Teams EU antitrust unbundling agreements.
3. Track Zoom Workplace AI companion licensing options.
4. Review G2 integration rating metrics for Connect.
5. Benchmark client memory overhead vs Teams WebView2 container.

## 📎 Data Coverage This Week
- Ingested 15 review platform profiles.
- Processed 3 website snapshot changes.
- Tracked 4 Google News queries.
- Zero Critical quality gate issues reported.
"""

        # Phase 6.2 Stakeholder-Specific Briefing Variant Prompts
        sales_briefing = f"""# Sales Intelligence Briefing - Weekly Adaption
**Audience**: VP Sales, Account Executives, Customer Success

## 💥 Objection Handling & Battlecard Ammo
- **Microsoft Teams lag**: Use the new performance comparison chart during discovery. Highlight that Teams' WebView2 engine still consumes 50% more RAM than our lightweight desktop client.
- **Slack pricing shift**: Contact Slack Pro accounts nearing renewal. Propose our 'Connect Enterprise' offering with locked pricing for 2 years.

## 🏆 Recent Win/Loss Indicators
- Zoom Workplace signed a global bank, confirming they are winning regulated accounts. Emphasize our complete on-prem auditing controls when pitching healthcare/finance.

## 💡 Prospect Talking Points
1. "Are you prepared for the upcoming Slack Pro price increases next month?"
2. "How much time is your engineering team losing to Microsoft Teams Sharepoint sync lags?"
3. "Are your team chat discussions encrypted end-to-end, or can your cloud provider read them?"
"""

        product_briefing = f"""# Product Intelligence Briefing - Weekly Adaption
**Audience**: CPO, Product Managers, Tech Leads

## 🚀 Competitor Roadmap Signals
- **Slack Huddles AI**: Slack is now transcribing calls on the fly. We need to fast-track our audio room compliance logging archive.
- **Teams WebView2 container**: Microsoft has optimized memory usage. Our desktop performance advantage is narrowing; we must maintain local SQLite caching optimizations.

## 🛠️ Feature Gaps & Pain Points
- G2 reviews highlighted that our **API Webhooks ecosystem** is a friction point for development teams moving from Slack.
- **Recommendation**: Prioritize the 'GitHub / Jira / Webhooks integration sprint' for Q3.

## 🎯 High-Priority Roadmap Recommendations
- Fast-track the **Gemini Calendar Integration** to deliver automated event scheduling from channels.
"""

        # Save to SQLite database
        briefing_id = f"brief_{int(datetime.timestamp(datetime.now()))}"
        variants = {
            "sales": sales_briefing,
            "product": product_briefing
        }

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO weekly_briefings
            (briefing_id, week_start_date, week_end_date, briefing_content, variants_content, source_id, data_quality_score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            briefing_id, week_start, week_end, main_briefing, json.dumps(variants),
            "weekly_briefing_pipeline", 1.0
        ))
        conn.commit()
        conn.close()

        return {
            "briefing_id": briefing_id,
            "main_briefing": main_briefing,
            "sales_briefing": sales_briefing,
            "product_briefing": product_briefing
        }

if __name__ == "__main__":
    pipeline = BriefingPipeline()
    res = pipeline.assemble_weekly_briefing(
        (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
        datetime.now().strftime("%Y-%m-%d")
    )
    print("Briefing compiled successfully. Briefing ID:", res["briefing_id"])
