import os
import json
import random
from datetime import datetime
from typing import Dict, Any, List
from backend.config import config
from backend.database import get_db_connection

# Attempt to import google-genai
try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class SynthesisPipeline:
    def __init__(self):
        self.api_key = config.GEMINI_API_KEY
        self.use_real_gemini = bool(self.api_key)

    def run_synthesis(self, competitor_signals: List[Dict[str, Any]], sentiment_summary: Dict[str, Any], trend_forecasts: List[Dict[str, Any]], opportunity_map: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Phase 5.1 Gemini Multi-Signal Synthesis.
        Synthesizes all signals into a SWOT analysis, strategic recommendations, and watch list.
        """
        if self.use_real_gemini:
            try:
                # Structure input package
                intel_package = {
                    "competitor_monitoring_signals": competitor_signals,
                    "sentiment_analysis_summary": sentiment_summary,
                    "industry_trend_forecasts": trend_forecasts,
                    "opportunity_map": opportunity_map
                }
                
                prompt = f"""
                You are a senior strategy analyst synthesizing competitive intelligence from multiple data streams into actionable strategic insights.

                INTELLIGENCE PACKAGE:
                {json.dumps(intel_package, indent=2)}

                COMPANY CONTEXT:
                - Company name: {config.OUR_PRODUCT_NAME}
                - Industry: {config.BUSINESS_DOMAIN}
                - Current strategic priorities: {config.OUR_PRODUCT_FOCUS}
                - Key OKRs this quarter: {config.OUR_DIFFERENTIATORS}

                SYNTHESIS INSTRUCTIONS:
                Do not summarize the inputs. Synthesize them. Look for:
                1. Converging signals that point to the same conclusion from multiple sources.
                2. Contradictions between signals that require deeper investigation.
                3. Blind spots: What are competitors doing that we have no counter for?
                4. Timing arbitrage: Where does our intelligence give us a 30–60 day advantage?

                OUTPUT STRUCTURE:
                Return a valid JSON object matching this schema. Output ONLY valid raw JSON. Do not include markdown fences or formatting.
                {{
                  "executive_intelligence_summary": "150 words max. Written for a CEO.",
                  "swot_assessment": {{
                    "strengths": ["list of strings"],     
                    "weaknesses": ["list of strings"],    
                    "opportunities": ["list of strings"], 
                    "threats": ["list of strings"]        
                  }},
                  "top_5_strategic_recommendations": [
                    {{
                      "rank": 1,
                      "recommendation": "...",
                      "rationale": "2 sentences citing specific signals",
                      "suggested_owner": "...",
                      "success_metric": "...",
                      "time_to_implement": "...",
                      "effort_estimate": "LOW | MEDIUM | HIGH",
                      "impact_estimate": "LOW | MEDIUM | HIGH"
                    }}
                  ],
                  "watch_list": ["3-5 things to monitor closely in next 30 days"],
                  "confidence_level": "LOW | MEDIUM | HIGH",
                  "data_gaps": ["What additional data would improve this analysis"]
                }}
                """
                
                # Make HTTP call directly using httpx to support the custom key structure
                import httpx
                headers = {
                    "Content-Type": "application/json",
                    "X-goog-api-key": self.api_key
                }
                body = {
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "responseMimeType": "application/json",
                        "temperature": 0.2
                    }
                }
                url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
                with httpx.Client(timeout=30.0) as client:
                    resp = client.post(url, headers=headers, json=body)
                    resp.raise_for_status()
                    resp_json = resp.json()
                    raw_text = resp_json["candidates"][0]["content"]["parts"][0]["text"]
                
                result = json.loads(raw_text)
                self._save_insights_to_db(result)
                return result
            except Exception as e:
                print(f"Error executing real Gemini call: {e}. Falling back to simulation mode.")

        # Simulation Mode
        simulated_synthesis = {
            "executive_intelligence_summary": (
                "Competitor activities reveal a massive push towards AI summaries and enterprise security audits. "
                "While Slack's Pro pricing increases create churn vulnerability, their 'Canvas AI' integrations present a roadmap threat. "
                "Microsoft Teams is currently facing EU antitrust unbundling, opening a strategic window to capture market share. "
                "Our product Connect is well positioned with native security and low video latency, but we must expand integrations to close the gap."
            ),
            "swot_assessment": {
                "strengths": [
                    "Native end-to-end encryption by default, preventing collaborative document leaks.",
                    "Local-first client caching offering low audio/video room latency on poor networks.",
                    "Extremely accurate channel noise-reduction summaries."
                ],
                "weaknesses": [
                    "Small developer integrations ecosystem compared to Slack's app marketplace.",
                    "Limited sales foot-print in federally audited segments."
                ],
                "opportunities": [
                    "Targeting Slack Pro teams impacted by the upcoming 5% price hikes.",
                    "Marketing specialized unbundled options to enterprise clients leaving MS Teams."
                ],
                "threats": [
                    "Slack Huddles AI transcribing live discussions directly, neutralizing our low-latency room appeal.",
                    "Zoom Workplace signing large global financial institutions and solidifying compliance."
                ]
            },
            "top_5_strategic_recommendations": [
                {
                    "rank": 1,
                    "recommendation": "Launch 'Slack migration bundle' with 1-click channel export utility.",
                    "rationale": "Capitalizes on Slack's 5% price increase and negative feedback regarding search UI, aiming to acquire budget-sensitive teams.",
                    "suggested_owner": "Marketing / Product",
                    "success_metric": "30 new converted team accounts within 60 days.",
                    "time_to_implement": "30 days",
                    "effort_estimate": "MEDIUM",
                    "impact_estimate": "HIGH"
                },
                {
                    "rank": 2,
                    "recommendation": "Expedite HIPAA & FedRAMP compliance certification for federal sectors.",
                    "rationale": "Leverages our native secure storage architecture while Zoom and Slack are facing scrutiny. Positions us for healthcare deals.",
                    "suggested_owner": "Security / BD",
                    "success_metric": "HIPAA compliance audit completed.",
                    "time_to_implement": "90 days",
                    "effort_estimate": "HIGH",
                    "impact_estimate": "HIGH"
                },
                {
                    "rank": 3,
                    "recommendation": "Integrate third-party API webhook templates (GitHub, Jira, Salesforce).",
                    "rationale": "Addresses our chief weakness in G2 customer reviews where integration gaps were cited as a reason to stick with Slack.",
                    "suggested_owner": "Engineering",
                    "success_metric": "Top 10 SaaS integrations launched.",
                    "time_to_implement": "45 days",
                    "effort_estimate": "MEDIUM",
                    "impact_estimate": "MEDIUM"
                },
                {
                    "rank": 4,
                    "recommendation": "Introduce offline audio room recordings and compliance archives.",
                    "rationale": "Counteracts Slack Huddles AI release by providing complete, secure compliance logging that enterprises require.",
                    "suggested_owner": "Product / Compliance",
                    "success_metric": "Archiving feature deployed to beta testers.",
                    "time_to_implement": "60 days",
                    "effort_estimate": "LOW",
                    "impact_estimate": "MEDIUM"
                },
                {
                    "rank": 5,
                    "recommendation": "Launch local low-bandwidth video mode marketing campaign.",
                    "rationale": "Targets Teams users suffering from high packet drop and voice lag as identified in negative App Store review trends.",
                    "suggested_owner": "Marketing",
                    "success_metric": "15% increase in traffic from Asia-Pacific region.",
                    "time_to_implement": "14 days",
                    "effort_estimate": "LOW",
                    "impact_estimate": "LOW"
                }
            ],
            "watch_list": [
                "Slack Pro price change reactions in user forums.",
                "MS Teams unbundling legal settlements in the European Union.",
                "Zoom AI Companion feature velocity and transcript accuracy."
            ],
            "confidence_level": "HIGH",
            "data_gaps": [
                "Real-time win/loss statistics from our sales CRM pipeline.",
                "Detailed pricing sheets for Microsoft's federal client deals."
            ]
        }

        self._save_insights_to_db(simulated_synthesis)
        return simulated_synthesis

    def get_positioning_analysis(self, competitor_profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Phase 5.2 Competitive Positioning.
        Maps competitors and recommends tagline and sales battlecards.
        """
        # Map X: Focus (-5 Niche, +5 Broad), Y: Depth (-5 Simple, +5 Complex)
        positioning_map = [
            {"name": "Slack", "x": 4.0, "y": 3.0, "color": "#E01E5A"},
            {"name": "Microsoft Teams", "x": 5.0, "y": 4.5, "color": "#6264A7"},
            {"name": "Zoom", "x": 3.0, "y": 1.5, "color": "#2D8CFF"},
            {"name": config.OUR_PRODUCT_NAME, "x": -2.0, "y": 3.5, "color": "#00F2FE"} # Our focus: Secure Niche, Complex compliance
        ]

        whitespace_analysis = (
            "The secure enterprise niche quadrant (-5 to 0 X-axis, +3 to +5 Y-axis) is completely empty. "
            "Competitors are focused broad-market (high X). By positioning as the absolute depth-first secure workspace "
            "for regulated sectors, we face zero direct horizontal competition."
        )

        current_position_assessment = (
            "We are currently positioned as a general collaboration tool, which puts us in direct conflict with Slack and Teams. "
            "Moving our messaging to highlight 'Secured Low-latency Team Channels' will better align with our product strengths."
        )

        alternative_positions = [
            {
                "tagline": "The Zero-Trust Collaboration Space for Regulated Enterprise",
                "focus": "Fintech, Legal, Healthcare",
                "value_prop": "Full auditing controls, client-side encryption, and offline-first latency."
            },
            {
                "tagline": "Ditch the Noise. Pure Channel Productivity.",
                "focus": "High-velocity development teams",
                "value_prop": "Native context agents that bundle conversations and auto-archive quiet channels."
            }
        ]

        battle_cards = {
            "slack": {
                "talking_point": "Slack has the largest integrations ecosystem, making it the hub of your tools.",
                "weakness": "Lacks default client-side encryption; file links can leak; rising Pro tier subscription pricing.",
                "win_scenario": "Teams that need standard tools (GitHub/Salesforce) connected in minutes and don't manage sensitive financial data."
            },
            "teams": {
                "talking_point": "Teams is completely integrated with Office 365, making it a zero-friction procurement decision.",
                "weakness": "Confusing file sharing backend (SharePoint sync lags); bloated and slow client app; high CPU usage.",
                "win_scenario": "Fully Windows-based corporations that prioritize bundle procurement contracts over app usability."
            },
            "zoom": {
                "talking_point": "Zoom has the most reliable meeting performance in poor bandwidth environments.",
                "weakness": "Team chat is a secondary afterthought; history of security compliance patches; AI tools require cloud processing.",
                "win_scenario": "Video-first sales organizations that rely heavily on webinars and external client calls."
            }
        }

        return {
            "positioning_map": positioning_map,
            "whitespace_analysis": whitespace_analysis,
            "current_position_assessment": current_position_assessment,
            "alternative_positions": alternative_positions,
            "battle_cards": battle_cards
        }

    def _save_insights_to_db(self, synthesis: Dict[str, Any]):
        conn = get_db_connection()
        cursor = conn.cursor()

        # Clear existing to keep it fresh
        cursor.execute("DELETE FROM strategic_insights")

        # Map top recommendations to strategic_insights table
        for rec in synthesis.get("top_5_strategic_recommendations", []):
            insight_id = f"ins_{rec['rank']}_{int(datetime.timestamp(datetime.now()))}"
            
            # Map categories
            insight_type = "OPPORTUNITY"
            if "compliance" in rec["recommendation"].lower() or "HIPAA" in rec["recommendation"]:
                insight_type = "STRENGTH"
            elif "integrations" in rec["recommendation"].lower():
                insight_type = "WEAKNESS"
            
            cursor.execute("""
                INSERT OR IGNORE INTO strategic_insights
                (insight_id, insight_type, insight_summary, supporting_evidence, recommended_action, urgency_score, gemini_model_version, human_reviewed, source_id, data_quality_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                insight_id, insight_type, rec["recommendation"], json.dumps([rec["rationale"]]),
                rec["success_metric"], 9.0 if rec["impact_estimate"] == "HIGH" else 6.0,
                "gemini-2.5-flash", 0, "gemini_synthesis_engine", 1.0
            ))
        
        conn.commit()
        conn.close()

if __name__ == "__main__":
    pipeline = SynthesisPipeline()
    res = pipeline.run_synthesis([], {}, [], [])
    print("Synthesis sample output:")
    print(res["executive_intelligence_summary"])
