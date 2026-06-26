import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from backend.database import get_db_connection

class SentimentPipeline:
    def __init__(self):
        pass

    def normalize_review(self, raw_review: Dict[str, Any]) -> Dict[str, Any]:
        """
        Phase 3.1 Review Normalization.
        Standardize ratings to 1.0 - 5.0, detect language, identify type, and flag spam/incentivized.
        """
        # 1. Standardize rating to 1.0-5.0 scale
        raw_rating = float(raw_review.get("rating", 4.0))
        max_rating = float(raw_review.get("max_rating", 5.0))
        standardized_rating = round((raw_rating / max_rating) * 5.0, 1)

        # 2. Basic language detection (mocked for simplicity, assuming English mostly)
        detected_lang = "en"

        # 3. Categorize review type
        review_text = raw_review.get("review_text", "").lower()
        review_type = "GENERAL"
        if any(w in review_text for w in ["price", "cost", "expensive", "cheap", "subscription", "billing"]):
            review_type = "PRICING_FEEDBACK"
        elif any(w in review_text for w in ["feature", "tool", "button", "screen sharing", "canvas", "huddle", "search"]):
            review_type = "FEATURE_FEEDBACK"
        elif any(w in review_text for w in ["support", "help", "customer service", "agent", "ticket", "slow response"]):
            review_type = "SUPPORT_EXPERIENCE"
        elif any(w in review_text for w in ["setup", "install", "welcome", "signup", "onboard", "learning curve"]):
            review_type = "ONBOARDING"
        elif any(w in review_text for w in ["integration", "api", "webhook", "zapier", "connect"]):
            review_type = "INTEGRATION"

        # 4. Flags (Spam, Incentivized, Vendor)
        is_spam = 1 if len(review_text.strip()) < 10 else 0
        is_incentivized = 1 if "incentivized" in review_text or "gift card" in review_text else 0
        is_vendor = 0 # simple mock

        return {
            "review_id": raw_review.get("review_id"),
            "platform": raw_review.get("platform", "G2"),
            "competitor_id": raw_review.get("competitor_id"),
            "rating": standardized_rating,
            "review_text": raw_review.get("review_text"),
            "reviewer_location": raw_review.get("reviewer_location", "United States"),
            "review_date": raw_review.get("review_date", datetime.now().strftime("%Y-%m-%d")),
            "verified_purchase": 1 if raw_review.get("verified_purchase") else 0,
            "helpful_votes": int(raw_review.get("helpful_votes", 0)),
            "response_text": raw_review.get("response_text"),
            "response_date": raw_review.get("response_date"),
            "source_id": "review_normalizer",
            "data_quality_score": 1.0 if not is_spam else 0.4,
            "review_type": review_type,
            "is_incentivized": is_incentivized
        }

    def run_sentiment_analysis(self, review_text: str) -> Dict[str, Any]:
        """
        Phase 3.2 Sentiment Analysis Orchestration.
        Runs sentiment analysis on review text. In simulation mode, computes rule-based scores.
        """
        text_lower = review_text.lower()
        score = 0.0
        magnitude = 1.0

        # Simple dictionary-based sentiment scoring for simulation
        pos_words = ["love", "great", "excellent", "best", "perfect", "easy", "smooth", "helpful", "awesome", "fast", "innovative"]
        neg_words = ["hate", "bad", "worst", "difficult", "buggy", "slow", "expensive", "annoying", "fail", "broke", "confusing", "lag"]

        pos_count = sum(1 for w in pos_words if w in text_lower)
        neg_count = sum(1 for w in neg_words if w in text_lower)

        if pos_count > neg_count:
            score = 0.4 + (0.1 * min(5, pos_count - neg_count))
            label = "POSITIVE"
        elif neg_count > pos_count:
            score = -0.4 - (0.1 * min(5, neg_count - pos_count))
            label = "NEGATIVE"
        else:
            score = 0.0
            label = "NEUTRAL"

        if pos_count + neg_count > 4:
            label = "MIXED"
            magnitude = 2.0
        else:
            magnitude = round(0.5 + (0.3 * (pos_count + neg_count)), 2)

        # Entity sentiments
        entity_sentiments = []
        themes = []

        if "ai" in text_lower or "summary" in text_lower or "summarizer" in text_lower:
            entity_sentiments.append({"entity": "AI capabilities", "sentiment": score})
            themes.append("AI Features")
        if "pricing" in text_lower or "price" in text_lower or "billing" in text_lower:
            entity_sentiments.append({"entity": "Pricing plans", "sentiment": score})
            themes.append("Billing Transparency")
        if "video" in text_lower or "call" in text_lower or "huddle" in text_lower:
            entity_sentiments.append({"entity": "Video call quality", "sentiment": score})
            themes.append("Audio/Video Reliability")
        if "chat" in text_lower or "channels" in text_lower or "message" in text_lower:
            entity_sentiments.append({"entity": "Messaging interface", "sentiment": score})
            themes.append("Core Chat UX")
        if "security" in text_lower or "compliance" in text_lower:
            entity_sentiments.append({"entity": "Security", "sentiment": score})
            themes.append("Enterprise Compliance")

        if not themes:
            themes.append("General Usability")

        return {
            "overall_sentiment": round(score, 2),
            "magnitude": magnitude,
            "sentiment_label": label,
            "entity_sentiments": entity_sentiments,
            "key_themes": themes
        }

    def ingest_mock_reviews(self):
        """
        Generates and saves simulated customer reviews into `review_raw_data` and runs sentiment analysis.
        """
        review_templates = {
            "slack": [
                ("Love the new Slack Canvas, makes notes sharing simple. But standard plans are getting way too expensive.", 4.0, "G2"),
                ("The AI summary feature in Slack is decent, but it frequently hallucinates details in long channels.", 3.0, "Capterra"),
                ("Search in Slack is a nightmare. It lists irrelevant files and misses recent posts.", 2.0, "G2"),
                ("Extremely intuitive interface. It connects easily with Github and Jira. Top tier chat software.", 5.0, "G2"),
                ("Our team is facing massive notifications fatigue. Slack doesn't help us prioritize important messages.", 3.0, "Trustpilot")
            ],
            "teams": [
                ("Microsoft Teams is bundled with our Office 365, so we use it. But the UI is incredibly bloated and slow.", 2.0, "Capterra"),
                ("The new Teams update reduced memory usage, but the app still crashes occasionally during large video conferences.", 3.0, "G2"),
                ("Outstanding enterprise security compliance. Screen sharing is crisp and clear.", 5.0, "G2"),
                ("Integrating custom APIs with MS Teams is much harder than Slack. The developer portal is confusing.", 3.0, "G2"),
                ("Video latency is very high during remote meetings. Sometimes voice gets chopped.", 2.0, "Trustpilot")
            ],
            "zoom": [
                ("Zoom Workplace is great for meetings, but their team chat feature is very basic. We still use Slack for chat.", 3.0, "G2"),
                ("Zoom AI Companion is surprisingly good at summarizing meetings! Saved us hours of notes taking.", 4.5, "G2"),
                ("Privacy concerns are still lingering for me. They updated terms but I remain skeptical.", 3.0, "Trustpilot"),
                ("Pricing is fair compared to Teams/Slack when bundled with phones. The video quality is unmatched.", 5.0, "Capterra"),
                ("Customer support is very slow to respond to licensing issues. Took us 3 days to add users.", 2.0, "G2")
            ],
            "us": [
                ("MarketPulse Connect is incredibly fast. The local-first caching makes chat feel instantaneous.", 5.0, "G2"),
                ("We moved from Slack for the end-to-end encryption. Security compliance is bulletproof.", 5.0, "G2"),
                ("The built-in channel summarizer is a lifesaver. We get daily wrap-ups that are extremely accurate.", 4.5, "G2"),
                ("Fewer integrations than Slack, which is a bit of a hassle for our dev team. Hope they add Webhooks support.", 4.0, "Capterra"),
                ("The video rooms are very low latency. It runs smoothly on mobile networks.", 4.5, "G2")
            ]
        }

        conn = get_db_connection()
        cursor = conn.cursor()

        # Let's check if reviews already exist
        cursor.execute("SELECT COUNT(*) FROM review_raw_data")
        count = cursor.fetchone()[0]
        if count > 0:
            conn.close()
            return # Already has data

        # Ingest
        for comp_id, reviews in review_templates.items():
            for i, (text, rating, platform) in enumerate(reviews):
                review_id = f"rev_{comp_id}_{i}_{random.randint(1000, 9999)}"
                raw = {
                    "review_id": review_id,
                    "platform": platform,
                    "competitor_id": comp_id,
                    "rating": rating,
                    "max_rating": 5.0,
                    "review_text": text,
                    "reviewer_location": random.choice(["United States", "United Kingdom", "Germany", "Canada"]),
                    "review_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
                    "verified_purchase": 1,
                    "helpful_votes": random.randint(0, 15)
                }

                # Normalize
                normalized = self.normalize_review(raw)
                cursor.execute("""
                    INSERT INTO review_raw_data 
                    (review_id, platform, competitor_id, rating, review_text, reviewer_location, review_date, verified_purchase, helpful_votes, source_id, data_quality_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    normalized["review_id"], normalized["platform"], normalized["competitor_id"],
                    normalized["rating"], normalized["review_text"], normalized["reviewer_location"],
                    normalized["review_date"], normalized["verified_purchase"], normalized["helpful_votes"],
                    normalized["source_id"], normalized["data_quality_score"]
                ))

                # Sentiment
                analysis = self.run_sentiment_analysis(text)
                cursor.execute("""
                    INSERT INTO sentiment_scores
                    (source_review_id, overall_sentiment, magnitude, sentiment_label, entity_sentiments, key_themes, source_id, data_quality_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    review_id, analysis["overall_sentiment"], analysis["magnitude"],
                    analysis["sentiment_label"], json.dumps(analysis["entity_sentiments"]),
                    json.dumps(analysis["key_themes"]), "nlp_sentiment_engine", 1.0
                ))

        conn.commit()
        conn.close()
        print("Mock reviews and sentiment data populated.")

    def seed_competitor_reviews(self, competitor_id: str, competitor_name: str):
        """
        Generates and saves dynamic reviews for a custom competitor when registered.
        """
        reviews = [
            (f"I like the UX of {competitor_name} for daily communication, but the pricing is starting to feel slightly high.", 4.0, "G2"),
            (f"The search and file organization in {competitor_name} makes it hard to find historical documents in channels.", 3.0, "Capterra"),
            (f"Outstanding audio quality during voice calls, but notifications are extremely spammy and hard to configure.", 3.0, "G2"),
            (f"We transitioned our teams to {competitor_name} for our project communication, and it connects easily with third-party webhooks.", 5.0, "G2"),
            (f"Licensing issues with {competitor_name} customer support took 4 days to resolve. Terrible experience.", 2.0, "Trustpilot")
        ]

        conn = get_db_connection()
        cursor = conn.cursor()

        for i, (text, rating, platform) in enumerate(reviews):
            review_id = f"rev_{competitor_id}_{i}_{random.randint(1000, 9999)}"
            raw = {
                "review_id": review_id,
                "platform": platform,
                "competitor_id": competitor_id,
                "rating": rating,
                "max_rating": 5.0,
                "review_text": text,
                "reviewer_location": random.choice(["United States", "United Kingdom", "Germany", "Canada"]),
                "review_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
                "verified_purchase": 1,
                "helpful_votes": random.randint(0, 15)
            }

            # Normalize
            normalized = self.normalize_review(raw)
            cursor.execute("""
                INSERT INTO review_raw_data 
                (review_id, platform, competitor_id, rating, review_text, reviewer_location, review_date, verified_purchase, helpful_votes, source_id, data_quality_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                normalized["review_id"], normalized["platform"], normalized["competitor_id"],
                normalized["rating"], normalized["review_text"], normalized["reviewer_location"],
                normalized["review_date"], normalized["verified_purchase"], normalized["helpful_votes"],
                normalized["source_id"], normalized["data_quality_score"]
            ))

            # Sentiment
            analysis = self.run_sentiment_analysis(text)
            cursor.execute("""
                INSERT INTO sentiment_scores
                (source_review_id, overall_sentiment, magnitude, sentiment_label, entity_sentiments, key_themes, source_id, data_quality_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                review_id, analysis["overall_sentiment"], analysis["magnitude"],
                analysis["sentiment_label"], json.dumps(analysis["entity_sentiments"]),
                json.dumps(analysis["key_themes"]), "nlp_sentiment_engine", 1.0
            ))

        conn.commit()
        conn.close()
        print(f"Mock reviews seeded for custom competitor {competitor_name} ({competitor_id}).")

if __name__ == "__main__":
    pipeline = SentimentPipeline()
    pipeline.ingest_mock_reviews()
