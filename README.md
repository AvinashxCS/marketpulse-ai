# ⚡ MarketPulse AI — Competitive & Strategic Intelligence Platform

MarketPulse AI is an autonomous, AI-powered competitive intelligence engine designed to monitor competitor actions, analyze customer sentiment, track industry trends, and synthesize strategic insights. It automates market monitoring by transforming disparate signals—such as competitor website changes, news clusters, job postings, and customer reviews—into prioritized SWOT analysis and tailored briefings for key corporate roles.

---

## 📸 Platform Overview & Dashboard

The platform features a premium, responsive real-time executive dashboard that displays current key performance indicators, competitor health metrics, sentiment trends, and strategic foresight reports.

![MarketPulse AI Dashboard](assets/dashboard.png)

---

## 🏗️ System Architecture & Workflow

MarketPulse AI operates on a multi-stage data processing pipeline. The architecture is designed to go from raw, unstructured data signals to highly structured strategic summaries.

### 1. High-Level Data Flow

```mermaid
flowchart TD
    %% Define Data Sources
    subgraph Data_Sources [External Signals]
        A[Competitor Websites]
        B[G2 / Trustpilot Reviews]
        C[Industry News & RSS]
        D[Competitor Job Boards]
    end

    %% Ingestion Layer
    subgraph Ingestion_Pipeline [Ingestion & Storage]
        E[(SQLite DB)]
        F[Ingestion Pipeline]
        G[Crawl Hash Checker]
    end

    %% Processing & Analysis Layer
    subgraph Analytics_Engine [AI Core & Analytics]
        H[Sentiment Analyzer]
        I[Trend Forecaster]
        J[Gemini Multi-Signal Synthesis]
    end

    %% Delivery Layer
    subgraph Actionable_Output [Intelligence Delivery]
        K[Executive Dashboard]
        L[Stakeholder Briefings]
    end

    %% Connections
    A & B & C & D --> F
    F --> G
    G --> E
    E --> H & I
    H & I --> J
    J --> E
    E --> K
    J --> L
```

### 2. Execution Pipeline Sequence

When the intelligence pipeline runs, it completes the following sequence of operations:

```mermaid
sequenceDiagram
    autonumber
    participant UI as Executive Dashboard
    participant API as FastAPI Backend
    participant Ingest as Ingestion Pipeline
    participant DB as SQLite Database
    participant Gemini as Gemini AI Service

    UI->>API: Trigger Pipeline Run / Fetch Stats
    API->>Ingest: Initiate Website, News, Job Scrapes & Review Crawls
    Ingest->>DB: Save raw html hashes, job descriptions, news articles, & G2 reviews
    API->>API: Run Sentiment & Trend Forecast Pipelines
    API->>Gemini: Send Raw Signals (website changes, reviews, trends)
    Note over Gemini: Synthesizes SWOT & SWOT Action Items
    Gemini-->>API: Return SWOT, Strategic Recs, & Watch List (JSON)
    API->>DB: Store Strategic Insights & Recommendations
    API->>Gemini: Assemble weekly briefing & generate role-based variants
    Note over Gemini: Creates custom copies for CEO, Product, Sales, Eng
    Gemini-->>API: Return Stakeholder Briefings
    API->>DB: Save Tailored Briefings
    API-->>UI: Return updated dashboard statistics & insights
    UI->>UI: Refresh charts, competitor statuses, and briefing view
```

---

## 🌟 Key Features

1. **Autonomous Web Ingestion**: Periodically crawls competitor homepages, detects modifications, hashes raw content, and details diffs.
2. **Aspect-Based Sentiment Analysis**: Ingests reviews, scores general sentiment, parses specific feature entities, and summarizes core complaints/praises.
3. **Trend Intelligence & Velocity Forecasting**: Categorizes industry shifts, assigns relevance ratings, and maps target execution windows (Immediate, 30 Days, 60 Days).
4. **Gemini Multi-Signal Synthesis**: Collates diverse pipelines into a clean SWOT assessment (Strengths, Weaknesses, Opportunities, Threats) and lists actionable recommendations.
5. **Tailored Stakeholder Briefings**: Drafts personalized executive reports tailored for specific business personas:
   - **Executive**: Macro-market trends, revenue risks, and general business impacts.
   - **Product**: Competitor feature rollouts, gaps, and customer feature requests.
   - **Sales**: Battle cards, negotiation leverage, and competitive counter-positioning.
   - **Engineering**: Code quality indicators, platform stability concerns, and security vulnerability opportunities.

---

## 🛠️ Technology Stack

- **Backend Framework**: Python, FastAPI
- **Database**: SQLite3
- **AI Synthesis**: Google Gemini 1.5 Flash (via direct Google Developer API)
- **Frontend Dashboard**: Vanilla HTML5, CSS3 (Glassmorphic Design System), and JavaScript (ES6)
- **Charts & Visualization**: Chart.js, FontAwesome

---

## 🚀 Getting Started

### 📋 Prerequisites

- Python 3.10 or higher
- SQLite3 installed on the host machine

### 🔧 Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/AvinashxCS/marketpulse-ai.git
   cd marketpulse-ai
   ```

2. **Configure Environment Variables**:
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   DATABASE_PATH=marketpulse.db
   PORT=8000
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Database**:
   ```bash
   python -m backend.database
   ```

5. **Start the FastAPI Backend Server**:
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   ```

6. **Access the Frontend**:
   Simply open `frontend/index.html` in your favorite web browser, or serve it using any HTTP utility:
   ```bash
   # Example using Python to serve
   python -m http.server 8080 --directory frontend
   ```
   Now navigate to `http://localhost:8080` to interact with the dashboard.
