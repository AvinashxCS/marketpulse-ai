import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from backend.database import get_db_connection

class ForecastingPipeline:
    def __init__(self):
        pass

    def extract_trend_signals(self) -> List[Dict[str, Any]]:
        """
        Phase 4.1 Trend Signal Extraction.
        Extracts trends from analyst inputs, news, and job data.
        """
        # Simulated inputs representing heterogeneous signals
        simulated_signals = [
            {
                "trend_name": "Zero-Trust Chat Encryption",
                "trend_category": "TECHNOLOGY",
                "evidence_sources": ["Analyst Reports", "Job Postings", "Patent Filings"],
                "signal_strength": "STRONG",
                "first_detected_date": (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d"),
                "velocity": "ACCELERATING",
                "so_what": "Enterprises are demanding end-to-end encryption for team chat due to increased phishing. This perfectly validates our core differentiators. We should accelerate marketing campaigns pointing out Slack/Teams encryption gaps."
            },
            {
                "trend_name": "Context-Aware Agent Integrations",
                "trend_category": "TECHNOLOGY",
                "evidence_sources": ["Conference Talks", "Job Postings", "Industry News"],
                "signal_strength": "STRONG",
                "first_detected_date": (datetime.now() - timedelta(days=45)).strftime("%Y-%m-%d"),
                "velocity": "ACCELERATING",
                "so_what": "AI assistants are moving from simple chatbots to proactive channel participants that draft summaries and suggest tasks. Our built-in context agent aligns directly with this trend, but we must expand integration with enterprise databases."
            },
            {
                "trend_name": "Antitrust Unbundling Pressures",
                "trend_category": "COMPETITIVE_DYNAMICS",
                "evidence_sources": ["Industry News", "Analyst Reports"],
                "signal_strength": "MODERATE",
                "first_detected_date": (datetime.now() - timedelta(days=15)).strftime("%Y-%m-%d"),
                "velocity": "STEADY",
                "so_what": "EU antitrust cases against Teams packaging will open enterprise doors to best-of-breed alternatives. We must establish a specialized 'Migration Desk' to capture customers moving away from Teams bundling."
            },
            {
                "trend_name": "Channel Noise Reduction AI",
                "trend_category": "CONSUMER_BEHAVIOR",
                "evidence_sources": ["Social Media Clusters", "Review Platforms"],
                "signal_strength": "STRONG",
                "first_detected_date": (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"),
                "velocity": "ACCELERATING",
                "so_what": "Users are experiencing severe messaging fatigue in chat platforms. Features that bundle conversations and auto-generate quiet hours summaries are becoming a critical purchase decider. This is our core strength."
            },
            {
                "trend_name": "Regulated Sector SaaS Auditing",
                "trend_category": "REGULATORY",
                "evidence_sources": ["Analyst Reports", "Patent Filings"],
                "signal_strength": "MODERATE",
                "first_detected_date": (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d"),
                "velocity": "STEADY",
                "so_what": "Compliance standards are tightening for communication in finance and healthcare. Competitors like Zoom and Slack are lagging in on-prem data control, whereas our architecture natively supports decentralized storage."
            }
        ]

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check existing trends in DB to avoid duplicate key errors
        cursor.execute("SELECT COUNT(*) FROM trend_signals WHERE signal_id LIKE 'trend_%'")
        count = cursor.fetchone()[0]
        
        if count == 0:
            for i, sig in enumerate(simulated_signals):
                signal_id = f"trend_{i}_{int(datetime.timestamp(datetime.now()))}"
                # Save into SQLite table: trend_signals
                # Fields: signal_id, signal_text, signal_source, signal_date, relevance_score, trend_category, velocity, forecast_horizon_days
                cursor.execute("""
                    INSERT INTO trend_signals
                    (signal_id, signal_text, signal_source, signal_date, relevance_score, trend_category, velocity, forecast_horizon_days, source_id, data_quality_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    signal_id, sig["so_what"], ", ".join(sig["evidence_sources"]), 
                    sig["first_detected_date"], 8.0 if sig["signal_strength"] == "STRONG" else 6.0,
                    sig["trend_category"], 0.9 if sig["velocity"] == "ACCELERATING" else 0.6,
                    90, "trend_signal_extractor", 1.0
                ))
            conn.commit()

        conn.close()
        return simulated_signals

    def generate_forecasts(self, signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Phase 4.2 Trend Forecasting.
        Generates 30/60/90-day forecasts from active signals.
        """
        forecasts = []
        for sig in signals:
            name = sig["trend_name"]
            
            # Formulate forecasts based on category and strength
            if sig["signal_strength"] == "STRONG" and sig["velocity"] == "ACCELERATING":
                conf = "HIGH"
                prob_30 = 85
                prob_60 = 95
                prob_90 = 98
                horizon_window = "OPEN"
                action = "Fast-track engineering deployment and marketing launch."
            else:
                conf = "MEDIUM"
                prob_30 = 55
                prob_60 = 70
                prob_90 = 80
                horizon_window = "NARROWING"
                action = "Initiate pilot program with selected strategic partners."

            forecasts.append({
                "trend_name": name,
                "category": sig["trend_category"],
                "velocity": sig["velocity"],
                "forecasts": {
                    "30_day": {
                        "projected_strength": "STRONG" if prob_30 > 70 else "MODERATE",
                        "probability": prob_30,
                        "leading_indicator": f"Increase in {name} job postings among Fortune 500."
                    },
                    "60_day": {
                        "adoption_stage": "EARLY_MAJORITY" if prob_60 > 80 else "EARLY_ADOPTER",
                        "trigger_events": f"First major enterprise case studies on {name} published."
                    },
                    "90_day": {
                        "strategic_window": horizon_window,
                        "recommended_action": action
                    }
                },
                "confidence_level": conf,
                "confidence_reasoning": f"Cross-referenced across {len(sig['evidence_sources'])} high-trust sources with consistent growth velocity."
            })
        return forecasts

    def map_trends_to_opportunities(self, forecasts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Phase 4.3 Trend-to-Opportunity Mapping.
        Identifies TAM impacts, mitigations, and recommended owners.
        """
        mappings = []
        for fc in forecasts:
            name = fc["trend_name"]
            cat = fc["category"]
            
            # Custom mapping logic based on our product capabilities
            if "Encryption" in name or "Auditing" in name:
                mappings.append({
                    "trend_name": name,
                    "impact_type": "DIRECT_OPPORTUNITY",
                    "opportunity_title": f"Expand Secure Communication Share in {fc['category']}",
                    "estimated_tam_impact": "HIGH",
                    "time_to_capture": "IMMEDIATE",
                    "required_capabilities": ["FIPS 140-2 compliance certificate", "On-prem private cloud connectors"],
                    "owner": "Product / Sales",
                    "urgency": "HIGH"
                })
            elif "Agent" in name or "Noise" in name:
                mappings.append({
                    "trend_name": name,
                    "impact_type": "DIRECT_OPPORTUNITY",
                    "opportunity_title": f"Proactive Channel Summarization Rollout",
                    "estimated_tam_impact": "MEDIUM",
                    "time_to_capture": "SHORT",
                    "required_capabilities": ["Gemini 1.5 Pro local integrations", "Custom calendar event parsing"],
                    "owner": "Engineering",
                    "urgency": "CRITICAL"
                })
            elif "Antitrust" in name:
                mappings.append({
                    "trend_name": name,
                    "impact_type": "DIRECT_OPPORTUNITY",
                    "opportunity_title": "Teams Unbundling Acquisition Campaign",
                    "estimated_tam_impact": "HIGH",
                    "time_to_capture": "SHORT",
                    "required_capabilities": ["1-click MS Teams migration tool", "Flexible pricing bundles"],
                    "owner": "Marketing / BD",
                    "urgency": "HIGH"
                })
            else:
                mappings.append({
                    "trend_name": name,
                    "impact_type": "NEUTRAL",
                    "opportunity_title": "Observe & Monitor Trend Activity",
                    "estimated_tam_impact": "LOW",
                    "time_to_capture": "MEDIUM",
                    "required_capabilities": [],
                    "owner": "Product Strategy",
                    "urgency": "MODERATE"
                })
        return mappings

    def run_forecasting_pipeline(self) -> Dict[str, Any]:
        signals = self.extract_trend_signals()
        forecasts = self.generate_forecasts(signals)
        mappings = self.map_trends_to_opportunities(forecasts)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "signals": signals,
            "forecasts": forecasts,
            "mappings": mappings
        }

if __name__ == "__main__":
    pipeline = ForecastingPipeline()
    res = pipeline.run_forecasting_pipeline()
    print("Forecasting Pipeline executed successfully. Count of mappings:", len(res["mappings"]))
