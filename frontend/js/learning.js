/* Learning/Education Module */

const API = window.API_BASE || 'http://localhost:8000';

async function loadTopics(category = null) {
    try {
        const url = category && category !== 'all'
            ? `${API}/api/v1/learning/topics?category=${category}`
            : `${API}/api/v1/learning/topics`;
        const res = await fetch(url);
        const data = await res.json();
        renderTopics(data.topics, data.categories);
    } catch (err) {
        console.error('Failed to load topics:', err);
    }
}

function renderTopics(topics, categories) {
    // Render category tabs
    const tabsEl = document.getElementById('learning-category-tabs');
    if (tabsEl && categories) {
        tabsEl.innerHTML = '<button class="learn-cat-btn active" onclick="filterLearningCategory(\'all\')">All</button>' +
            Object.entries(categories).map(([key, meta]) =>
                `<button class="learn-cat-btn" onclick="filterLearningCategory('${key}')">${meta.title}</button>`
            ).join('');
    }

    // Render topics
    const listEl = document.getElementById('learning-topics-list');
    if (!listEl) return;

    if (!topics || topics.length === 0) {
        listEl.innerHTML = '<p class="muted-text">No topics found.</p>';
        return;
    }

    // Group by category
    const grouped = {};
    topics.forEach(t => {
        if (!grouped[t.category]) grouped[t.category] = [];
        grouped[t.category].push(t);
    });

    let html = '';
    for (const [cat, catTopics] of Object.entries(grouped)) {
        const meta = categories?.[cat] || {};
        html += `<div class="learn-category-section">
            <h3 class="learn-cat-title">${meta.title || cat}</h3>
            <p class="learn-cat-desc">${meta.description || ''}</p>`;

        catTopics.forEach(topic => {
            html += `
            <details class="learn-topic-card">
                <summary class="learn-topic-header">
                    <span class="learn-emoji">${topic.emoji}</span>
                    <span class="learn-title">${topic.title}</span>
                </summary>
                <div class="learn-topic-body">
                    <div class="learn-section">
                        <h4>📖 What It Is</h4>
                        <p>${topic.what_it_is}</p>
                    </div>
                    <div class="learn-section">
                        <h4>🔍 How to Interpret</h4>
                        <ul>${Object.values(topic.interpretation).map(v => `<li>${v}</li>`).join('')}</ul>
                    </div>
                    <div class="learn-section learn-takeaway">
                        <h4>💡 Key Takeaway</h4>
                        <p>${topic.key_takeaway}</p>
                    </div>
                    <div class="learn-section">
                        <h4>❌ Common Mistakes</h4>
                        <ul class="learn-mistakes">${topic.common_mistakes.map(m => `<li>${m}</li>`).join('')}</ul>
                    </div>
                </div>
            </details>`;
        });
        html += '</div>';
    }
    listEl.innerHTML = html;
}

async function loadQuickReference() {
    try {
        const res = await fetch(`${API}/api/v1/learning/quick-reference`);
        const data = await res.json();
        renderQuickReference(data);
    } catch (err) {
        console.error('Failed to load quick reference:', err);
    }
}

function renderQuickReference(data) {
    const el = document.getElementById('quick-reference');
    if (!el) return;

    el.innerHTML = `
        <div class="quick-ref-grid">
            <div class="quick-ref-card quick-ref-bullish">
                <h4>🟢 Bullish Signals</h4>
                <ul>${data.bullish_signals.map(s => `<li>${s}</li>`).join('')}</ul>
            </div>
            <div class="quick-ref-card quick-ref-bearish">
                <h4>🔴 Bearish Signals</h4>
                <ul>${data.bearish_signals.map(s => `<li>${s}</li>`).join('')}</ul>
            </div>
        </div>
        <div class="quick-ref-card quick-ref-sizing">
            <h4>💰 Position Sizing</h4>
            <code>${data.position_sizing.formula}</code>
            <p class="quick-ref-example">${data.position_sizing.example}</p>
        </div>
        <div class="quick-ref-card quick-ref-stops">
            <h4>🛡️ Trailing Stop Rules</h4>
            <table class="mini-table">
                <tr><th>Level</th><th>Action</th></tr>
                ${data.trailing_stops.map(s => `<tr><td>${s.level}</td><td>${s.action}</td></tr>`).join('')}
            </table>
        </div>
    `;
}

function filterLearningCategory(cat) {
    document.querySelectorAll('.learn-cat-btn').forEach(b => b.classList.remove('active'));
    event.target.classList.add('active');
    loadTopics(cat);
}

// Expose
window.loadTopics = loadTopics;
window.loadQuickReference = loadQuickReference;
window.filterLearningCategory = filterLearningCategory;
