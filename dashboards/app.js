/* global Chart */
let hourlyChart, costChart, costDonutChart, topUsersChart, radarChart;
let responseGauge, errorGauge, throughputGauge, trafficChart;
let currentAnalytics = null;

// ---------- Config thresholds mirroring Python config.py ----------
const RESPONSE_TIME_THRESHOLDS_MS = { medium: 500, high: 1000, critical: 2000 };
const ERROR_RATE_THRESHOLDS_PERCENT = { medium: 5.0, high: 10.0, critical: 15.0 };
const COST_RATES = {
  per_request_usd: 0.0001,
  per_ms_execution_usd: 0.000002,
  memory_small_usd: 0.00001,
  memory_medium_usd: 0.00005,
  memory_large_usd: 0.0001
};
const TOP_USERS_LIMIT = 5;

// Color palette
const COLORS = {
  brand: '#6366f1',
  purple: '#8b5cf6',
  cyan: '#06b6d4',
  green: '#10b981',
  yellow: '#f59e0b',
  red: '#ef4444',
  blue: '#3b82f6',
  pink: '#ec4899'
};

const GRADIENT_COLORS = [
  '#6366f1', '#8b5cf6', '#a855f7', '#d946ef', '#ec4899',
  '#f43f5e', '#ef4444', '#f97316', '#f59e0b', '#eab308'
];

// ---------- UI helpers ----------
function setLoading(isLoading) {
  const overlay = document.getElementById('loadingOverlay');
  const metrics = document.querySelectorAll('.metric');
  if (isLoading) {
    overlay.classList.remove('hidden');
    metrics.forEach(m => m.classList.add('skeleton'));
  } else {
    overlay.classList.add('hidden');
    metrics.forEach(m => m.classList.remove('skeleton'));
  }
}

function formatNumber(n) {
  if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
  if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
  return n.toLocaleString();
}

// ---------- Gauge Chart Helper ----------
function createGaugeChart(ctx, value, max, label, color) {
  const percentage = Math.min(value / max, 1);
  const healthScore = Math.max(0, 100 - (percentage * 100));
  
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      datasets: [{
        data: [healthScore, 100 - healthScore],
        backgroundColor: [color, 'rgba(255,255,255,0.05)'],
        borderWidth: 0,
        circumference: 270,
        rotation: 225
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      cutout: '75%',
      plugins: {
        legend: { display: false },
        tooltip: { enabled: false }
      }
    },
    plugins: [{
      id: 'gaugeText',
      afterDraw(chart) {
        const { ctx, chartArea } = chart;
        const centerX = (chartArea.left + chartArea.right) / 2;
        const centerY = (chartArea.top + chartArea.bottom) / 2 + 10;
        
        ctx.save();
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        
        ctx.font = 'bold 28px JetBrains Mono';
        ctx.fillStyle = '#fff';
        ctx.fillText(Math.round(healthScore) + '%', centerX, centerY - 5);
        
        ctx.font = '12px Space Grotesk';
        ctx.fillStyle = '#9ca3af';
        ctx.fillText('Health', centerX, centerY + 20);
        
        ctx.restore();
      }
    }]
  });
}

// ---------- Render Functions ----------
function renderSummary(data) {
  console.log('Rendering summary:', {
    total_requests: data.summary.total_requests,
    avg_response: data.summary.avg_response_time_ms,
    error_rate: data.summary.error_rate_percentage,
    total_cost: data.cost_analysis?.total_cost_usd,
    endpoints: data.endpoint_stats?.length,
    anomalies: data.anomalies?.length
  });
  
  document.getElementById('totalRequests').textContent = formatNumber(data.summary.total_requests ?? 0);
  document.getElementById('avgResp').textContent = (data.summary.avg_response_time_ms ?? 0).toFixed(1);
  document.getElementById('errorRate').textContent = (data.summary.error_rate_percentage ?? 0).toFixed(2);
  document.getElementById('totalCost').textContent = '$' + (data.cost_analysis?.total_cost_usd ?? 0).toFixed(4);
  document.getElementById('endpointCount').textContent = (data.endpoint_stats?.length ?? 0);
  document.getElementById('anomalyCount').textContent = (data.anomalies?.length ?? 0);
}

function renderGauges(data) {
  const avgResp = data.summary.avg_response_time_ms ?? 0;
  const errorRate = data.summary.error_rate_percentage ?? 0;
  const totalReqs = data.summary.total_requests ?? 0;
  
  // Response Time Gauge
  const respCtx = document.getElementById('responseGauge').getContext('2d');
  if (responseGauge) responseGauge.destroy();
  responseGauge = createGaugeChart(respCtx, avgResp, 1000, 'Response', COLORS.green);
  
  // Error Rate Gauge
  const errCtx = document.getElementById('errorGauge').getContext('2d');
  if (errorGauge) errorGauge.destroy();
  errorGauge = createGaugeChart(errCtx, errorRate, 15, 'Errors', COLORS.yellow);
  
  // Throughput Gauge (based on requests per endpoint)
  const throughputCtx = document.getElementById('throughputGauge').getContext('2d');
  if (throughputGauge) throughputGauge.destroy();
  const avgReqsPerEndpoint = (data.endpoint_stats?.length ?? 1) > 0 
    ? totalReqs / data.endpoint_stats.length 
    : 0;
  throughputGauge = createGaugeChart(throughputCtx, Math.min(avgReqsPerEndpoint, 10000), 10000, 'Throughput', COLORS.cyan);
}

function renderTrafficFlow(data) {
  const ctx = document.getElementById('trafficFlow').getContext('2d');
  if (trafficChart) trafficChart.destroy();
  
  const hourly = data.hourly_distribution || {};
  const labels = Object.keys(hourly).sort();
  const values = labels.map(k => hourly[k]);
  
  // Create gradient
  const gradient = ctx.createLinearGradient(0, 0, ctx.canvas.width, 0);
  gradient.addColorStop(0, 'rgba(99, 102, 241, 0.8)');
  gradient.addColorStop(0.5, 'rgba(139, 92, 246, 0.8)');
  gradient.addColorStop(1, 'rgba(6, 182, 212, 0.8)');
  
  const gradientFill = ctx.createLinearGradient(0, 0, 0, 200);
  gradientFill.addColorStop(0, 'rgba(99, 102, 241, 0.3)');
  gradientFill.addColorStop(1, 'rgba(99, 102, 241, 0)');
  
  trafficChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Traffic',
        data: values,
        borderColor: gradient,
        backgroundColor: gradientFill,
        borderWidth: 3,
        fill: true,
        tension: 0.4,
        pointRadius: 4,
        pointBackgroundColor: '#fff',
        pointBorderColor: COLORS.brand,
        pointBorderWidth: 2,
        pointHoverRadius: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af' }
        },
        y: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af' }
        }
      },
      interaction: {
        intersect: false,
        mode: 'index'
      }
    }
  });
}

function renderHeatmap(data) {
  const canvas = document.getElementById('heatmapChart');
  const ctx = canvas.getContext('2d');

  // Prefer a true endpoint x hour matrix built from dataset if available
  const endpointHourAvgMs = data.ui_aux && data.ui_aux.endpointHourAvgMs ? data.ui_aux.endpointHourAvgMs : null;
  const endpoints =
    endpointHourAvgMs ? Object.keys(endpointHourAvgMs).sort() : (data.endpoint_stats || []).map(e => e.endpoint).sort();
  const hours = Object.keys(data.hourly_distribution || {}).sort();

  // Set canvas size
  const container = canvas.parentElement;
  const width = container.clientWidth || 800;
  const height = 300;
  canvas.width = width;
  canvas.height = height;
  ctx.clearRect(0, 0, width, height);

  if (endpoints.length === 0 || hours.length === 0) {
    ctx.fillStyle = '#9ca3af';
    ctx.font = '14px Space Grotesk';
    ctx.textAlign = 'center';
    ctx.fillText('No data available', width / 2, height / 2);
    return;
  }

  const leftMargin = 140;
  const topMargin = 32;
  const availableWidth = width - leftMargin - 20;
  const availableHeight = height - topMargin - 16;
  const visibleEndpoints = endpoints.slice(0, Math.max(1, Math.min(endpoints.length, Math.floor(availableHeight / 22))));
  const cellWidth = availableWidth / Math.max(1, hours.length);
  const cellHeight = availableHeight / Math.max(1, visibleEndpoints.length);

  // Draw hour labels
  ctx.fillStyle = '#9ca3af';
  ctx.font = '11px Space Grotesk';
  ctx.textAlign = 'center';
  hours.forEach((hour, xIndex) => {
    ctx.fillText(hour, leftMargin + xIndex * cellWidth + cellWidth / 2, 18);
  });

  // Draw heatmap cells
  visibleEndpoints.forEach((endpoint, yIndex) => {
    // Endpoint label
    ctx.fillStyle = '#e5e7eb';
    ctx.font = '11px JetBrains Mono';
    ctx.textAlign = 'right';
    const label = endpoint.length > 28 ? endpoint.slice(0, 27) + '…' : endpoint;
    ctx.fillText(label, leftMargin - 10, topMargin + yIndex * cellHeight + cellHeight / 2 + 4);

    hours.forEach((hour, xIndex) => {
      // Compute value: avg ms per endpoint-hour if available, else fallback to endpoint average
      let value = 0;
      if (endpointHourAvgMs && endpointHourAvgMs[endpoint] && endpointHourAvgMs[endpoint][hour]) {
        value = endpointHourAvgMs[endpoint][hour];
      } else {
        const epStat = (data.endpoint_stats || []).find(e => e.endpoint === endpoint);
        value = epStat ? epStat.avg_response_time_ms || 0 : 0;
      }

      let color, alpha;
      if (value < 200) {
        color = COLORS.green;
        alpha = 0.65;
      } else if (value < 500) {
        color = COLORS.blue;
        alpha = 0.7;
      } else if (value < 1000) {
        color = COLORS.yellow;
        alpha = 0.8;
      } else {
        color = COLORS.red;
        alpha = 0.9;
      }

      ctx.fillStyle = color;
      ctx.globalAlpha = alpha;
      ctx.fillRect(
        leftMargin + xIndex * cellWidth + 2,
        topMargin + yIndex * cellHeight + 2,
        Math.max(1, cellWidth - 4),
        Math.max(1, cellHeight - 4)
      );
      ctx.globalAlpha = 1;

      // Cell border
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.08)';
      ctx.lineWidth = 1;
      ctx.strokeRect(
        leftMargin + xIndex * cellWidth + 2,
        topMargin + yIndex * cellHeight + 2,
        Math.max(1, cellWidth - 4),
        Math.max(1, cellHeight - 4)
      );
    });
  });
}

function renderHourlyDistribution(d) {
  const labels = Object.keys(d || {}).sort();
  const values = labels.map(k => d[k]);
  const ctx = document.getElementById('hourlyChart').getContext('2d');
  
  if (hourlyChart) hourlyChart.destroy();
  
  const gradient = ctx.createLinearGradient(0, 0, 0, 250);
  gradient.addColorStop(0, 'rgba(99, 102, 241, 0.8)');
  gradient.addColorStop(1, 'rgba(99, 102, 241, 0.2)');
  
  hourlyChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Requests',
        data: values,
        backgroundColor: gradient,
        borderColor: COLORS.brand,
        borderWidth: 1,
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: '#9ca3af' }
        },
        y: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af' }
        }
      }
    }
  });
}

function renderCostDonut(costAnalysis) {
  const ctx = document.getElementById('costDonut').getContext('2d');
  if (costDonutChart) costDonutChart.destroy();
  
  const breakdown = costAnalysis?.cost_breakdown || {};
  const data = [
    breakdown.request_costs || 0,
    breakdown.execution_costs || 0,
    breakdown.memory_costs || 0
  ];
  
  costDonutChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Request Costs', 'Execution Costs', 'Memory Costs'],
      datasets: [{
        data,
        backgroundColor: [COLORS.brand, COLORS.purple, COLORS.cyan],
        borderWidth: 0,
        hoverOffset: 8
      }]
    },
    options: {
      responsive: true,
      cutout: '60%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#9ca3af', padding: 16, usePointStyle: true }
        }
      }
    }
  });
}

function renderCostByEndpoint(costAnalysis) {
  const items = (costAnalysis?.cost_by_endpoint || []).slice().sort((a, b) => b.total_cost - a.total_cost).slice(0, 8);
  const labels = items.map(i => i.endpoint.replace('/api/', ''));
  const values = items.map(i => i.total_cost);
  const ctx = document.getElementById('costChart').getContext('2d');
  
  if (costChart) costChart.destroy();
  
  costChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'USD',
        data: values,
        backgroundColor: GRADIENT_COLORS.slice(0, items.length),
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af' }
        },
        y: {
          grid: { display: false },
          ticks: { color: '#9ca3af' }
        }
      }
    }
  });
}

function renderTopUsers(data) {
  const users = data.top_users_by_requests || [];
  const labels = users.map(u => u.user_id.replace('user_', 'U'));
  const values = users.map(u => u.request_count);
  const ctx = document.getElementById('topUsersChart').getContext('2d');
  
  if (topUsersChart) topUsersChart.destroy();
  
  topUsersChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Requests',
        data: values,
        backgroundColor: [COLORS.cyan, COLORS.green, COLORS.yellow, COLORS.purple, COLORS.pink],
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { color: '#9ca3af' }
        },
        y: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af' }
        }
      }
    }
  });
}

function renderRadar(data) {
  const endpoints = (data.endpoint_stats || []).slice(0, 6);
  if (endpoints.length === 0) return;
  
  const ctx = document.getElementById('radarChart').getContext('2d');
  if (radarChart) radarChart.destroy();
  
  const labels = endpoints.map(e => e.endpoint.replace('/api/', ''));
  const maxResp = Math.max(...endpoints.map(e => e.avg_response_time_ms || 1));
  const maxReqs = Math.max(...endpoints.map(e => e.request_count || 1));
  
  radarChart = new Chart(ctx, {
    type: 'radar',
    data: {
      labels,
      datasets: [
        {
          label: 'Response Time',
          data: endpoints.map(e => ((e.avg_response_time_ms || 0) / maxResp) * 100),
          backgroundColor: 'rgba(99, 102, 241, 0.2)',
          borderColor: COLORS.brand,
          borderWidth: 2,
          pointBackgroundColor: COLORS.brand
        },
        {
          label: 'Request Volume',
          data: endpoints.map(e => ((e.request_count || 0) / maxReqs) * 100),
          backgroundColor: 'rgba(16, 185, 129, 0.2)',
          borderColor: COLORS.green,
          borderWidth: 2,
          pointBackgroundColor: COLORS.green
        }
      ]
    },
    options: {
      responsive: true,
      scales: {
        r: {
          grid: { color: 'rgba(255,255,255,0.1)' },
          angleLines: { color: 'rgba(255,255,255,0.1)' },
          pointLabels: { color: '#9ca3af' },
          ticks: { display: false }
        }
      },
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#9ca3af', usePointStyle: true }
        }
      }
    }
  });
}

function renderAnomalyTimeline(anomalies) {
  const container = document.getElementById('anomalyTimeline');
  container.innerHTML = '';
  
  if (!anomalies || anomalies.length === 0) {
    container.innerHTML = '<div class="empty-state">✅ No anomalies detected</div>';
    return;
  }
  
  const icons = {
    request_spike: '📈',
    response_time_degradation: '🐢',
    error_cluster: '💥',
    unusual_user_behavior: '👤'
  };
  
  const typeLabels = {
    request_spike: 'Request Spike',
    response_time_degradation: 'Response Degradation',
    error_cluster: 'Error Cluster',
    unusual_user_behavior: 'Unusual User'
  };
  
  anomalies.forEach(a => {
    const item = document.createElement('div');
    item.className = `anomaly-item ${a.severity || 'medium'}`;
    
    let details = '';
    if (a.endpoint) details += `Endpoint: ${a.endpoint}`;
    if (a.timestamp) details += ` • ${a.timestamp}`;
    if (a.time_window) details += ` • Window: ${a.time_window}`;
    if (a.user_id) details += ` • User: ${a.user_id}`;
    if (a.actual_rate) details += ` • Rate: ${a.actual_rate} (normal: ${a.normal_rate})`;
    if (a.error_count) details += ` • Errors: ${a.error_count}`;
    if (a.request_share_percentage) details += ` • Share: ${a.request_share_percentage}%`;
    
    item.innerHTML = `
      <div class="anomaly-icon">${icons[a.type] || '⚠️'}</div>
      <div class="anomaly-content">
        <div class="anomaly-type">${typeLabels[a.type] || a.type}</div>
        <div class="anomaly-details">${details}</div>
      </div>
      <span class="anomaly-badge">${a.severity || 'medium'}</span>
    `;
    
    container.appendChild(item);
  });
}

function renderList(id, items, isIssue = false) {
  const el = document.getElementById(id);
  el.innerHTML = '';
  
  if (!items || !items.length) {
    const li = document.createElement('li');
    li.textContent = isIssue ? '✅ No issues detected' : '💡 No recommendations';
    li.style.fontStyle = 'italic';
    li.style.color = '#9ca3af';
    el.appendChild(li);
    return;
  }
  
  if (Array.isArray(items) && typeof items[0] === 'string') {
    for (const s of items) {
      const li = document.createElement('li');
      li.textContent = s;
      el.appendChild(li);
    }
  } else {
    for (const obj of items) {
      const li = document.createElement('li');
      if (obj.severity) {
        li.className = `issue-${obj.severity}`;
      }
      const text = obj.type === 'slow_endpoint' 
        ? `${obj.endpoint}: avg ${obj.avg_response_time_ms}ms (threshold: ${obj.threshold_ms}ms) - ${obj.severity}`
        : obj.type === 'high_error_rate'
        ? `${obj.endpoint}: ${obj.error_rate_percentage}% error rate - ${obj.severity}`
        : JSON.stringify(obj);
      li.textContent = text;
      el.appendChild(li);
    }
  }
}

function renderEndpointTable(data) {
  const tbody = document.querySelector('#endpointTable tbody');
  tbody.innerHTML = '';
  
  const endpoints = data.endpoint_stats || [];
  if (endpoints.length === 0) {
    const tr = document.createElement('tr');
    tr.innerHTML = '<td colspan="7" style="text-align:center;color:#9ca3af;">No endpoint data</td>';
    tbody.appendChild(tr);
    return;
  }
  
  endpoints.forEach(ep => {
    const tr = document.createElement('tr');
    const statusClass = ep.most_common_status < 400 ? 'success' : 'error';
    tr.innerHTML = `
      <td>${ep.endpoint}</td>
      <td>${formatNumber(ep.request_count)}</td>
      <td>${ep.avg_response_time_ms.toFixed(1)}</td>
      <td>${ep.fastest_request_ms}</td>
      <td>${ep.slowest_request_ms}</td>
      <td>${ep.error_count}</td>
      <td><span class="status-badge ${statusClass}">${ep.most_common_status}</span></td>
    `;
    tbody.appendChild(tr);
  });
}

function renderAll(analytics) {
  renderSummary(analytics);
  renderGauges(analytics);
  renderTrafficFlow(analytics);
  renderHeatmap(analytics);
  renderHourlyDistribution(analytics.hourly_distribution || {});
  renderCostDonut(analytics.cost_analysis || {});
  renderCostByEndpoint(analytics.cost_analysis || { cost_by_endpoint: [] });
  renderTopUsers(analytics);
  renderRadar(analytics);
  renderAnomalyTimeline(analytics.anomalies || []);
  renderList('recs', analytics.recommendations || []);
  renderList('issues', analytics.performance_issues || [], true);
  renderEndpointTable(analytics);
}

// ---------- File handlers ----------
async function onAnalyticsSelected(e) {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  setLoading(true);
  try {
    const text = await file.text();
    const data = JSON.parse(text);
    currentAnalytics = data;
    renderAll(currentAnalytics);
    document.getElementById('downloadBtn').disabled = false;
  } catch (err) {
    alert('Failed to parse analytics JSON: ' + (err?.message || err));
  } finally {
    setLoading(false);
  }
}

async function onDatasetSelected(e) {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  console.log('Processing dataset file:', file.name, 'Size:', file.size);
  setLoading(true);
  try {
    const text = await file.text();
    const dataset = JSON.parse(text);
    console.log('Parsed dataset:', Array.isArray(dataset) ? dataset.length + ' logs' : 'Invalid format');
    
    // Compute on next tick to show overlay
    await new Promise(r => setTimeout(r, 50));
    currentAnalytics = computeAnalyticsFromDataset(dataset);
    
    console.log('Computed analytics:', {
      total_requests: currentAnalytics.summary.total_requests,
      avg_response: currentAnalytics.summary.avg_response_time_ms,
      error_rate: currentAnalytics.summary.error_rate_percentage,
      endpoints: currentAnalytics.endpoint_stats.length,
      cost: currentAnalytics.cost_analysis.total_cost_usd
    });
    
    renderAll(currentAnalytics);
    document.getElementById('downloadBtn').disabled = false;
  } catch (err) {
    alert('Failed to process dataset: ' + (err?.message || err));
    console.error('Dataset processing error:', err);
  } finally {
    setLoading(false);
  }
}

function onDownload() {
  if (!currentAnalytics) return;
  const blob = new Blob([JSON.stringify(currentAnalytics, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'out.json';
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

// ---------- Analytics (JS port of Python logic) ----------
function parseISO(ts) {
  if (typeof ts !== 'string' || !ts.trim()) return null;
  try {
    if (ts.endsWith('Z')) return new Date(ts);
    return new Date(ts);
  } catch { return null; }
}

function toNonNegativeInt(v) {
  if (typeof v === 'boolean') return null;
  const n = Number(v);
  if (!Number.isFinite(n)) return null;
  const ni = Math.trunc(n);
  return ni < 0 ? null : ni;
}

function floorTo5Min(date) {
  const d = new Date(date.getTime());
  d.setUTCSeconds(0, 0);
  const m = d.getUTCMinutes();
  const floored = m - (m % 5);
  d.setUTCMinutes(floored);
  return d;
}

function hourBucketLabel(date) {
  const h = String(date.getUTCHours()).padStart(2, '0');
  return `${h}:00`;
}

function formatISO(date) {
  if (!date) return null;
  return date.toISOString().replace('.000', '');
}

function normalizeLog(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const ts = parseISO(raw.timestamp);
  const endpoint = typeof raw.endpoint === 'string' ? raw.endpoint.trim() : null;
  const method = typeof raw.method === 'string' ? raw.method.trim().toUpperCase() : null;
  const response_time_ms = toNonNegativeInt(raw.response_time_ms);
  const status_code = toNonNegativeInt(raw.status_code);
  const user_id = typeof raw.user_id === 'string' ? raw.user_id.trim() : null;
  const request_size_bytes = toNonNegativeInt(raw.request_size_bytes);
  const response_size_bytes = toNonNegativeInt(raw.response_size_bytes);
  if (!ts || !endpoint || !method || !user_id || response_time_ms == null || status_code == null ||
      request_size_bytes == null || response_size_bytes == null) return null;
  const validMethods = new Set(['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS']);
  if (!validMethods.has(method)) return null;
  return { timestamp: ts, endpoint, method, response_time_ms, status_code, user_id, request_size_bytes, response_size_bytes };
}

function aggregate(logs) {
  const endpointAcc = {};
  const hourly = {};
  const userCounts = {};
  const fiveMin = {};
  // For heatmap: average response by endpoint x hour label (HH:00)
  const endpointHourSum = {};   // endpoint -> hour -> sum_ms
  const endpointHourCount = {}; // endpoint -> hour -> count
  let totalRequests = 0, totalResponse = 0, totalErrors = 0;
  let timeMin = null, timeMax = null;
  
  for (const raw of (Array.isArray(logs) ? logs : [])) {
    const e = normalizeLog(raw);
    if (!e) continue;
    totalRequests += 1;
    totalResponse += e.response_time_ms;
    if (e.status_code >= 400) totalErrors += 1;
    if (!timeMin || e.timestamp < timeMin) timeMin = e.timestamp;
    if (!timeMax || e.timestamp > timeMax) timeMax = e.timestamp;
    
    const acc = endpointAcc[e.endpoint] || {
      request_count: 0,
      sum_response_time_ms: 0,
      fastest_request_ms: null,
      slowest_request_ms: null,
      error_count: 0,
      status_counts: {},
      method_counts: {},
      memory_tier_counts: { small: 0, medium: 0, large: 0 }
    };
    acc.request_count += 1;
    acc.sum_response_time_ms += e.response_time_ms;
    acc.fastest_request_ms = acc.fastest_request_ms == null ? e.response_time_ms : Math.min(acc.fastest_request_ms, e.response_time_ms);
    acc.slowest_request_ms = acc.slowest_request_ms == null ? e.response_time_ms : Math.max(acc.slowest_request_ms, e.response_time_ms);
    if (e.status_code >= 400) acc.error_count += 1;
    acc.status_counts[e.status_code] = (acc.status_counts[e.status_code] || 0) + 1;
    acc.method_counts[e.method] = (acc.method_counts[e.method] || 0) + 1;
    if (e.response_size_bytes <= 1024) acc.memory_tier_counts.small += 1;
    else if (e.response_size_bytes <= 10 * 1024) acc.memory_tier_counts.medium += 1;
    else acc.memory_tier_counts.large += 1;
    endpointAcc[e.endpoint] = acc;
    
    const h = hourBucketLabel(e.timestamp);
    hourly[h] = (hourly[h] || 0) + 1;
    userCounts[e.user_id] = (userCounts[e.user_id] || 0) + 1;
    // Endpoint x hour aggregation
    if (!endpointHourSum[e.endpoint]) endpointHourSum[e.endpoint] = {};
    if (!endpointHourCount[e.endpoint]) endpointHourCount[e.endpoint] = {};
    endpointHourSum[e.endpoint][h] = (endpointHourSum[e.endpoint][h] || 0) + e.response_time_ms;
    endpointHourCount[e.endpoint][h] = (endpointHourCount[e.endpoint][h] || 0) + 1;
    
    const ws = floorTo5Min(e.timestamp);
    const epWindows = fiveMin[e.endpoint] || new Map();
    const key = ws.toISOString();
    const w = epWindows.get(key) || { count: 0, sum_response_time_ms: 0, error_count: 0, start: ws };
    w.count += 1;
    w.sum_response_time_ms += e.response_time_ms;
    if (e.status_code >= 400) w.error_count += 1;
    epWindows.set(key, w);
    fiveMin[e.endpoint] = epWindows;
  }
  // Build avg matrix
  const endpointHourAvgMs = {};
  for (const endpoint of Object.keys(endpointHourSum)) {
    endpointHourAvgMs[endpoint] = {};
    for (const hour of Object.keys(endpointHourSum[endpoint])) {
      const sum = endpointHourSum[endpoint][hour] || 0;
      const cnt = endpointHourCount[endpoint][hour] || 0;
      endpointHourAvgMs[endpoint][hour] = cnt ? Math.round((sum / cnt) * 100) / 100 : 0;
    }
  }
  return {
    totalRequests,
    totalResponse,
    totalErrors,
    timeMin,
    timeMax,
    endpointAcc,
    hourly,
    userCounts,
    fiveMin,
    endpointHourAvgMs
  };
}

function buildEndpointStats(endpointAcc) {
  const stats = [];
  for (const [endpoint, acc] of Object.entries(endpointAcc)) {
    const avg = acc.request_count ? acc.sum_response_time_ms / acc.request_count : 0;
    let mostCommonStatus = null;
    const entries = Object.entries(acc.status_counts);
    if (entries.length) {
      entries.sort((a, b) => b[1] - a[1] || Number(a[0]) - Number(b[0]));
      mostCommonStatus = Number(entries[0][0]);
    }
    stats.push({
      endpoint,
      request_count: acc.request_count,
      avg_response_time_ms: Math.round(avg * 100) / 100,
      slowest_request_ms: acc.slowest_request_ms || 0,
      fastest_request_ms: acc.fastest_request_ms || 0,
      error_count: acc.error_count,
      most_common_status: mostCommonStatus
    });
  }
  stats.sort((a, b) => a.endpoint.localeCompare(b.endpoint));
  return stats;
}

function severityFromResponse(avg) {
  if (avg > RESPONSE_TIME_THRESHOLDS_MS.critical) return 'critical';
  if (avg > RESPONSE_TIME_THRESHOLDS_MS.high) return 'high';
  if (avg > RESPONSE_TIME_THRESHOLDS_MS.medium) return 'medium';
  return null;
}

function severityFromErrorRate(rate) {
  if (rate > ERROR_RATE_THRESHOLDS_PERCENT.critical) return 'critical';
  if (rate > ERROR_RATE_THRESHOLDS_PERCENT.high) return 'high';
  if (rate > ERROR_RATE_THRESHOLDS_PERCENT.medium) return 'medium';
  return null;
}

function detectPerformanceIssues(stats, endpointAcc) {
  const issues = [];
  for (const s of stats) {
    const endpoint = s.endpoint;
    const avg = Number(s.avg_response_time_ms);
    const sev = severityFromResponse(avg);
    if (sev) {
      issues.push({
        type: 'slow_endpoint',
        endpoint,
        avg_response_time_ms: avg,
        threshold_ms: RESPONSE_TIME_THRESHOLDS_MS[sev],
        severity: sev
      });
    }
    const acc = endpointAcc[endpoint];
    if (acc.request_count > 0) {
      const er = (acc.error_count / acc.request_count) * 100.0;
      const sevEr = severityFromErrorRate(er);
      if (sevEr) {
        issues.push({
          type: 'high_error_rate',
          endpoint,
          error_rate_percentage: Math.round(er * 100) / 100,
          severity: sevEr
        });
      }
    }
  }
  return issues;
}

function generateRecommendations(endpointStats, performanceIssues, endpointAcc) {
  const recs = [];
  for (const issue of performanceIssues) {
    if (issue.type === 'slow_endpoint') {
      recs.push(`Investigate ${issue.endpoint} performance (avg ${Math.trunc(issue.avg_response_time_ms)}ms exceeds ${issue.threshold_ms}ms threshold)`);
    } else if (issue.type === 'high_error_rate') {
      recs.push(`Alert: ${issue.endpoint} has ${issue.error_rate_percentage}% error rate`);
    }
  }
  for (const s of endpointStats) {
    const acc = endpointAcc[s.endpoint];
    const rc = acc.request_count;
    if (!rc) continue;
    const getCount = acc.method_counts.GET || 0;
    const getRatio = rc ? getCount / rc : 0;
    const er = rc ? (acc.error_count / rc) * 100 : 0;
    if (rc >= 100 && getRatio >= 0.8 && er < 2.0) {
      const potential = Math.trunc(getRatio * 100);
      recs.push(`Consider caching for ${s.endpoint} (${rc} requests, ${potential}% cache-hit potential)`);
    }
  }
  const seen = new Set();
  const out = [];
  for (const r of recs) {
    if (!seen.has(r)) { out.push(r); seen.add(r); }
  }
  return out;
}

function memoryCostForTiers(tiers) {
  return (tiers.small || 0) * COST_RATES.memory_small_usd
    + (tiers.medium || 0) * COST_RATES.memory_medium_usd
    + (tiers.large || 0) * COST_RATES.memory_large_usd;
}

function computeCosts(endpointAcc) {
  let requestCosts = 0, executionCosts = 0, memoryCosts = 0;
  const cbe = [];
  let potentialSavings = 0;
  for (const [endpoint, acc] of Object.entries(endpointAcc)) {
    if (acc.request_count <= 0) {
      cbe.push({ endpoint, total_cost: 0, cost_per_request: 0 });
      continue;
    }
    const reqCost = acc.request_count * COST_RATES.per_request_usd;
    const exeCost = acc.sum_response_time_ms * COST_RATES.per_ms_execution_usd;
    const memCost = memoryCostForTiers(acc.memory_tier_counts);
    requestCosts += reqCost;
    executionCosts += exeCost;
    memoryCosts += memCost;
    const total = reqCost + exeCost + memCost;
    cbe.push({
      endpoint,
      total_cost: Math.round(total * 1e6) / 1e6,
      cost_per_request: Math.round((total / acc.request_count) * 1e6) / 1e6
    });
    const avg = acc.sum_response_time_ms / acc.request_count;
    const thr = RESPONSE_TIME_THRESHOLDS_MS.medium;
    if (avg > thr) {
      const extraMs = avg - thr;
      potentialSavings += (extraMs * acc.request_count) * COST_RATES.per_ms_execution_usd;
    }
  }
  cbe.sort((a, b) => a.endpoint.localeCompare(b.endpoint));
  const totalCost = requestCosts + executionCosts + memoryCosts;
  return {
    total_cost_usd: Math.round(totalCost * 1e6) / 1e6,
    cost_breakdown: {
      request_costs: Math.round(requestCosts * 1e6) / 1e6,
      execution_costs: Math.round(executionCosts * 1e6) / 1e6,
      memory_costs: Math.round(memoryCosts * 1e6) / 1e6
    },
    cost_by_endpoint: cbe,
    optimization_potential_usd: Math.round(potentialSavings * 1e6) / 1e6
  };
}

function detectAnomalies(agg) {
  const anomalies = [];
  if (!agg.totalRequests) return anomalies;
  
  let windowsSpan = 0;
  if (agg.timeMin && agg.timeMax) {
    const deltaMs = agg.timeMax - agg.timeMin;
    const totalMin = Math.floor(deltaMs / 60000) + 1;
    windowsSpan = Math.max(1, Math.floor((totalMin + 4) / 5));
  }
  
  for (const [endpoint, map] of Object.entries(agg.fiveMin)) {
    const windows = Array.from(map.values());
    const totalForEndpoint = windows.reduce((s, w) => s + w.count, 0);
    const normalRate = windowsSpan > 0 ? (totalForEndpoint / windowsSpan) : 0;
    const sumRt = windows.reduce((s, w) => s + w.sum_response_time_ms, 0);
    const baselineAvg = totalForEndpoint > 0 ? (sumRt / totalForEndpoint) : 0;
    
    for (const w of windows) {
      if (normalRate > 0 && w.count > (3 * normalRate)) {
        anomalies.push({
          type: 'request_spike',
          endpoint,
          timestamp: w.start.toISOString().replace('.000', ''),
          normal_rate: Math.round(normalRate),
          actual_rate: w.count,
          severity: 'high'
        });
      }
      if (w.count > 0) {
        const winAvg = w.sum_response_time_ms / w.count;
        if (baselineAvg > 0 && winAvg > (2 * baselineAvg)) {
          anomalies.push({
            type: 'response_time_degradation',
            endpoint,
            timestamp: w.start.toISOString().replace('.000', ''),
            baseline_avg_ms: Math.round(baselineAvg * 100) / 100,
            window_avg_ms: Math.round(winAvg * 100) / 100,
            severity: 'high'
          });
        }
      }
      if (w.error_count > 10) {
        const start = w.start;
        const end = new Date(start.getTime() + 5 * 60000);
        const startS = `${String(start.getUTCHours()).padStart(2, '0')}:${String(start.getUTCMinutes()).padStart(2, '0')}`;
        const endS = `${String(end.getUTCHours()).padStart(2, '0')}:${String(end.getUTCMinutes()).padStart(2, '0')}`;
        anomalies.push({
          type: 'error_cluster',
          endpoint,
          time_window: `${startS}-${endS}`,
          error_count: w.error_count,
          severity: 'critical'
        });
      }
    }
  }
  
  const total = agg.totalRequests;
  for (const [user, count] of Object.entries(agg.userCounts)) {
    if (total && (count / total) > 0.5) {
      anomalies.push({
        type: 'unusual_user_behavior',
        user_id: user,
        request_share_percentage: Math.round((count / total) * 10000) / 100,
        severity: 'high'
      });
      break;
    }
  }
  return anomalies;
}

function computeAnalyticsFromDataset(logs) {
  const agg = aggregate(logs);
  const avgResp = agg.totalRequests ? (agg.totalResponse / agg.totalRequests) : 0;
  const errRate = agg.totalRequests ? ((agg.totalErrors / agg.totalRequests) * 100) : 0;
  const summary = {
    total_requests: agg.totalRequests,
    time_range: {
      start: agg.timeMin ? formatISO(agg.timeMin) : null,
      end: agg.timeMax ? formatISO(agg.timeMax) : null
    },
    avg_response_time_ms: Math.round(avgResp * 100) / 100,
    error_rate_percentage: Math.round(errRate * 100) / 100
  };
  const endpointStats = buildEndpointStats(agg.endpointAcc);
  const perfIssues = detectPerformanceIssues(endpointStats, agg.endpointAcc);
  const recs = generateRecommendations(endpointStats, perfIssues, agg.endpointAcc);
  const hourly = Object.fromEntries(Object.entries(agg.hourly).sort((a, b) => a[0].localeCompare(b[0])));
  const topUsers = Object.entries(agg.userCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, TOP_USERS_LIMIT)
    .map(([user_id, request_count]) => ({ user_id, request_count }));
  const cost = computeCosts(agg.endpointAcc);
  const anomalies = detectAnomalies(agg);
  return {
    summary,
    endpoint_stats: endpointStats,
    performance_issues: perfIssues,
    recommendations: recs,
    hourly_distribution: hourly,
    top_users_by_requests: topUsers,
    cost_analysis: cost,
    anomalies,
    ui_aux: {
      endpointHourAvgMs: agg.endpointHourAvgMs
    }
  };
}

// ---------- Demo Data ----------
function loadDemoData() {
  const demoLogs = [];
  const endpoints = ['/api/users', '/api/posts', '/api/comments', '/api/auth', '/api/payments', '/api/reports'];
  const users = ['user_001', 'user_002', 'user_003', 'user_004', 'user_005', 'user_006', 'user_007', 'user_008'];
  const methods = ['GET', 'POST', 'PUT', 'DELETE'];
  const baseTime = new Date('2025-01-15T08:00:00Z');
  
  // Generate 1000 logs over 6 hours
  for (let i = 0; i < 1000; i++) {
    const endpoint = endpoints[Math.floor(Math.random() * endpoints.length)];
    const method = endpoint.includes('reports') 
      ? 'GET' 
      : methods[Math.floor(Math.random() * methods.length)];
    const user = users[Math.floor(Math.random() * users.length)];
    
    // Vary response times by endpoint
    let responseTime;
    if (endpoint.includes('reports')) {
      responseTime = Math.floor(Math.random() * 1000) + 800; // Slow endpoint
    } else if (endpoint.includes('payments')) {
      responseTime = Math.floor(Math.random() * 800) + 300;
    } else {
      responseTime = Math.floor(Math.random() * 400) + 80;
    }
    
    // Vary status codes - payments has higher error rate
    let status;
    if (endpoint.includes('payments')) {
      status = Math.random() < 0.85 ? 200 : (Math.random() < 0.6 ? 500 : 400);
    } else {
      status = Math.random() < 0.96 ? 200 : (Math.random() < 0.5 ? 404 : 500);
    }
    
    // Spread over 6 hours
    const minuteOffset = Math.floor(Math.random() * 360);
    const timestamp = new Date(baseTime.getTime() + minuteOffset * 60000);
    
    demoLogs.push({
      timestamp: timestamp.toISOString(),
      endpoint,
      method,
      response_time_ms: responseTime,
      status_code: status,
      user_id: user,
      request_size_bytes: Math.floor(Math.random() * 3000) + 200,
      response_size_bytes: Math.floor(Math.random() * 15000) + 500
    });
  }
  
  setLoading(true);
  setTimeout(() => {
    try {
      currentAnalytics = computeAnalyticsFromDataset(demoLogs);
      renderAll(currentAnalytics);
      document.getElementById('downloadBtn').disabled = false;
      console.log('Demo data loaded:', {
        total_requests: currentAnalytics.summary.total_requests,
        avg_response: currentAnalytics.summary.avg_response_time_ms,
        error_rate: currentAnalytics.summary.error_rate_percentage,
        endpoints: currentAnalytics.endpoint_stats.length
      });
    } catch (err) {
      console.error('Demo data error:', err);
    } finally {
      setLoading(false);
    }
  }, 100);
}

// ---------- Init ----------
window.addEventListener('DOMContentLoaded', () => {
  const analyticsInput = document.getElementById('analyticsInput');
  const datasetInput = document.getElementById('datasetInput');
  const downloadBtn = document.getElementById('downloadBtn');
  
  let userUploaded = false;
  
  // File input handlers
  analyticsInput.addEventListener('change', (e) => {
    userUploaded = true;
    onAnalyticsSelected(e);
  });
  
  datasetInput.addEventListener('change', (e) => {
    userUploaded = true;
    onDatasetSelected(e);
  });
  
  downloadBtn.addEventListener('click', onDownload);
  
  // Load demo data only if user hasn't uploaded anything after 2 seconds
  console.log('Dashboard ready. Upload a file or demo data will load in 2 seconds...');
  setTimeout(() => {
    if (!currentAnalytics && !userUploaded) {
      console.log('Loading demo data...');
      loadDemoData();
    }
  }, 2000);
});
