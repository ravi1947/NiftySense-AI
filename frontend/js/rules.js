/* Trading Rules Module */

const API = window.API_BASE || 'http://localhost:8000';

async function loadRules(category = 'all') {
    try {
        const url = category && category !== 'all'
            ? `${API}/api/v1/rules/?category=${category}`
            : `${API}/api/v1/rules/`;
        const res = await fetch(url);
        const data = await res.json();
        renderRules(data.rules, data.categories);
    } catch (err) {
        console.error('Failed to load rules:', err);
        document.getElementById('rules-list').innerHTML =
            '<p class="error-text">Failed to load rules. Check API connection.</p>';
    }
}

function renderRules(rules, categories) {
    // Render category filter
    const filterEl = document.getElementById('rules-category-filter');
    if (filterEl && categories) {
        filterEl.innerHTML = categories.map(c =>
            `<option value="${c}">${c.charAt(0).toUpperCase() + c.slice(1)}</option>`
        ).join('');
    }

    // Render rules list
    const listEl = document.getElementById('rules-list');
    if (!listEl) return;

    if (!rules || rules.length === 0) {
        listEl.innerHTML = '<p class="muted-text">No rules found for this category.</p>';
        return;
    }

    listEl.innerHTML = rules.map(rule => `
        <div class="rule-card ${rule.enabled ? '' : 'rule-disabled'}">
            <div class="rule-header">
                <div class="rule-title-area">
                    <label class="toggle-switch">
                        <input type="checkbox" ${rule.enabled ? 'checked' : ''} 
                               onchange="toggleRule('${rule.id}', this.checked)">
                        <span class="toggle-slider"></span>
                    </label>
                    <h4 class="rule-name">${rule.name}</h4>
                    <span class="rule-badge rule-badge-${rule.signal}">${rule.signal}</span>
                    <span class="rule-badge rule-badge-cat">${rule.category}</span>
                </div>
                <div class="rule-weight">
                    Weight: <strong>${rule.weight}</strong>
                </div>
            </div>
            <p class="rule-description">${rule.description}</p>
            <div class="rule-condition">
                <code>${rule.condition}</code>
            </div>
            ${!rule.is_builtin ? `<button class="btn-delete-rule" onclick="deleteRule('${rule.id}')">🗑️ Delete</button>` : ''}
        </div>
    `).join('');
}

async function toggleRule(ruleId, enabled) {
    try {
        await fetch(`${API}/api/v1/rules/${ruleId}/toggle`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled })
        });
    } catch (err) {
        console.error('Toggle failed:', err);
    }
}

async function deleteRule(ruleId) {
    if (!confirm('Delete this custom rule?')) return;
    try {
        await fetch(`${API}/api/v1/rules/${ruleId}`, { method: 'DELETE' });
        loadRules(document.getElementById('rules-category-filter')?.value || 'all');
    } catch (err) {
        console.error('Delete failed:', err);
    }
}

async function resetRules() {
    if (!confirm('Reset all rules to defaults? Custom rules will be removed.')) return;
    try {
        await fetch(`${API}/api/v1/rules/reset`, { method: 'POST' });
        loadRules();
    } catch (err) {
        console.error('Reset failed:', err);
    }
}

async function addCustomRule() {
    const name = document.getElementById('new-rule-name')?.value;
    const description = document.getElementById('new-rule-desc')?.value;
    const condition = document.getElementById('new-rule-condition')?.value;
    const signal = document.getElementById('new-rule-signal')?.value || 'bullish';
    const weight = parseFloat(document.getElementById('new-rule-weight')?.value || '1.0');

    if (!name || !condition) {
        alert('Name and condition are required.');
        return;
    }

    try {
        await fetch(`${API}/api/v1/rules/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, description, condition, signal, weight })
        });
        // Clear form
        document.getElementById('new-rule-name').value = '';
        document.getElementById('new-rule-desc').value = '';
        document.getElementById('new-rule-condition').value = '';
        document.getElementById('add-rule-form').style.display = 'none';
        loadRules();
    } catch (err) {
        console.error('Add rule failed:', err);
    }
}

function showAddRuleForm() {
    const form = document.getElementById('add-rule-form');
    form.style.display = form.style.display === 'none' ? 'block' : 'none';
}

// Event listeners
document.addEventListener('DOMContentLoaded', () => {
    const filter = document.getElementById('rules-category-filter');
    if (filter) filter.addEventListener('change', (e) => loadRules(e.target.value));
});

// Expose globals
window.loadRules = loadRules;
window.toggleRule = toggleRule;
window.deleteRule = deleteRule;
window.resetRules = resetRules;
window.addCustomRule = addCustomRule;
window.showAddRuleForm = showAddRuleForm;
