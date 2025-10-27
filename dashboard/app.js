// DynoRL Dashboard - Real-time Monitoring
class DynoRLDashboard {
  constructor() {
    this.charts = {};
    this.data = {
      episodes: 0,
      rewards: [],
      actions: [],
      services: {
        frontend: { replicas: 1, cpu: 45, memory: 67, latency: 120 },
        backend: { replicas: 1, cpu: 32, memory: 54, latency: 95 },
        database: { replicas: 1, cpu: 78, memory: 89, latency: 200 },
        cache: { replicas: 1, cpu: 23, memory: 34, latency: 15 },
      },
      metrics: {
        avgReward: 0,
        sloViolations: 0,
        energyConsumption: 0,
        totalCost: 0,
      },
    };

    this.isTraining = false;
    this.trainingInterval = null;
    this.websocket = null;

    this.init();
  }

  init() {
    this.setupCharts();
    this.setupEventListeners();
    this.startSimulation();
    this.connectWebSocket();
  }

  setupCharts() {
    // Learning Curve Chart
    this.charts.learning = new Chart(document.getElementById("learningChart"), {
      type: "line",
      data: {
        labels: [],
        datasets: [
          {
            label: "Episode Reward",
            data: [],
            borderColor: "#6366f1",
            backgroundColor: "rgba(99, 102, 241, 0.1)",
            borderWidth: 2,
            fill: true,
            tension: 0.4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
          y: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
        },
      },
    });

    // Reward Distribution Chart
    this.charts.reward = new Chart(document.getElementById("rewardChart"), {
      type: "doughnut",
      data: {
        labels: ["Positive", "Negative", "Neutral"],
        datasets: [
          {
            data: [0, 0, 0],
            backgroundColor: ["#10b981", "#ef4444", "#6b7280"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: "#cbd5e1" },
          },
        },
      },
    });

    // Action Chart
    this.charts.action = new Chart(document.getElementById("actionChart"), {
      type: "bar",
      data: {
        labels: ["Scale Up", "No Action", "Scale Down"],
        datasets: [
          {
            data: [0, 0, 0],
            backgroundColor: ["#10b981", "#6b7280", "#f59e0b"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
          y: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
        },
      },
    });

    // Service Charts
    const services = ["frontend", "backend", "database", "cache"];
    services.forEach((service) => {
      this.charts[service] = new Chart(
        document.getElementById(`${service}Chart`),
        {
          type: "line",
          data: {
            labels: [],
            datasets: [
              {
                label: "CPU",
                data: [],
                borderColor: "#6366f1",
                backgroundColor: "rgba(99, 102, 241, 0.1)",
                borderWidth: 2,
                fill: false,
              },
              {
                label: "Memory",
                data: [],
                borderColor: "#8b5cf6",
                backgroundColor: "rgba(139, 92, 246, 0.1)",
                borderWidth: 2,
                fill: false,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: {
                display: false,
              },
            },
            scales: {
              x: {
                display: false,
              },
              y: {
                display: false,
              },
            },
          },
        }
      );
    });

    // Analytics Charts
    this.setupAnalyticsCharts();
  }

  setupAnalyticsCharts() {
    // Resource Utilization Chart
    this.charts.utilization = new Chart(
      document.getElementById("utilizationChart"),
      {
        type: "radar",
        data: {
          labels: ["CPU", "Memory", "Network", "Storage", "Latency"],
          datasets: [
            {
              label: "Current",
              data: [65, 70, 45, 80, 60],
              borderColor: "#6366f1",
              backgroundColor: "rgba(99, 102, 241, 0.2)",
              borderWidth: 2,
            },
            {
              label: "Optimal",
              data: [80, 75, 60, 85, 90],
              borderColor: "#10b981",
              backgroundColor: "rgba(16, 185, 129, 0.2)",
              borderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              labels: { color: "#cbd5e1" },
            },
          },
          scales: {
            r: {
              grid: { color: "#334155" },
              ticks: { color: "#94a3b8" },
            },
          },
        },
      }
    );

    // Cost Chart
    this.charts.cost = new Chart(document.getElementById("costChart"), {
      type: "line",
      data: {
        labels: ["1h", "2h", "3h", "4h", "5h", "6h"],
        datasets: [
          {
            label: "Cost ($)",
            data: [12.5, 15.2, 18.7, 22.1, 19.8, 16.3],
            borderColor: "#f59e0b",
            backgroundColor: "rgba(245, 158, 11, 0.1)",
            borderWidth: 2,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
          y: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
        },
      },
    });

    // Energy Chart
    this.charts.energy = new Chart(document.getElementById("energyChart"), {
      type: "bar",
      data: {
        labels: ["Frontend", "Backend", "Database", "Cache"],
        datasets: [
          {
            label: "Energy (W)",
            data: [45, 67, 89, 23],
            backgroundColor: ["#6366f1", "#8b5cf6", "#ef4444", "#10b981"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
          y: {
            grid: { color: "#334155" },
            ticks: { color: "#94a3b8" },
          },
        },
      },
    });
  }

  setupEventListeners() {
    // Training Controls
    document.getElementById("start-training").addEventListener("click", () => {
      this.startTraining();
    });

    document.getElementById("pause-training").addEventListener("click", () => {
      this.pauseTraining();
    });

    document.getElementById("reset-training").addEventListener("click", () => {
      this.resetTraining();
    });

    // Speed Control
    const speedSlider = document.getElementById("speed-slider");
    speedSlider.addEventListener("input", (e) => {
      document.getElementById("speed-value").textContent = e.target.value + "x";
      this.updateTrainingSpeed(parseInt(e.target.value));
    });

    // Epsilon Control
    const epsilonSlider = document.getElementById("epsilon-slider");
    epsilonSlider.addEventListener("input", (e) => {
      document.getElementById("epsilon-value").textContent = e.target.value;
      this.updateEpsilon(parseFloat(e.target.value));
    });

    // Time Selector
    document.querySelectorAll(".time-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        document
          .querySelectorAll(".time-btn")
          .forEach((b) => b.classList.remove("active"));
        e.target.classList.add("active");
        this.updateTimeRange(e.target.dataset.period);
      });
    });
  }

  connectWebSocket() {
    // Simulate WebSocket connection for demo
    console.log("Connecting to DynoRL backend...");

    // In a real implementation, this would connect to your backend
    // this.websocket = new WebSocket('ws://localhost:8000/ws');
    // this.websocket.onmessage = (event) => {
    //     const data = JSON.parse(event.data);
    //     this.updateDashboard(data);
    // };
  }

  startSimulation() {
    // Simulate real-time data updates
    setInterval(() => {
      this.simulateDataUpdate();
    }, 2000);
  }

  simulateDataUpdate() {
    if (!this.isTraining) return;

    // Simulate episode completion
    this.data.episodes++;

    // Generate random reward
    const reward = (Math.random() - 0.5) * 2000;
    this.data.rewards.push(reward);

    // Update metrics
    this.data.metrics.avgReward =
      this.data.rewards.slice(-10).reduce((a, b) => a + b, 0) /
      Math.min(10, this.data.rewards.length);
    this.data.metrics.sloViolations = Math.floor(Math.random() * 5);
    this.data.metrics.energyConsumption = 1000 + Math.random() * 1000;

    // Simulate service scaling
    this.simulateServiceScaling();

    // Update dashboard
    this.updateDashboard();
  }

  simulateServiceScaling() {
    const services = Object.keys(this.data.services);
    const service = services[Math.floor(Math.random() * services.length)];
    const action = Math.random();

    if (action < 0.3) {
      // Scale up
      this.data.services[service].replicas = Math.min(
        8,
        this.data.services[service].replicas + 1
      );
      this.addActionToTimeline(
        `${service} scaled up to ${this.data.services[service].replicas} replicas`,
        "success"
      );
    } else if (action < 0.6) {
      // Scale down
      this.data.services[service].replicas = Math.max(
        1,
        this.data.services[service].replicas - 1
      );
      this.addActionToTimeline(
        `${service} scaled down to ${this.data.services[service].replicas} replicas`,
        "warning"
      );
    } else {
      // No action
      this.addActionToTimeline(`No scaling action for ${service}`, "info");
    }

    // Update resource utilization
    Object.keys(this.data.services).forEach((service) => {
      this.data.services[service].cpu = Math.max(
        10,
        Math.min(
          100,
          this.data.services[service].cpu + (Math.random() - 0.5) * 20
        )
      );
      this.data.services[service].memory = Math.max(
        10,
        Math.min(
          100,
          this.data.services[service].memory + (Math.random() - 0.5) * 15
        )
      );
    });
  }

  addActionToTimeline(action, type) {
    const timeline = document.getElementById("action-timeline");
    const item = document.createElement("div");
    item.className = "timeline-item";
    item.innerHTML = `
            <div class="timeline-marker ${type}"></div>
            <div class="timeline-content">
                <div class="timeline-title">${action}</div>
                <div class="timeline-time">${new Date().toLocaleTimeString()}</div>
            </div>
        `;
    timeline.insertBefore(item, timeline.firstChild);

    // Keep only last 10 items
    while (timeline.children.length > 10) {
      timeline.removeChild(timeline.lastChild);
    }
  }

  updateDashboard() {
    // Update metrics
    document.getElementById("episode-count").textContent = this.data.episodes;
    document.getElementById("avg-reward").textContent =
      this.data.metrics.avgReward.toFixed(1);
    document.getElementById("slo-violations").textContent =
      this.data.metrics.sloViolations;
    document.getElementById("energy-consumption").textContent =
      Math.round(this.data.metrics.energyConsumption) + "W";

    // Update service metrics
    Object.keys(this.data.services).forEach((service) => {
      const data = this.data.services[service];
      document.getElementById(`${service}-replicas`).textContent =
        data.replicas;
      document.getElementById(`${service}-cpu`).textContent =
        Math.round(data.cpu) + "%";
      document.getElementById(`${service}-memory`).textContent =
        Math.round(data.memory) + "%";
    });

    // Update charts
    this.updateCharts();
  }

  updateCharts() {
    // Learning curve
    if (this.data.rewards.length > 0) {
      const labels = Array.from(
        { length: this.data.rewards.length },
        (_, i) => i + 1
      );
      this.charts.learning.data.labels = labels;
      this.charts.learning.data.datasets[0].data = this.data.rewards;
      this.charts.learning.update("none");
    }

    // Reward distribution
    const positive = this.data.rewards.filter((r) => r > 0).length;
    const negative = this.data.rewards.filter((r) => r < 0).length;
    const neutral = this.data.rewards.filter((r) => r === 0).length;

    this.charts.reward.data.datasets[0].data = [positive, negative, neutral];
    this.charts.reward.update("none");

    // Service charts
    Object.keys(this.data.services).forEach((service) => {
      const chart = this.charts[service];
      const data = this.data.services[service];

      // Add new data point
      chart.data.labels.push(new Date().toLocaleTimeString());
      chart.data.datasets[0].data.push(data.cpu);
      chart.data.datasets[1].data.push(data.memory);

      // Keep only last 20 points
      if (chart.data.labels.length > 20) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
        chart.data.datasets[1].data.shift();
      }

      chart.update("none");
    });
  }

  startTraining() {
    this.isTraining = true;
    document.getElementById("start-training").disabled = true;
    document.getElementById("pause-training").disabled = false;

    // Reset data
    this.data.episodes = 0;
    this.data.rewards = [];
    this.data.actions = [];

    // Add to timeline
    this.addActionToTimeline("Training started", "success");

    console.log("Training started");
  }

  pauseTraining() {
    this.isTraining = false;
    document.getElementById("start-training").disabled = false;
    document.getElementById("pause-training").disabled = true;

    this.addActionToTimeline("Training paused", "warning");

    console.log("Training paused");
  }

  resetTraining() {
    this.isTraining = false;
    document.getElementById("start-training").disabled = false;
    document.getElementById("pause-training").disabled = true;

    // Reset all data
    this.data = {
      episodes: 0,
      rewards: [],
      actions: [],
      services: {
        frontend: { replicas: 1, cpu: 45, memory: 67, latency: 120 },
        backend: { replicas: 1, cpu: 32, memory: 54, latency: 95 },
        database: { replicas: 1, cpu: 78, memory: 89, latency: 200 },
        cache: { replicas: 1, cpu: 23, memory: 34, latency: 15 },
      },
      metrics: {
        avgReward: 0,
        sloViolations: 0,
        energyConsumption: 0,
        totalCost: 0,
      },
    };

    // Clear timeline
    document.getElementById("action-timeline").innerHTML = `
            <div class="timeline-item">
                <div class="timeline-marker success"></div>
                <div class="timeline-content">
                    <div class="timeline-title">System Reset</div>
                    <div class="timeline-time">${new Date().toLocaleTimeString()}</div>
                </div>
            </div>
        `;

    // Reset charts
    Object.values(this.charts).forEach((chart) => {
      if (chart.data.labels) {
        chart.data.labels = [];
        chart.data.datasets.forEach((dataset) => {
          dataset.data = [];
        });
        chart.update();
      }
    });

    this.updateDashboard();
    this.addActionToTimeline("System reset completed", "info");

    console.log("Training reset");
  }

  updateTrainingSpeed(speed) {
    console.log(`Training speed updated to ${speed}x`);
  }

  updateEpsilon(epsilon) {
    console.log(`Epsilon updated to ${epsilon}`);
  }

  updateTimeRange(period) {
    console.log(`Time range updated to ${period}`);
  }
}

// Initialize dashboard when DOM is loaded
document.addEventListener("DOMContentLoaded", () => {
  window.dashboard = new DynoRLDashboard();

  // Add some initial demo data
  setTimeout(() => {
    window.dashboard.startTraining();
  }, 1000);
});

// Add some visual effects
document.addEventListener("DOMContentLoaded", () => {
  // Add loading animation to cards
  const cards = document.querySelectorAll(".card");
  cards.forEach((card, index) => {
    card.style.animationDelay = `${index * 0.1}s`;
  });

  // Add hover effects to service cards
  const serviceCards = document.querySelectorAll(".service-card");
  serviceCards.forEach((card) => {
    card.addEventListener("mouseenter", () => {
      card.style.transform = "translateY(-2px)";
      card.style.boxShadow = "0 10px 25px rgba(0, 0, 0, 0.2)";
    });

    card.addEventListener("mouseleave", () => {
      card.style.transform = "translateY(0)";
      card.style.boxShadow = "none";
    });
  });
});


