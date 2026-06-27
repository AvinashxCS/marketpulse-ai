/* ----------------------------------------------------
   MarketPulse AI Frontend Application Logic
------------------------------------------------------- */

const API_BASE = window.location.protocol === 'file:' ? "http://127.0.0.1:8000" : "";

// Global Chart Instances
let sentimentOverviewChartObj = null;
let sentimentDetailChartObj = null;
let positioningChartObj = null;

// Global State
let currentBriefings = null;
let activeBriefSubTab = 'exec';

// Global State Data for filtering
let globalCompetitors = [];
let globalSnapshots = [];
let globalSentiment = null;
let globalInsights = null;
let globalJobs = [];

document.addEventListener("DOMContentLoaded", () => {
    // Initial fetch
    loadAllDashboardData();
    
    // Set current date
    const dateBadge = document.getElementById("current-date-badge");
    if (dateBadge) {
        const options = { month: 'long', year: 'numeric' };
        dateBadge.innerText = new Date().toLocaleDateString('en-US', options);
    }

    // Bind Search Bar Events
    const globalSearchInput = document.getElementById("global-search");
    if (globalSearchInput) {
        globalSearchInput.addEventListener("input", (e) => {
            handleGlobalSearch(e.target.value);
        });
        
        globalSearchInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter") {
                const query = e.target.value.trim();
                const matchesCompetitor = globalCompetitors.some(c => 
                    c.name.toLowerCase().includes(query.toLowerCase()) || 
                    c.id.toLowerCase().includes(query.toLowerCase())
                );
                
                if (query && !matchesCompetitor) {
                    switchTab('news-search');
                    const newsSearchInput = document.getElementById("news-search-input");
                    if (newsSearchInput) {
                        newsSearchInput.value = query;
                        searchIndustryNews();
                    }
                }
            }
        });
    }
});

// Tab Switching
function switchTab(tabId) {
    // Nav Buttons
    const navItems = document.querySelectorAll(".nav-item");
    navItems.forEach(btn => btn.classList.remove("active"));
    
    // Find button that triggered safely (supports programmatic calls)
    if (window.event && window.event.currentTarget && window.event.currentTarget.classList.contains("nav-item")) {
        window.event.currentTarget.classList.add("active");
    } else {
        const targetBtn = document.getElementById(`nav-${tabId}`) || document.querySelector(`[onclick="switchTab('${tabId}')"]`);
        if (targetBtn) targetBtn.classList.add("active");
    }

    // Panels
    const panes = document.querySelectorAll(".tab-pane");
    panes.forEach(pane => pane.classList.remove("active"));

    // Activate selected
    const activePane = document.getElementById(`tab-${tabId}`);
    if (activePane) {
        activePane.classList.add("active");
    }

    // Refresh charts if needed on tab activation
    if (tabId === 'strategic') {
        setTimeout(redrawPositioningGrid, 100);
    }
}

// Fetch all pipeline outputs and update UI
async function loadAllDashboardData() {
    appendTerminalLine("Fetching latest intelligence logs from local database...", "SYSTEM");
    try {
        const stats = await fetchJson(`${API_BASE}/api/dashboard/stats`);
        const competitors = await fetchJson(`${API_BASE}/api/competitors`);
        const snapshots = await fetchJson(`${API_BASE}/api/snapshots`);
        const sentiment = await fetchJson(`${API_BASE}/api/reviews/sentiment`);
        const trends = await fetchJson(`${API_BASE}/api/trends`);
        const insights = await fetchJson(`${API_BASE}/api/insights`);
        const briefings = await fetchJson(`${API_BASE}/api/briefings`);
        const jobs = await fetchJson(`${API_BASE}/api/jobs`);

        // Save to global variables for filtering
        globalCompetitors = competitors;
        globalSnapshots = snapshots;
        globalSentiment = sentiment;
        globalInsights = insights;
        globalJobs = jobs;

        // Render sections
        renderStats(stats);
        renderOverviewTable(competitors);
        renderThreats(insights);
        renderSnapshotTimeline(snapshots);
        renderJobListings(jobs);
        renderSentimentDashboard(sentiment);
        renderTrendForecasts(trends);
        renderStrategicSWOT(insights);
        renderBriefingsSection(briefings);

        // Render Charts
        renderSentimentCharts(competitors, sentiment);
        
        appendTerminalLine("Dashboard data successfully updated.", "SUCCESS");
    } catch (e) {
        console.error(e);
        appendTerminalLine(`Failed to update dashboard data: ${e.message}`, "ERROR");
    }
}

// Core Fetch Utility
async function fetchJson(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`HTTP Error: ${response.statusText}`);
    }
    return await response.json();
}

// Render Stats Count
function renderStats(stats) {
    document.getElementById("stat-snapshots").innerText = stats.snapshots_count || 0;
    document.getElementById("stat-reviews").innerText = stats.reviews_count || 0;
    document.getElementById("stat-trends").innerText = stats.trends_count || 0;
    document.getElementById("stat-insights").innerText = stats.insights_count || 0;
}

// Render Competitor Status Table (Overview tab)
function renderOverviewTable(competitors) {
    const tbody = document.querySelector("#table-overview-competitors tbody");
    tbody.innerHTML = "";
    
    competitors.forEach(comp => {
        const tr = document.createElement("tr");
        
        const priorityClass = comp.priority === "HIGH" ? "badge bg-coral-dim text-coral" : "badge bg-yellow-dim text-yellow";
        const statusClass = comp.crawl_status === "SUCCESS" ? "text-green" : "text-coral";
        
        tr.innerHTML = `
            <td><strong>${comp.name}</strong><br><small class="text-muted"><a href="${comp.url}" target="_blank" class="text-muted">${comp.url}</a></small></td>
            <td><span class="${priorityClass}">${comp.priority}</span></td>
            <td><i class="fa-solid fa-star text-yellow"></i> ${comp.avg_rating} <span class="text-muted">(${comp.review_count} reviews)</span></td>
            <td><span class="${statusClass}"><i class="fa-solid fa-circle-check"></i> ${comp.crawl_status}</span></td>
            <td>
                <button class="btn-delete" onclick="event.stopPropagation(); removeCompetitor('${comp.id}')" title="Remove Competitor">
                    <i class="fa-solid fa-trash-can"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function removeCompetitor(competitorId) {
    if (!confirm(`Are you sure you want to remove competitor "${competitorId}" and delete all its associated reviews, snapshots, and job logs?`)) {
        return;
    }
    
    appendTerminalLine(`Sending request to delete competitor "${competitorId}"...`, "SYSTEM");
    try {
        const response = await fetch(`${API_BASE}/api/competitors/${competitorId}`, {
            method: "DELETE"
        });
        
        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || "Server error occurred");
        }
        
        appendTerminalLine(`Competitor "${competitorId}" deleted successfully from database!`, "SUCCESS");
        await loadAllDashboardData();
    } catch(e) {
        console.error(e);
        appendTerminalLine(`Failed to delete competitor: ${e.message}`, "ERROR");
        alert(`Failed to delete competitor: ${e.message}`);
    }
}

// Render Alerts based on SWOT & Insights
function renderThreats(insights) {
    const container = document.getElementById("threat-list");
    container.innerHTML = "";
    
    const threats = insights.insights_list.filter(item => item.insight_type === "THREAT") || [];
    
    if (threats.length === 0) {
        // Fallback custom alert matching Phase 8.2 configurations
        container.innerHTML = `
            <div class="alert-item warning">
                <div class="alert-icon"><i class="fa-solid fa-circle-exclamation"></i></div>
                <div class="alert-content">
                    <h4>Slack Huddles AI Rollout Detected</h4>
                    <p>Slack launched transcription features. Recommend fast-tracking compliance logs archiving.</p>
                </div>
            </div>
            <div class="alert-item warning">
                <div class="alert-icon"><i class="fa-solid fa-circle-exclamation"></i></div>
                <div class="alert-content">
                    <h4>Microsoft Teams EU Bundle Investigation</h4>
                    <p>Unbundling enforcement opening procurement windows. BD targeting early migration.</p>
                </div>
            </div>
        `;
        return;
    }
    
    threats.forEach(th => {
        const div = document.createElement("div");
        div.className = "alert-item warning";
        div.innerHTML = `
            <div class="alert-icon"><i class="fa-solid fa-circle-exclamation"></i></div>
            <div class="alert-content">
                <h4>${th.insight_summary}</h4>
                <p>Action: ${th.recommended_action}</p>
            </div>
        `;
        container.appendChild(div);
    });
}

// Render Crawl snapshot lists
function renderSnapshotTimeline(snapshots) {
    const container = document.getElementById("snapshot-timeline-list");
    container.innerHTML = "";
    
    const displaySnaps = snapshots.slice(0, 8);
    if (displaySnaps.length === 0) {
        container.innerHTML = "<p class='text-muted'>No snapshots captured yet.</p>";
        return;
    }
    
    displaySnaps.forEach(s => {
        const item = document.createElement("div");
        item.className = "timeline-item";
        
        let changesStr = "";
        try {
            const list = JSON.parse(s.detected_changes);
            changesStr = list.join(" | ");
        } catch(e) {
            changesStr = s.detected_changes;
        }

        item.innerHTML = `
            <div class="timeline-time">${s.ingestion_timestamp} | Status: <strong class="${s.crawl_status === 'SUCCESS' ? 'text-green' : 'text-coral'}">${s.crawl_status}</strong></div>
            <div class="timeline-title">${s.competitor_id.toUpperCase()} website snapshot update</div>
            <div class="timeline-desc">
                <p><strong>Diff Summary</strong>: ${s.content_diff_summary}</p>
                <span class="badge bg-purple-dim text-purple mt-10">${changesStr}</span>
            </div>
        `;
        container.appendChild(item);
    });
}

// Render Job listings
function renderJobListings(jobs, filterQuery = "") {
    const container = document.getElementById("job-listings-list");
    if (!container) return;
    container.innerHTML = "";
    
    let displayJobs = jobs || [];
    
    if (filterQuery) {
        const q = filterQuery.toLowerCase();
        displayJobs = displayJobs.filter(j => 
            (j.competitor_id && j.competitor_id.toLowerCase().includes(q)) || 
            (j.title && j.title.toLowerCase().includes(q)) || 
            (j.department && j.department.toLowerCase().includes(q)) || 
            (j.description && j.description.toLowerCase().includes(q))
        );
    }
    
    if (displayJobs.length === 0) {
        container.innerHTML = "<p class='text-muted pad-10'>No job postings found.</p>";
        return;
    }
    
    displayJobs.forEach(j => {
        const div = document.createElement("div");
        div.className = "job-item";
        const compDisplay = j.competitor_id ? j.competitor_id.toUpperCase().replace("_", " ") : "Unknown";
        div.innerHTML = `
            <div class="job-header">
                <span class="job-title">${j.title}</span>
                <span class="badge bg-cyan-dim text-cyan">${compDisplay}</span>
            </div>
            <div class="job-dept">${j.department || ""} ${j.location ? "— " + j.location : ""}</div>
            <p class="job-desc text-secondary mt-10">${j.description}</p>
        `;
        container.appendChild(div);
    });
}

// Render Sentiment dashboard sections
function renderSentimentDashboard(sentiment, filterQuery = "") {
    // Atomic Review feed list
    const feed = document.getElementById("reviews-feed-container");
    if (!feed) return;
    feed.innerHTML = "";
    
    let reviews = sentiment.recent_reviews;
    if (filterQuery) {
        const q = filterQuery.toLowerCase();
        reviews = reviews.filter(rev => 
            rev.competitor_id.toLowerCase().includes(q) || 
            rev.review_text.toLowerCase().includes(q) || 
            rev.sentiment_label.toLowerCase().includes(q)
        );
    }
    
    reviews.forEach(rev => {
        const item = document.createElement("div");
        item.className = "review-item-card";
        
        let stars = "";
        for (let i = 1; i <= 5; i++) {
            if (i <= Math.floor(rev.rating)) {
                stars += "<i class='fa-solid fa-star'></i>";
            } else {
                stars += "<i class='fa-regular fa-star'></i>";
            }
        }
        
        const labelClass = rev.sentiment_label === "POSITIVE" ? "text-green" : (rev.sentiment_label === "NEGATIVE" ? "text-coral" : "text-secondary");

        item.innerHTML = `
            <div class="review-item-header">
                <span class="badge">${rev.competitor_id.toUpperCase()} | ${rev.platform}</span>
                <span class="review-rating-stars">${stars}</span>
            </div>
            <p class="review-text-content">"${rev.review_text}"</p>
            <div class="review-item-footer">
                <span class="badge ${rev.sentiment_label === 'POSITIVE' ? 'bg-green-dim' : 'bg-coral-dim'} ${labelClass}">${rev.sentiment_label}</span>
                <span style="font-size:11px; margin-left: 10px;" class="text-muted">Themes: ${rev.key_themes.join(', ')}</span>
            </div>
        `;
        feed.appendChild(item);
    });

    // Populate Top Themes Grid
    const themesContainer = document.getElementById("sentiment-themes-container");
    if (!themesContainer) return;
    themesContainer.innerHTML = "";
    
    const themesList = [
        { label: "AI Capabilities", score: 85, color: "var(--cyan)" },
        { label: "Core Chat UX", score: 75, color: "var(--purple)" },
        { label: "Audio/Video Reliability", score: 62, color: "var(--yellow)" },
        { label: "Enterprise Security", score: 92, color: "var(--green)" }
    ];
    
    themesList.forEach(t => {
        const card = document.createElement("div");
        card.className = "theme-card";
        card.innerHTML = `
            <div class="theme-title">${t.label}</div>
            <div class="theme-progress">
                <div class="theme-bar" style="width: ${t.score}%; background-color: ${t.color}"></div>
            </div>
            <div style="font-size: 11px; display:flex; justify-content:space-between;" class="text-muted">
                <span>Net Sentiment Index</span>
                <span>${t.score}/100</span>
            </div>
        `;
        themesContainer.appendChild(card);
    });
}

// Render Sentiment charts using Chart.js
function renderSentimentCharts(competitors, sentiment) {
    // 1. Sentiment overview on first page
    const ctxOverview = document.getElementById("chart-sentiment-overview").getContext("2d");
    
    const labels = competitors.map(c => c.name);
    const scores = competitors.map(c => {
        const key = c.id;
        return sentiment.metrics[key] ? sentiment.metrics[key].net_sentiment * 100 : 50;
    });

    if (sentimentOverviewChartObj) {
        sentimentOverviewChartObj.destroy();
    }

    sentimentOverviewChartObj = new Chart(ctxOverview, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Net Sentiment Index (-100 to +100)',
                data: scores,
                backgroundColor: [
                    'rgba(224, 30, 90, 0.65)',   // Slack Red/Pink
                    'rgba(98, 100, 167, 0.65)',  // Teams Blue/Purple
                    'rgba(45, 140, 255, 0.65)',  // Zoom Blue
                    'rgba(0, 242, 254, 0.8)'      // MarketPulse Cyan
                ],
                borderColor: [
                    '#e01e5a',
                    '#6264a7',
                    '#2d8cff',
                    '#00f2fe'
                ],
                borderWidth: 1.5,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9aa2ce' },
                    min: -100,
                    max: 100
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#9aa2ce' }
                }
            }
        }
    });

    // 2. Sentiment detailed comparison chart (Sentiment Tab)
    const ctxDetail = document.getElementById("chart-sentiment-detail").getContext("2d");
    if (sentimentDetailChartObj) {
        sentimentDetailChartObj.destroy();
    }
    
    sentimentDetailChartObj = new Chart(ctxDetail, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Positive Rating %',
                data: [72, 54, 80, 88],
                backgroundColor: 'rgba(5, 213, 118, 0.65)',
                borderColor: '#05d576',
                borderWidth: 1,
                borderRadius: 4
            }, {
                label: 'Negative Rating %',
                data: [28, 46, 20, 12],
                backgroundColor: 'rgba(255, 83, 118, 0.65)',
                borderColor: '#ff5376',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#9aa2ce' } }
            },
            scales: {
                y: {
                    stacked: true,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9aa2ce', callback: value => value + "%" }
                },
                x: {
                    stacked: true,
                    grid: { display: false },
                    ticks: { color: '#9aa2ce' }
                }
            }
        }
    });
}

// Render Trend Forecast cards (Trends tab)
function renderTrendForecasts(trendData) {
    const container = document.getElementById("trend-forecasts-cards");
    container.innerHTML = "";
    
    trendData.forecasts.forEach(fc => {
        const div = document.createElement("div");
        div.className = "forecast-card";
        
        div.innerHTML = `
            <div class="forecast-header">
                <span class="forecast-name">${fc.trend_name}</span>
                <span class="badge bg-purple-dim text-purple">${fc.confidence_level} CONFIDENCE</span>
            </div>
            
            <div class="forecast-row">
                <div class="forecast-lbl">30-Day Forecast</div>
                <div class="forecast-val">Probability: <strong>${fc.forecasts["30_day"].probability}%</strong></div>
                <div style="font-size:11px;" class="text-muted">${fc.forecasts["30_day"].leading_indicator}</div>
            </div>
            
            <div class="forecast-row">
                <div class="forecast-lbl">60-Day Adoption Stage</div>
                <div class="forecast-val">Adoption: <strong>${fc.forecasts["60_day"].adoption_stage}</strong></div>
                <div style="font-size:11px;" class="text-muted">${fc.forecasts["60_day"].trigger_events}</div>
            </div>
            
            <div class="forecast-row">
                <div class="forecast-lbl">90-Day Window</div>
                <div class="forecast-val">Strategic Window: <strong class="text-cyan">${fc.forecasts["90_day"].strategic_window}</strong></div>
                <div style="font-size:11px;" class="text-muted">Action: ${fc.forecasts["90_day"].recommended_action}</div>
            </div>
        `;
        container.appendChild(div);
    });

    // Populate Opportunity Mapping tables
    const tableBody = document.getElementById("table-opportunity-mappings");
    tableBody.innerHTML = "";
    
    trendData.mappings.forEach(m => {
        const tr = document.createElement("tr");
        const urgencyClass = m.urgency === "CRITICAL" ? "text-coral font-weight-bold" : "text-yellow";
        
        tr.innerHTML = `
            <td><strong>${m.trend_name}</strong></td>
            <td><span class="badge ${m.impact_type === 'DIRECT_OPPORTUNITY' ? 'bg-cyan-dim text-cyan' : 'bg-yellow-dim text-yellow'}">${m.impact_type}</span></td>
            <td>${m.opportunity_title}</td>
            <td><strong class="text-green">${m.estimated_tam_impact}</strong></td>
            <td><small>${m.required_capabilities.join(', ')}</small></td>
            <td><span class="${urgencyClass}">${m.owner}</span></td>
        `;
        tableBody.appendChild(tr);
    });
}

// Render Strategic insights & SWOT lists
function renderStrategicSWOT(insights) {
    // SWOT Quadrants
    const categories = ["strengths", "weaknesses", "opportunities", "threats"];
    categories.forEach(cat => {
        const ul = document.getElementById(`swot-${cat}`);
        ul.innerHTML = "";
        
        const list = insights.swot[cat] || [];
        list.forEach(item => {
            const li = document.createElement("li");
            li.innerText = item;
            ul.appendChild(li);
        });
    });

    // Overview Executive commentary text box
    document.getElementById("overview-synthesis-summary").innerText = insights.summary;

    // Whitespace explanation paragraph
    document.getElementById("strategic-whitespace-text").innerText = insights.positioning.whitespace_analysis;

    // Competitor Sales Battlecards
    const container = document.getElementById("battlecards-list");
    container.innerHTML = "";
    
    const battlecards = insights.positioning.battle_cards;
    Object.keys(battlecards).forEach(key => {
        const card = battlecards[key];
        const div = document.createElement("div");
        div.className = "battlecard";
        
        div.innerHTML = `
            <div class="battlecard-title">${key.toUpperCase()} BATTLE CARD</div>
            <div class="battlecard-section">
                <h4>Their Primary Hook</h4>
                <p>${card.talking_point}</p>
            </div>
            <div class="battlecard-section">
                <h4>Exploitable Weakness</h4>
                <p class="text-coral">${card.weakness}</p>
            </div>
            <div class="battlecard-section">
                <h4> deal win scenario</h4>
                <p>${card.win_scenario}</p>
            </div>
        `;
        container.appendChild(div);
    });

    // Save positioning parameters globally for canvas drawing
    window.positioningPoints = insights.positioning.positioning_map;
    redrawPositioningGrid();
}

// Redraw Positioning Scatter Grid
function redrawPositioningGrid() {
    const ctx = document.getElementById("chart-positioning-grid");
    if (!ctx || !window.positioningPoints) return;
    
    if (positioningChartObj) {
        positioningChartObj.destroy();
    }

    const datasets = window.positioningPoints.map(pt => ({
        label: pt.name,
        data: [{x: pt.x, y: pt.y}],
        backgroundColor: pt.color,
        borderColor: '#fff',
        borderWidth: 1.5,
        pointRadius: 10,
        pointHoverRadius: 12
    }));

    positioningChartObj = new Chart(ctx.getContext("2d"), {
        type: 'scatter',
        data: { datasets: datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#9aa2ce' } },
                tooltip: {
                    callbacks: {
                        label: context => `${context.dataset.label} (Focus: ${context.raw.x}, Depth: ${context.raw.y})`
                    }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Market Focus (Niche ← → Broad)', color: '#9aa2ce' },
                    min: -5,
                    max: 5,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9aa2ce' }
                },
                y: {
                    title: { display: true, text: 'Product Depth (Simple ← → Complex)', color: '#9aa2ce' },
                    min: -5,
                    max: 5,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9aa2ce' }
                }
            }
        }
    });
}

// Render briefings section
function renderBriefingsSection(briefings) {
    if (!briefings || briefings.length === 0) return;
    
    currentBriefings = briefings[0];
    switchBriefingSubTab(activeBriefSubTab);
}

// Switch briefing types
function switchBriefingSubTab(type) {
    activeBriefSubTab = type;
    const buttons = document.querySelectorAll(".brief-sub-tab");
    buttons.forEach(btn => btn.classList.remove("active"));
    
    document.getElementById(`btn-brief-${type}`).classList.add("active");

    const container = document.getElementById("briefing-rendered-area");
    if (!currentBriefings) {
        container.innerHTML = "<p>No briefings available. Please run pipeline manually in the Control Center.</p>";
        return;
    }

    let rawMarkdown = "";
    if (type === 'exec') {
        rawMarkdown = currentBriefings.briefing_content;
    } else {
        rawMarkdown = currentBriefings.variants_content[type] || "No variant content compiled.";
    }

    // Basic markdown-to-html conversion for display
    container.innerHTML = convertMarkdownToHtml(rawMarkdown);
}

function ensureAbsoluteUrl(url) {
    if (!url) return "#";
    const trimmed = url.trim();
    if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
        return trimmed;
    }
    return "https://" + trimmed;
}

// Simple parser converting md markers to HTML structure tags
function convertMarkdownToHtml(md) {
    if (!md) return "";
    let html = md;
    
    // Convert markdown links: [Text](URL)
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (match, text, url) => {
        return `<a href="${ensureAbsoluteUrl(url)}" target="_blank" class="briefing-link">${text}</a>`;
    });
    
    // Headers
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    
    // Bold
    html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');
    
    // Bullet lists
    html = html.replace(/^\- (.*$)/gim, '<li>$1</li>');
    // Wrap lists (very primitive replacement)
    html = html.replace(/(<li>.*<\/li>)/sim, '<ul>$1</ul>');
    
    // Tables (rough convert)
    html = html.replace(/\|(.*?)\|/gim, (match, p1) => {
        const cols = p1.split('|').map(c => `<td>${c.trim()}</td>`).join('');
        return `<tr>${cols}</tr>`;
    });
    
    return html;
}

// Manual pipeline executions (Controls tab)
async function triggerPipelineRun() {
    appendTerminalLine("Triggering full scheduled pipeline job manually...", "SYSTEM");
    const runBtn = document.querySelector(".btn-primary");
    if (runBtn) runBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_BASE}/api/pipelines/trigger`, { method: "POST" });
        const res = await response.json();
        
        if (res.success) {
            res.logs.forEach(line => appendTerminalLine(line, "PIPELINE"));
            await loadAllDashboardData();
        } else {
            appendTerminalLine(`Pipeline run aborted with errors: ${res.error}`, "ERROR");
        }
    } catch(e) {
        appendTerminalLine(`Request error occurred: ${e.message}`, "ERROR");
    } finally {
        if (runBtn) runBtn.disabled = false;
    }
}

// Individual Stage manual triggers
async function runIngestionPipelineManual() {
    appendTerminalLine("Executing data crawlers manually...", "SYSTEM");
    // In a real environment, we'd trigger a specific backend endpoint.
    // For local simulation, we hit the central trigger which handles all.
    await triggerPipelineRun();
}

async function runSentimentPipelineManual() {
    appendTerminalLine("Executing customer review sentiment normalizers manually...", "SYSTEM");
    await triggerPipelineRun();
}

async function runSynthesisPipelineManual() {
    appendTerminalLine("Executing Gemini synthesis manually...", "SYSTEM");
    await triggerPipelineRun();
}

// Log line helper
function appendTerminalLine(text, tag) {
    const box = document.getElementById("terminal-console-log");
    if (!box) return;
    
    const div = document.createElement("div");
    div.className = "terminal-line";
    
    let colorClass = "text-muted";
    if (tag === "SUCCESS") colorClass = "text-green";
    if (tag === "ERROR") colorClass = "text-coral";
    if (tag === "SYSTEM") colorClass = "text-cyan";
    if (tag === "PIPELINE") colorClass = "text-purple";
    
    div.innerHTML = `<span class="${colorClass}">[${tag}]</span> ${text}`;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}

// Global search handling & tech news search functionality
function handleGlobalSearch(query) {
    const q = query.trim().toLowerCase();
    
    const filteredCompetitors = globalCompetitors.filter(c => 
        c.name.toLowerCase().includes(q) || c.id.toLowerCase().includes(q)
    );
    renderOverviewTable(filteredCompetitors);
    
    const filteredSnapshots = globalSnapshots.filter(s => 
        s.competitor_id.toLowerCase().includes(q) || s.content_diff_summary.toLowerCase().includes(q)
    );
    renderSnapshotTimeline(filteredSnapshots);
    
    renderJobListings(globalJobs, q);
    renderSentimentDashboard(globalSentiment, q);
    renderSentimentCharts(filteredCompetitors, globalSentiment);
    
    const filteredInsights = {
        insights_list: globalInsights.insights_list.filter(ins => 
            ins.insight_summary.toLowerCase().includes(q) || ins.recommended_action.toLowerCase().includes(q)
        ),
        swot: {
            strengths: globalInsights.swot.strengths.filter(item => item.toLowerCase().includes(q)),
            weaknesses: globalInsights.swot.weaknesses.filter(item => item.toLowerCase().includes(q)),
            opportunities: globalInsights.swot.opportunities.filter(item => item.toLowerCase().includes(q)),
            threats: globalInsights.swot.threats.filter(item => item.toLowerCase().includes(q))
        },
        summary: globalInsights.summary,
        positioning: globalInsights.positioning
    };
    renderThreats(filteredInsights);
    
    const battlecardsList = document.getElementById("battlecards-list");
    if (battlecardsList) {
        battlecardsList.innerHTML = "";
        const battlecards = globalInsights.positioning.battle_cards;
        Object.keys(battlecards).forEach(key => {
            if (!q || key.toLowerCase().includes(q)) {
                const card = battlecards[key];
                const div = document.createElement("div");
                div.className = "battlecard";
                div.innerHTML = `
                    <div class="battlecard-title">${key.toUpperCase()} BATTLE CARD</div>
                    <div class="battlecard-section">
                        <h4>Their Primary Hook</h4>
                        <p>${card.talking_point}</p>
                    </div>
                    <div class="battlecard-section">
                        <h4>Exploitable Weakness</h4>
                        <p class="text-coral">${card.weakness}</p>
                    </div>
                    <div class="battlecard-section">
                        <h4>Deal Win Scenario</h4>
                        <p>${card.win_scenario}</p>
                    </div>
                `;
                battlecardsList.appendChild(div);
            }
        });
    }
}

async function searchIndustryNews() {
    const input = document.getElementById("news-search-input");
    const container = document.getElementById("news-results-container");
    if (!input || !container) return;

    const query = input.value.trim();
    if (!query) {
        container.innerHTML = `
            <div class="text-center text-muted pad-40">
                <i class="fa-solid fa-newspaper text-dim icon-huge"></i>
                <p class="mt-10">Enter a query above to search recent tech industry news and articles.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="text-center pad-40">
            <i class="fa-solid fa-circle-notch fa-spin text-cyan icon-huge"></i>
            <p class="mt-10">Consulting Gemini engine & scanning sources for "${query}"...</p>
        </div>
    `;

    appendTerminalLine(`Searching tech news database for "${query}"...`, "SYSTEM");

    try {
        const results = await fetchJson(`${API_BASE}/api/news/search?q=${encodeURIComponent(query)}`);
        
        if (!results || results.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted pad-40">
                    <i class="fa-solid fa-folder-open text-dim icon-huge"></i>
                    <p class="mt-10">No recent articles found for "${query}". Try another search term.</p>
                </div>
            `;
            appendTerminalLine(`No news matches for "${query}".`, "SYSTEM");
            return;
        }

        container.innerHTML = "";
        results.forEach(art => {
            const card = document.createElement("div");
            card.className = "news-card";
            
            const relevanceClass = art.relevance_score >= 8.5 ? "badge bg-coral-dim text-coral" : "badge bg-cyan-dim text-cyan";
            
            card.innerHTML = `
                <div class="news-card-header">
                    <a href="${ensureAbsoluteUrl(art.url)}" target="_blank" class="news-title-link">${art.headline}</a>
                    <span class="${relevanceClass}">Relevance: ${art.relevance_score}/10</span>
                </div>
                <div class="news-meta">
                    <span><i class="fa-solid fa-newspaper"></i> ${art.source}</span>
                    <span><i class="fa-solid fa-calendar"></i> ${art.publication_date}</span>
                </div>
                <p class="news-summary">${art.summary}</p>
                <div class="news-implication">
                    <span class="news-implication-label"><i class="fa-solid fa-brain"></i> Strategic Implication</span>
                    ${art.strategic_implication}
                </div>
            `;
            container.appendChild(card);
        });

        appendTerminalLine(`Retrieved ${results.length} intelligence signals for "${query}".`, "SUCCESS");
    } catch (e) {
        console.error(e);
        container.innerHTML = `
            <div class="text-center text-coral pad-40">
                <i class="fa-solid fa-triangle-exclamation icon-huge"></i>
                <p class="mt-10">Error fetching news: ${e.message}</p>
            </div>
        `;
        appendTerminalLine(`News search failed: ${e.message}`, "ERROR");
    }
}

// Add competitor modal functionality
function showAddCompetitorModal() {
    const modal = document.getElementById("add-competitor-modal");
    if (modal) modal.style.display = "flex";
}

function closeAddCompetitorModal() {
    const modal = document.getElementById("add-competitor-modal");
    if (modal) modal.style.display = "none";
    
    // Clear inputs
    const name = document.getElementById("new-comp-name");
    const url = document.getElementById("new-comp-url");
    const query = document.getElementById("new-comp-query");
    if (name) name.value = "";
    if (url) url.value = "";
    if (query) query.value = "";
}

async function submitAddCompetitor() {
    const nameInput = document.getElementById("new-comp-name");
    const urlInput = document.getElementById("new-comp-url");
    const queryInput = document.getElementById("new-comp-query");
    const prioritySelect = document.getElementById("new-comp-priority");

    if (!nameInput || !urlInput) return;

    const name = nameInput.value.trim();
    const url = urlInput.value.trim();
    const query = queryInput ? queryInput.value.trim() : "";
    const priority = prioritySelect ? prioritySelect.value : "MEDIUM";

    if (!name || !url) {
        alert("Please fill in both the competitor company name and website URL.");
        return;
    }

    appendTerminalLine(`Registering new competitor "${name}"...`, "SYSTEM");
    closeAddCompetitorModal();

    try {
        const body = {
            name: name,
            official_website_url: url,
            monitoring_priority: priority
        };
        if (query) {
            body.news_search_query = query;
        }

        const response = await fetch(`${API_BASE}/api/competitors`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
        });

        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || "Server error occurred");
        }

        appendTerminalLine(`Competitor "${name}" successfully registered and crawler launched!`, "SUCCESS");
        
        // Refresh dashboard data so the new competitor is fetched and displayed
        await loadAllDashboardData();
    } catch (e) {
        console.error(e);
        appendTerminalLine(`Failed to add competitor: ${e.message}`, "ERROR");
        alert(`Failed to add competitor: ${e.message}`);
    }
}
