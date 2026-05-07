/* Agentic Intelligence Module */

const API = window.API_BASE || 'http://localhost:8000';

// Demo events (matching the old Streamlit demo events)
const DEMO_EVENTS = [
    {
        type: 'routing',
        icon: '🔀',
        title: 'Conditional Routing Decision',
        details: {
            mode: 'Rule-Based (Quick Path)',
            confidence: '72%',
            timeframe: '1-Day',
            reason: 'ADX < 25, using mean-reversion strategy. Skipping deep LLM validation.'
        },
        time: '2 min ago'
    },
    {
        type: 'tool',
        icon: '🔧',
        title: 'Tool Usage: Technical Analyzer',
        details: {
            agent: 'Planner Agent',
            tool: 'TechnicalAnalyzer.get_summary()',
            status: '✅ Success',
            result: 'RSI: 58, MACD: Bullish crossover pending, BB: Price near middle band'
        },
        time: '2 min ago'
    },
    {
        type: 'critique',
        icon: '🔍',
        title: 'Self-Critique: Confidence Adjustment',
        details: {
            agent: 'Validator Agent',
            original_confidence: '75%',
            revised_confidence: '62%',
            reason: 'Global markets diverging from domestic trend. Reduced confidence by 13%.'
        },
        time: '1 min ago'
    },
    {
        type: 'debate',
        icon: '⚔️',
        title: 'Agent Debate: Direction Conflict',
        details: {
            topic: '1-Week Direction',
            planner_says: 'Bullish (RSI oversold bounce)',
            validator_says: 'Neutral (Global headwinds)',
            consensus: 'Neutral - Validator override due to risk concerns',
            winner: 'Validator'
        },
        time: '1 min ago'
    },
    {
        type: 'routing',
        icon: '🔀',
        title: 'Final Routing: Result Aggregation',
        details: {
            mode: 'Weighted Average',
            agents_agreed: '2/4',
            confidence: '58%',
            action: 'Reduce position size to 50% due to low consensus'
        },
        time: 'Just now'
    }
];

function renderAgenticTab() {
    renderExplainer();
    renderSummaryStats();
    renderEventLog();
}

function renderExplainer() {
    const el = document.getElementById('agentic-explainer');
    if (!el) return;
    el.innerHTML = `
        <details class="agentic-info-card">
            <summary>ℹ️ What are Agentic Features?</summary>
            <div class="agentic-info-body">
                <p>This system uses <strong>multi-agent AI architecture</strong> where specialized agents collaborate to produce trading insights:</p>
                <div class="agent-roles-grid">
                    <div class="agent-role">
                        <span class="agent-icon">📋</span>
                        <h4>Planner Agent</h4>
                        <p>Analyzes technical indicators, patterns, and market context to create initial predictions.</p>
                    </div>
                    <div class="agent-role">
                        <span class="agent-icon">✅</span>
                        <h4>Validator Agent</h4>
                        <p>Cross-checks predictions against global markets, news sentiment, and risk parameters.</p>
                    </div>
                    <div class="agent-role">
                        <span class="agent-icon">📊</span>
                        <h4>Backtester Agent</h4>
                        <p>Tests prediction quality against historical data and similar market conditions.</p>
                    </div>
                    <div class="agent-role">
                        <span class="agent-icon">🔄</span>
                        <h4>Feedback Agent</h4>
                        <p>Tracks prediction accuracy and refines confidence based on past performance.</p>
                    </div>
                </div>
                <div class="agentic-features-list">
                    <h4>Key Agentic Behaviors</h4>
                    <ul>
                        <li><strong>🔀 Conditional Routing</strong> — Automatically selects analysis depth based on market conditions</li>
                        <li><strong>⚔️ Agent Debate</strong> — When agents disagree, structured debate resolves conflicts</li>
                        <li><strong>🔍 Self-Critique</strong> — Each agent can revise its own output before submission</li>
                        <li><strong>🔧 Tool Usage</strong> — Agents autonomously call analysis tools as needed</li>
                    </ul>
                </div>
            </div>
        </details>
    `;
}

function renderSummaryStats() {
    const el = document.getElementById('agentic-summary');
    if (!el) return;

    const stats = {
        routing: DEMO_EVENTS.filter(e => e.type === 'routing').length,
        debates: DEMO_EVENTS.filter(e => e.type === 'debate').length,
        tools: DEMO_EVENTS.filter(e => e.type === 'tool').length,
        critiques: DEMO_EVENTS.filter(e => e.type === 'critique').length
    };

    el.innerHTML = `
        <div class="agentic-stats-grid">
            <div class="agentic-stat"><span class="stat-num">${stats.routing}</span><span class="stat-label">Routing Decisions</span></div>
            <div class="agentic-stat"><span class="stat-num">${stats.debates}</span><span class="stat-label">Agent Debates</span></div>
            <div class="agentic-stat"><span class="stat-num">${stats.tools}</span><span class="stat-label">Tool Calls</span></div>
            <div class="agentic-stat"><span class="stat-num">${stats.critiques}</span><span class="stat-label">Self-Critiques</span></div>
        </div>
    `;
}

function renderEventLog() {
    const el = document.getElementById('agentic-events');
    if (!el) return;

    // Filter buttons
    const filterHtml = `
        <div class="event-filters">
            <button class="event-filter-btn active" onclick="filterEvents('all')">All</button>
            <button class="event-filter-btn" onclick="filterEvents('routing')">🔀 Routing</button>
            <button class="event-filter-btn" onclick="filterEvents('debate')">⚔️ Debates</button>
            <button class="event-filter-btn" onclick="filterEvents('tool')">🔧 Tools</button>
            <button class="event-filter-btn" onclick="filterEvents('critique')">🔍 Critiques</button>
        </div>
    `;

    const eventsHtml = DEMO_EVENTS.map(event => `
        <div class="event-card event-${event.type}" data-event-type="${event.type}">
            <div class="event-header">
                <span class="event-icon">${event.icon}</span>
                <span class="event-title">${event.title}</span>
                <span class="event-time">${event.time}</span>
            </div>
            <div class="event-details">
                ${Object.entries(event.details).map(([k, v]) =>
        `<div class="event-detail-row">
                        <span class="event-key">${k.replace(/_/g, ' ')}:</span>
                        <span class="event-val">${v}</span>
                    </div>`
    ).join('')}
            </div>
        </div>
    `).join('');

    el.innerHTML = filterHtml + '<div id="event-cards">' + eventsHtml + '</div>';
}

function filterEvents(type) {
    document.querySelectorAll('.event-filter-btn').forEach(b => b.classList.remove('active'));
    event.target.classList.add('active');

    document.querySelectorAll('.event-card').forEach(card => {
        if (type === 'all' || card.dataset.eventType === type) {
            card.style.display = 'block';
        } else {
            card.style.display = 'none';
        }
    });
}

// Expose
window.renderAgenticTab = renderAgenticTab;
window.filterEvents = filterEvents;
