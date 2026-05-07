// ===== NIFTY AI - Full Application Logic =====

// State
let analysisResult = null;
let chartData = null;

// ===== INITIALIZATION =====
async function initDashboard() {
    const token = localStorage.getItem('auth_token');
    if (!token) {
        showLogin();
        return;
    }

    document.getElementById('username-display').textContent =
        localStorage.getItem('username') || 'Guest';

    setupTabNavigation();
    setupModeToggle();

    // Load all data
    await Promise.all([
        loadMarketOverview(),
        loadMarketContext(),
        loadChartData()
    ]);
}

// ===== TAB NAVIGATION =====
function setupTabNavigation() {
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const tab = link.dataset.tab;

            // Update nav
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            link.classList.add('active');

            // Update content
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.getElementById(`tab-${tab}`).classList.add('active');

            // Show/hide sidebar settings
            document.getElementById('sidebar-settings').style.display =
                tab === 'analysis' ? 'block' : 'none';

            // Initialize tab data on first switch
            if (tab === 'rules' && typeof loadRules === 'function') loadRules();
            if (tab === 'agentic' && typeof renderAgenticTab === 'function') renderAgenticTab();
            if (tab === 'learning' && typeof loadTopics === 'function') { loadTopics(); loadQuickReference(); }
            if (tab === 'journal' && typeof loadPositions === 'function') loadPositions();
        });
    });
}

// ===== ANALYSIS MODE TOGGLE =====
function setupModeToggle() {
    document.querySelectorAll('input[name="mode"]').forEach(radio => {
        radio.addEventListener('change', (e) => {
            const mode = e.target.value;

            // Update active styling
            document.querySelectorAll('.radio-option').forEach(opt => opt.classList.remove('active'));
            e.target.closest('.radio-option').classList.add('active');

            // Show/hide LLM config
            const llmConfig = document.getElementById('llm-config');
            llmConfig.style.display = (mode === 'llm' || mode === 'hybrid') ? 'block' : 'none';

            // Update mode indicator
            const indicator = document.getElementById('mode-indicator');
            const labels = {
                'rule_based': '📋 Using configurable trading rules',
                'llm': '🤖 Using LLM-powered analysis',
                'hybrid': '🔀 Hybrid: LLM with rule fallback'
            };
            indicator.textContent = labels[mode];
        });
    });
}

// ===== MARKET OVERVIEW =====
async function loadMarketOverview() {
    const data = await api.get('/market/nifty');
    if (!data) return;

    const { current, summary, volume_analysis } = data;

    // Row 1: Price, Week, Month, YTD
    setText('nifty-price', formatNumber(current.current_price));
    setDelta('nifty-change', current.change,
        `${current.change >= 0 ? '+' : ''}${current.change.toFixed(2)} (${current.change_percent >= 0 ? '+' : ''}${current.change_percent.toFixed(2)}%)`);

    setChangeMetric('week-change', summary.week_change);
    setChangeMetric('month-change', summary.month_change);
    setChangeMetric('ytd-change', summary.ytd_change);

    // Row 2: 52W, Volatility, Volume
    setText('high-52w', formatNumber(summary['52_week_high']));
    setText('low-52w', formatNumber(summary['52_week_low']));
    setText('volatility', `${summary.volatility.toFixed(2)}%`);
    setText('volume-rel', `${volume_analysis.relative_volume.toFixed(2)}x avg`);
    setDelta('volume-interp',
        volume_analysis.relative_volume >= 1.0 ? 1 : -1,
        volume_analysis.interpretation);
}

function setChangeMetric(id, value) {
    const el = document.getElementById(id);
    el.textContent = `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
    el.classList.add(value >= 0 ? 'delta-up' : 'delta-down');
}

// ===== MARKET CONTEXT (Regime, Warnings, Expiry) =====
async function loadMarketContext() {
    const data = await api.get('/market/regime');
    if (!data) return;

    const { regime, calendar_warnings, expiry } = data;

    // Regime display
    const regimeEmojis = {
        'trending': '📈', 'ranging': '↔️', 'volatile': '⚡', 'transitioning': '🔄'
    };
    setText('market-regime', `${regimeEmojis[regime.regime] || '❓'} ${regime.regime.toUpperCase()}`);
    document.getElementById('market-regime').classList.add('smaller');

    setText('adx-value', regime.adx.toFixed(1));
    setDelta('adx-trend', regime.adx_trend === 'rising' ? 1 : regime.adx_trend === 'falling' ? -1 : 0, regime.adx_trend);

    const sizePct = Math.round(regime.position_size_multiplier * 100);
    setText('position-size', `${sizePct}%`);
    setDelta('position-label', sizePct >= 100 ? 1 : -1, sizePct >= 100 ? 'Full' : 'Reduced');

    setText('expiry-days', `In ${expiry.days_until} days`);
    const expiryDate = new Date(expiry.date);
    setDelta('expiry-date', 0, expiryDate.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }));

    // Strategy caption
    document.getElementById('strategy-caption').innerHTML =
        `💡 <strong>Strategy:</strong> ${regime.description}`;

    // Regime warnings
    const regimeWarnings = document.getElementById('regime-warnings');
    regimeWarnings.innerHTML = '';
    (regime.warnings || []).forEach(w => {
        const div = document.createElement('div');
        div.className = 'warning-card';
        div.innerHTML = `<strong>${w}</strong>`;
        regimeWarnings.appendChild(div);
    });

    // Calendar warnings
    renderCalendarWarnings(calendar_warnings);
}

function renderCalendarWarnings(warnings) {
    const container = document.getElementById('market-warnings');
    container.innerHTML = '';
    if (!warnings || warnings.length === 0) return;

    const header = document.createElement('h2');
    header.className = 'section-title';
    header.textContent = '⚠️ Market Alerts';
    container.appendChild(header);

    warnings.forEach(w => {
        const div = document.createElement('div');
        div.className = `warning-card ${w.severity === 'critical' ? 'critical' : ''}`;
        const emoji = { critical: '🔴', warning: '🟡', info: '🔵' }[w.severity] || '⚪';
        div.innerHTML = `
            <strong>${emoji} ${w.title}</strong><br>
            <small>${w.description}</small><br>
            <span class="action"><strong>Action:</strong> ${w.action}</span>
        `;
        container.appendChild(div);
    });
}

// ===== CHART DATA =====
async function loadChartData() {
    const data = await api.get('/market/chart');
    if (!data) return;

    chartData = data.chart_data;
    renderPriceChart(chartData);
    renderRSIChart(chartData);
}

// ===== RUN ANALYSIS =====
async function runAnalysis() {
    const btn = document.getElementById('run-analysis-btn');
    const overlay = document.getElementById('loading-overlay');

    btn.disabled = true;
    overlay.style.display = 'flex';

    // Animate loading steps
    const steps = ['step-fetch', 'step-planner', 'step-validator', 'step-backtester'];
    let stepIdx = 0;
    const stepInterval = setInterval(() => {
        if (stepIdx > 0) document.getElementById(steps[stepIdx - 1]).classList.replace('active', 'done');
        if (stepIdx < steps.length) document.getElementById(steps[stepIdx]).classList.add('active');
        stepIdx++;
        if (stepIdx > steps.length) clearInterval(stepInterval);
    }, 2000);

    try {
        const mode = document.querySelector('input[name="mode"]:checked').value;
        const provider = document.getElementById('llm-provider').value;
        const apiKey = document.getElementById('api-key').value;

        const response = await api.post('/analysis/run', {
            mode,
            provider: (mode !== 'rule_based') ? provider : null,
            api_key: (mode !== 'rule_based') ? apiKey : null
        });

        clearInterval(stepInterval);

        if (response && response.result) {
            analysisResult = response.result;
            renderAnalysisResults(analysisResult);
        } else {
            alert('Analysis failed. Check backend logs.');
        }
    } catch (e) {
        clearInterval(stepInterval);
        alert('Error: ' + e.message);
    }

    overlay.style.display = 'none';
    btn.disabled = false;
    steps.forEach(s => {
        document.getElementById(s).classList.remove('active', 'done');
    });
}

// ===== RENDER ANALYSIS RESULTS =====
function renderAnalysisResults(result) {
    document.getElementById('analysis-results').style.display = 'block';
    document.getElementById('no-analysis-prompt').style.display = 'none';

    // Confluence
    renderConfluence(result);

    // Trade Quality
    renderTradeQuality(result);

    // Pullback Entry
    renderPullbackEntry(result);

    // Multi-Timeframe Predictions
    renderPredictions(result);

    // Agent Details
    renderAgentDetails(result);
}

// --- Confluence Score ---
function renderConfluence(result) {
    const conf = result.confluence;
    if (!conf) return;

    const colorMap = { aligned: '#00C851', partial: '#ffbb33', conflicting: '#ff4444' };
    const emojiMap = { aligned: '✅', partial: '⚠️', conflicting: '❌' };

    document.getElementById('confluence-section').innerHTML = `
        <div class="confluence-banner">
            <h3>📊 Timeframe Confluence</h3>
            <div class="confluence-row">
                <div class="confluence-item">
                    <div class="confluence-label">Alignment</div>
                    <div class="confluence-value" style="color: ${colorMap[conf.alignment] || '#888'}">
                        ${emojiMap[conf.alignment] || '❓'} ${(conf.alignment || 'N/A').toUpperCase()}
                    </div>
                </div>
                <div class="confluence-item">
                    <div class="confluence-label">Score</div>
                    <div class="confluence-value">${Math.round(conf.score || 0)}/100</div>
                </div>
                <div class="confluence-item">
                    <div class="confluence-label">Recommended Size</div>
                    <div class="confluence-value">${Math.round((conf.recommended_size || 0) * 100)}%</div>
                </div>
            </div>
            <div class="confluence-reasoning">${conf.reasoning || ''}</div>
        </div>
    `;
}

// --- Trade Quality ---
function renderTradeQuality(result) {
    const tq = result.trade_quality;
    if (!tq) { document.getElementById('trade-quality-section').innerHTML = ''; return; }

    document.getElementById('trade-quality-section').innerHTML = `
        <div class="result-card">
            <h3>📊 Trade Quality & Strategy</h3>
            <div class="row">
                <div class="col">
                    <div class="result-label">Quality Score</div>
                    <div class="result-value" style="font-size: 1.5rem;">${tq.score || 'N/A'}/100</div>
                </div>
                <div class="col">
                    <div class="result-label">Strategy Mode</div>
                    <div class="result-value">${tq.strategy_mode || 'N/A'}</div>
                </div>
                <div class="col">
                    <div class="result-label">Risk Level</div>
                    <div class="result-value">${tq.risk_level || 'N/A'}</div>
                </div>
            </div>
        </div>
    `;
}

// --- Pullback Entry ---
function renderPullbackEntry(result) {
    const pb = result.pullback_entry;
    if (!pb) { document.getElementById('pullback-section').innerHTML = ''; return; }

    document.getElementById('pullback-section').innerHTML = `
        <div class="result-card">
            <h3>🎯 Pullback Entry Zone</h3>
            <div class="row">
                <div class="col">
                    <div class="result-label">Entry Zone</div>
                    <div class="result-value">${pb.entry_zone || 'N/A'}</div>
                </div>
                <div class="col">
                    <div class="result-label">Stop Loss</div>
                    <div class="result-value">${pb.stop_loss || 'N/A'}</div>
                </div>
                <div class="col">
                    <div class="result-label">Target</div>
                    <div class="result-value">${pb.target || 'N/A'}</div>
                </div>
            </div>
        </div>
    `;
}

// --- Multi-Timeframe Predictions ---
function renderPredictions(result) {
    const container = document.getElementById('predictions-container');
    container.innerHTML = '';

    const timeframes = result.timeframes || {};
    const tfLabels = { '1d': 'Intraday', '1w': 'Swing (1W)', '1m': 'Positional (1M)' };

    Object.entries(timeframes).forEach(([tf, data]) => {
        const pred = data.final_prediction || {};
        const conf = data.final_confidence || 0;
        const direction = (pred.direction || 'neutral').toLowerCase();
        const dirClass = direction.includes('bull') ? 'direction-bullish' :
            direction.includes('bear') ? 'direction-bearish' : 'direction-neutral';
        const emoji = direction.includes('bull') ? '🟢' :
            direction.includes('bear') ? '🔴' : '🟡';

        const card = document.createElement('div');
        card.className = 'prediction-card';
        card.innerHTML = `
            <h3>${tfLabels[tf] || tf}</h3>
            <div class="prediction-direction ${dirClass}">${emoji} ${(pred.direction || 'NEUTRAL').toUpperCase()}</div>
            <div class="prediction-meta">
                <div class="prediction-meta-item">
                    <div class="prediction-meta-label">Confidence</div>
                    <div class="prediction-meta-value">${(conf * 100).toFixed(0)}%</div>
                </div>
                <div class="prediction-meta-item">
                    <div class="prediction-meta-label">Entry</div>
                    <div class="prediction-meta-value">${pred.entry_price ? formatNumber(pred.entry_price) : 'N/A'}</div>
                </div>
                <div class="prediction-meta-item">
                    <div class="prediction-meta-label">Stop Loss</div>
                    <div class="prediction-meta-value">${pred.stop_loss ? formatNumber(pred.stop_loss) : 'N/A'}</div>
                </div>
                <div class="prediction-meta-item">
                    <div class="prediction-meta-label">Target</div>
                    <div class="prediction-meta-value">${pred.target_price_high ? formatNumber(pred.target_price_high) : 'N/A'}</div>
                </div>
            </div>
            ${pred.supporting_factors ? `
                <div style="margin-top: 12px; font-size: 0.8rem;">
                    <strong>Key Factors:</strong>
                    ${(pred.supporting_factors || []).slice(0, 3).map(f => `<div style="color: var(--success);">✅ ${f}</div>`).join('')}
                </div>
            ` : ''}
            ${pred.risk_factors ? `
                <div style="margin-top: 8px; font-size: 0.8rem;">
                    <strong>Risks:</strong>
                    ${(pred.risk_factors || []).slice(0, 2).map(r => `<div style="color: var(--warning);">⚠️ ${r}</div>`).join('')}
                </div>
            ` : ''}
        `;
        container.appendChild(card);
    });
}

// --- Agent Details ---
function renderAgentDetails(result) {
    const container = document.getElementById('agent-details');
    container.innerHTML = '';

    const agents = result.agent_responses || {};
    const agentMeta = {
        planner: { emoji: '📋', name: 'Planner Agent' },
        validator: { emoji: '✅', name: 'Validator Agent' },
        backtester: { emoji: '🔬', name: 'Backtester Agent' },
        feedback: { emoji: '🔄', name: 'Feedback Agent' }
    };

    Object.entries(agentMeta).forEach(([key, meta]) => {
        const agent = agents[key] || {};
        const card = document.createElement('div');
        card.className = 'agent-card';
        card.innerHTML = `
            <h4>${meta.emoji} ${meta.name}</h4>
            <div class="confidence">Confidence: ${((agent.confidence || 0) * 100).toFixed(0)}%</div>
            <div class="reasoning">${agent.reasoning || 'No reasoning provided'}</div>
        `;
        container.appendChild(card);
    });

    // Executive summary
    if (result.summary) {
        const summaryCard = document.createElement('div');
        summaryCard.className = 'agent-card';
        summaryCard.style.gridColumn = 'span 2';
        summaryCard.innerHTML = `
            <h4>📝 Executive Summary</h4>
            <div class="reasoning" style="white-space: pre-wrap;">${result.summary}</div>
        `;
        container.appendChild(summaryCard);
    }
}

// ===== DATA REFRESH =====
async function refreshData() {
    await Promise.all([
        loadMarketOverview(),
        loadMarketContext(),
        loadChartData()
    ]);
}

// ===== AUTH =====
function showLogin() {
    document.getElementById('login-modal').style.display = 'flex';
}

function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('login-username').value;
    localStorage.setItem('auth_token', 'session-' + Date.now());
    localStorage.setItem('username', username);
    document.getElementById('login-modal').style.display = 'none';
    initDashboard();
}

function guestLogin() {
    localStorage.setItem('auth_token', 'guest-' + Date.now());
    localStorage.setItem('username', 'Guest');
    document.getElementById('login-modal').style.display = 'none';
    initDashboard();
}

function logout() {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('username');
    window.location.reload();
}

// ===== HELPERS =====
function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
}

function setDelta(id, direction, text) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = text;
    el.className = 'metric-delta ' + (direction > 0 ? 'delta-up' : direction < 0 ? 'delta-down' : 'delta-neutral');
}

function formatNumber(num) {
    if (num == null) return '--';
    return Number(num).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

// ===== START =====
document.addEventListener('DOMContentLoaded', initDashboard);
