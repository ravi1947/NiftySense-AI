/* Trade Journal Module */

const API = window.API_BASE || 'http://localhost:8000';

// ========= Log Trade Tab =========

async function submitTrade() {
    const trade = {
        segment: document.getElementById('trade-segment')?.value || 'STOCK',
        entity: document.getElementById('trade-symbol')?.value || '',
        direction: document.getElementById('trade-direction')?.value || 'LONG',
        entry_price: parseFloat(document.getElementById('trade-price')?.value || 0),
        quantity: parseInt(document.getElementById('trade-qty')?.value || 1),
        lot_size: parseInt(document.getElementById('trade-lots')?.value || 1),
        stop_loss: parseFloat(document.getElementById('trade-sl')?.value) || null,
        target: parseFloat(document.getElementById('trade-target')?.value) || null,
        notes: document.getElementById('trade-notes')?.value || ''
    };

    if (!trade.entity || !trade.entry_price) {
        alert('Symbol and entry price are required.');
        return;
    }

    try {
        const res = await fetch(`${API}/api/v1/journal/trade`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(trade)
        });
        const data = await res.json();
        if (data.status === 'success') {
            showToast('Trade logged successfully!', 'success');
            // Clear form
            document.querySelectorAll('#log-trade-form input, #log-trade-form textarea').forEach(el => el.value = '');
            loadPositions(); // Refresh
        }
    } catch (err) {
        console.error('Submit trade failed:', err);
        showToast('Failed to log trade', 'error');
    }
}

// ========= Open Positions Tab =========

async function loadPositions() {
    try {
        const res = await fetch(`${API}/api/v1/journal/positions`);
        const data = await res.json();
        renderPositions(data.positions);
    } catch (err) {
        console.error('Failed to load positions:', err);
    }
}

function renderPositions(positions) {
    const el = document.getElementById('positions-table-body');
    if (!el) return;

    if (!positions || positions.length === 0) {
        el.innerHTML = '<tr><td colspan="8" class="muted-text" style="text-align:center;padding:20px;">No open positions</td></tr>';
        return;
    }

    el.innerHTML = positions.map(p => {
        const pnlClass = (p.unrealized_pnl || 0) >= 0 ? 'positive' : 'negative';
        const dir = p.direction === 'LONG' ? '🟢' : '🔴';
        return `
            <tr>
                <td>${dir} ${p.entity}</td>
                <td>${p.segment}</td>
                <td>${p.direction}</td>
                <td>₹${formatNum(p.entry_price)}</td>
                <td>${p.quantity}</td>
                <td>${p.stop_loss ? '₹' + formatNum(p.stop_loss) : '—'}</td>
                <td class="${pnlClass}">₹${formatNum(p.unrealized_pnl || 0)}</td>
                <td>
                    <button class="btn-sm btn-close-trade" onclick="promptCloseTrade(${p.id})">Close</button>
                </td>
            </tr>
        `;
    }).join('');
}

function promptCloseTrade(tradeId) {
    const exitPrice = prompt('Enter exit price:');
    if (!exitPrice) return;
    closeTrade(tradeId, parseFloat(exitPrice));
}

async function closeTrade(tradeId, exitPrice) {
    try {
        const res = await fetch(`${API}/api/v1/journal/trade/${tradeId}/close`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ exit_price: exitPrice })
        });
        const data = await res.json();
        if (data.status === 'success') {
            showToast('Trade closed!', 'success');
            loadPositions();
            loadHistory();
            loadPerformance();
        }
    } catch (err) {
        console.error('Close trade failed:', err);
    }
}

// ========= Trade History Tab =========

async function loadHistory() {
    try {
        const res = await fetch(`${API}/api/v1/journal/history?limit=50`);
        const data = await res.json();
        renderHistory(data.trades);
    } catch (err) {
        console.error('Failed to load history:', err);
    }
}

function renderHistory(trades) {
    const el = document.getElementById('history-list');
    if (!el) return;

    if (!trades || trades.length === 0) {
        el.innerHTML = '<p class="muted-text" style="text-align:center;padding:20px;">No closed trades yet</p>';
        return;
    }

    el.innerHTML = trades.map(t => {
        const pnl = t.pnl || 0;
        const pnlClass = pnl >= 0 ? 'positive' : 'negative';
        const pnlIcon = pnl >= 0 ? '✅' : '❌';
        const dir = t.direction === 'LONG' ? '🟢' : '🔴';
        const date = t.entry_time ? new Date(t.entry_time).toLocaleDateString() : '';
        return `
            <div class="history-item">
                <div class="history-header">
                    <span class="history-symbol">${dir} ${t.entity}</span>
                    <span class="history-date">${date}</span>
                </div>
                <div class="history-details">
                    <span>${t.direction} | ₹${formatNum(t.entry_price)} → ₹${formatNum(t.exit_price || 0)}</span>
                    <span class="${pnlClass}">${pnlIcon} ₹${formatNum(pnl)}</span>
                </div>
                ${t.outcome_tag ? `<span class="outcome-tag tag-${t.outcome_tag.toLowerCase()}">${t.outcome_tag}</span>` : ''}
                ${t.notes ? `<p class="history-notes">${t.notes}</p>` : ''}
            </div>
        `;
    }).join('');
}

// ========= Performance Tab =========

async function loadPerformance() {
    try {
        const res = await fetch(`${API}/api/v1/journal/performance`);
        const data = await res.json();
        renderPerformance(data.stats);
    } catch (err) {
        console.error('Failed to load performance:', err);
    }
}

function renderPerformance(stats) {
    if (!stats) return;

    setText('perf-total-trades', stats.total_trades || 0);
    setText('perf-win-rate', stats.win_rate ? `${stats.win_rate.toFixed(1)}%` : 'N/A');
    setText('perf-total-pnl', stats.total_pnl ? `₹${formatNum(stats.total_pnl)}` : '₹0');
    setText('perf-avg-win', stats.avg_win ? `₹${formatNum(stats.avg_win)}` : '—');
    setText('perf-avg-loss', stats.avg_loss ? `₹${formatNum(stats.avg_loss)}` : '—');
    setText('perf-best-trade', stats.best_trade ? `₹${formatNum(stats.best_trade)}` : '—');
    setText('perf-worst-trade', stats.worst_trade ? `₹${formatNum(stats.worst_trade)}` : '—');
    setText('perf-profit-factor', stats.profit_factor ? stats.profit_factor.toFixed(2) : '—');

    const totalPnlEl = document.getElementById('perf-total-pnl');
    if (totalPnlEl) {
        totalPnlEl.className = (stats.total_pnl || 0) >= 0 ? 'positive' : 'negative';
    }
}

// ========= Helpers =========

function formatNum(n) {
    if (n === null || n === undefined) return '0';
    return Number(n).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.classList.add('toast-show'), 10);
    setTimeout(() => { toast.classList.remove('toast-show'); setTimeout(() => toast.remove(), 300); }, 3000);
}

// ========= Journal Tab Switching =========

function switchJournalTab(tabName) {
    document.querySelectorAll('.journal-sub-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.journal-panel').forEach(p => p.classList.remove('active'));
    document.querySelector(`.journal-sub-tab[data-tab="${tabName}"]`)?.classList.add('active');
    document.getElementById(`journal-${tabName}`)?.classList.add('active');

    if (tabName === 'positions') loadPositions();
    if (tabName === 'history') loadHistory();
    if (tabName === 'performance') loadPerformance();
}

// Expose globals
window.submitTrade = submitTrade;
window.loadPositions = loadPositions;
window.loadHistory = loadHistory;
window.loadPerformance = loadPerformance;
window.closeTrade = closeTrade;
window.promptCloseTrade = promptCloseTrade;
window.switchJournalTab = switchJournalTab;
