const form = document.getElementById("search-form");
const tickerInput = document.getElementById("ticker-input");
const statusEl = document.getElementById("status");
const canvas = document.getElementById("revenue-chart");

let chart = null;

const PALETTE = [
  "#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed",
  "#0891b2", "#db2777", "#65a30d", "#ea580c", "#4338ca",
];

async function loadSegments(ticker) {
  statusEl.textContent = "Loading...";

  try {
    const res = await fetch(`/api/revenue-segments?ticker=${encodeURIComponent(ticker)}`);
    const payload = await res.json();

    if (!res.ok) {
      throw new Error(payload.error || "Failed to load data");
    }

    statusEl.textContent = "";
    renderChart(payload);
  } catch (err) {
    statusEl.textContent = err.message;
    if (chart) {
      chart.destroy();
      chart = null;
    }
  }
}

function renderChart(payload) {
  const datasets = payload.datasets.map((ds, i) => ({
    label: ds.label,
    data: ds.data,
    borderColor: PALETTE[i % PALETTE.length],
    backgroundColor: PALETTE[i % PALETTE.length],
    spanGaps: true,
    tension: 0.2,
  }));

  if (chart) {
    chart.destroy();
  }

  chart = new Chart(canvas, {
    type: "line",
    data: {
      labels: payload.labels,
      datasets,
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        title: {
          display: true,
          text: `${payload.ticker} Revenue by Segment`,
        },
      },
      scales: {
        y: {
          ticks: {
            callback: (value) => `$${(value / 1e9).toFixed(1)}B`,
          },
        },
      },
    },
  });
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const ticker = tickerInput.value.trim();
  if (ticker) {
    loadSegments(ticker);
  }
});

// Load default ticker on page load
loadSegments(tickerInput.value.trim());
