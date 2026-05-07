// ===== CHART RENDERING (Plotly.js) =====

function renderPriceChart(chartData) {
    if (!chartData || chartData.length === 0) return;

    const dates = chartData.map(d => d.date);
    const opens = chartData.map(d => d.open);
    const highs = chartData.map(d => d.high);
    const lows = chartData.map(d => d.low);
    const closes = chartData.map(d => d.close);

    const traces = [];

    // Candlestick
    traces.push({
        type: 'candlestick',
        x: dates,
        open: opens,
        high: highs,
        low: lows,
        close: closes,
        name: 'NIFTY 50',
        increasing: { line: { color: '#00C851' } },
        decreasing: { line: { color: '#ff4444' } }
    });

    // SMA 20
    const sma20 = chartData.map(d => d.sma_20).filter(v => v != null);
    if (sma20.length > 0) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates.slice(dates.length - sma20.length),
            y: sma20,
            name: 'SMA 20',
            line: { color: '#ff9800', width: 1.5 }
        });
    }

    // SMA 50
    const sma50 = chartData.map(d => d.sma_50).filter(v => v != null);
    if (sma50.length > 0) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates.slice(dates.length - sma50.length),
            y: sma50,
            name: 'SMA 50',
            line: { color: '#2196F3', width: 1.5 }
        });
    }

    // Bollinger Bands
    const bbUpper = chartData.map(d => d.bb_upper).filter(v => v != null);
    const bbLower = chartData.map(d => d.bb_lower).filter(v => v != null);
    if (bbUpper.length > 0) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates.slice(dates.length - bbUpper.length),
            y: bbUpper,
            name: 'BB Upper',
            line: { color: 'rgba(156,39,176,0.5)', width: 1, dash: 'dot' }
        });
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates.slice(dates.length - bbLower.length),
            y: bbLower,
            name: 'BB Lower',
            line: { color: 'rgba(156,39,176,0.5)', width: 1, dash: 'dot' },
            fill: 'tonexty',
            fillcolor: 'rgba(156,39,176,0.05)'
        });
    }

    const layout = {
        title: { text: 'NIFTY 50 Price Chart', font: { color: '#e8e8f0' } },
        xaxis: {
            title: 'Date',
            rangeslider: { visible: false },
            color: '#a0a0b8',
            gridcolor: '#2a2a3e'
        },
        yaxis: {
            title: 'Price (₹)',
            color: '#a0a0b8',
            gridcolor: '#2a2a3e'
        },
        height: 400,
        paper_bgcolor: '#1e1e2e',
        plot_bgcolor: '#1e1e2e',
        font: { color: '#e8e8f0' },
        legend: { font: { color: '#a0a0b8' } },
        margin: { t: 40, r: 20, b: 40, l: 60 }
    };

    Plotly.newPlot('price-chart', traces, layout, { responsive: true });
}

function renderRSIChart(chartData) {
    if (!chartData || chartData.length === 0) return;

    const dates = chartData.map(d => d.date);
    const rsiValues = chartData.map(d => d.rsi).filter(v => v != null);

    if (rsiValues.length === 0) return;

    const traces = [{
        type: 'scatter',
        mode: 'lines',
        x: dates.slice(dates.length - rsiValues.length),
        y: rsiValues,
        name: 'RSI',
        line: { color: '#9C27B0', width: 2 }
    }];

    const layout = {
        title: { text: 'RSI (14)', font: { color: '#e8e8f0' } },
        xaxis: {
            title: 'Date',
            color: '#a0a0b8',
            gridcolor: '#2a2a3e'
        },
        yaxis: {
            title: 'RSI',
            range: [0, 100],
            color: '#a0a0b8',
            gridcolor: '#2a2a3e'
        },
        shapes: [
            {
                type: 'line', x0: dates[0], x1: dates[dates.length - 1], y0: 70, y1: 70,
                line: { color: '#ff4444', dash: 'dash', width: 1 }
            },
            {
                type: 'line', x0: dates[0], x1: dates[dates.length - 1], y0: 30, y1: 30,
                line: { color: '#00C851', dash: 'dash', width: 1 }
            }
        ],
        annotations: [
            {
                x: dates[dates.length - 1], y: 70, text: 'Overbought', showarrow: false,
                font: { color: '#ff4444', size: 10 }, xanchor: 'right'
            },
            {
                x: dates[dates.length - 1], y: 30, text: 'Oversold', showarrow: false,
                font: { color: '#00C851', size: 10 }, xanchor: 'right'
            }
        ],
        height: 200,
        paper_bgcolor: '#1e1e2e',
        plot_bgcolor: '#1e1e2e',
        font: { color: '#e8e8f0' },
        margin: { t: 40, r: 20, b: 40, l: 60 }
    };

    Plotly.newPlot('rsi-chart', traces, layout, { responsive: true });
}
