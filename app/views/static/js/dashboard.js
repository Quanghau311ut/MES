let statusChart, compareChart, tempSpeedChart, prodStartChart;

function createCharts() {
  statusChart = new Chart(document.getElementById("statusChart"), {
    type: "doughnut",
    data: {
      labels: ["Bật (Chạy)", "Tắt / Dừng"],
      datasets: [{ data: [0, 0], backgroundColor: ["#16a34a", "#dc2626"] }]
    }
  });

  compareChart = new Chart(document.getElementById("compareChart"), {
    type: "bar",
    data: {
      labels: [],
      datasets: [
        { label: "Sản lượng", data: [], backgroundColor: "#2563eb", yAxisID: "y" },
        { label: "Thời gian chạy (giờ)", data: [], backgroundColor: "#f59e0b", yAxisID: "y1" }
      ]
    },
    options: {
      scales: {
        y: { type: "linear", position: "left" },
        y1: { type: "linear", position: "right", grid: { drawOnChartArea: false } }
      }
    }
  });

  tempSpeedChart = new Chart(document.getElementById("tempSpeedChart"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Nhiệt độ (°C)", data: [], borderColor: "#dc2626", tension: 0.25, yAxisID: "y" },
        { label: "Tốc độ (RPM)", data: [], borderColor: "#0284c7", tension: 0.25, yAxisID: "y1" }
      ]
    },
    options: {
      scales: {
        y: { type: "linear", position: "left" },
        y1: { type: "linear", position: "right", grid: { drawOnChartArea: false } }
      }
    }
  });

  prodStartChart = new Chart(document.getElementById("prodStartChart"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Sản lượng", data: [], borderColor: "#16a34a", tension: 0.25, yAxisID: "y" },
        { label: "Số lần bật/tắt", data: [], borderColor: "#7c3aed", tension: 0.25, yAxisID: "y1" }
      ]
    },
    options: {
      scales: {
        y: { type: "linear", position: "left" },
        y1: { type: "linear", position: "right", grid: { drawOnChartArea: false } }
      }
    }
  });
}

async function refreshDashboard() {
  const select = document.getElementById("machineFilter");
  const selected = select.value;
  const query = selected ? `?machine_id=${encodeURIComponent(selected)}` : "";
  const resp = await fetch(`/api/dashboard-data${query}`);
  if (!resp.ok) return;
  const data = await resp.json();

  document.getElementById("kpiTotal").textContent = data.summary.total_machines;
  document.getElementById("kpiOnline").textContent = data.summary.online_machines;
  document.getElementById("kpiRunning").textContent = data.summary.running_machines;
  document.getElementById("kpiProducts").textContent = data.summary.total_products;

  const machines = data.machines || [];
  select.innerHTML = "";
  machines.forEach(m => {
    const opt = document.createElement("option");
    opt.value = m.machine_id;
    opt.textContent = `${m.machine_id} (${m.status === 1 ? "BẬT" : "TẮT"})`;
    if (m.machine_id === data.selected_machine) opt.selected = true;
    select.appendChild(opt);
  });

  const running = data.summary.running_machines;
  const stopped = Math.max(0, data.summary.total_machines - running);
  statusChart.data.datasets[0].data = [running, stopped];
  statusChart.update();

  compareChart.data.labels = machines.map(m => m.machine_id);
  compareChart.data.datasets[0].data = machines.map(m => m.product_count);
  compareChart.data.datasets[1].data = machines.map(m => m.runtime_hours);
  compareChart.update();

  const records = data.records || [];
  tempSpeedChart.data.labels = records.map(r => r.timestamp);
  tempSpeedChart.data.datasets[0].data = records.map(r => r.temperature);
  tempSpeedChart.data.datasets[1].data = records.map(r => r.speed_rpm);
  tempSpeedChart.update();

  prodStartChart.data.labels = records.map(r => r.timestamp);
  prodStartChart.data.datasets[0].data = records.map(r => r.product_count);
  prodStartChart.data.datasets[1].data = records.map(r => r.start_count);
  prodStartChart.update();

  document.getElementById("machineRows").innerHTML = machines.map(m => `
    <tr>
      <td><strong>${m.machine_id}</strong> (${m.machine_name})</td>
      <td class="${m.status === 1 ? "on" : "off"}">${m.status === 1 ? "BẬT" : "TẮT"}</td>
      <td>${m.start_count}</td>
      <td>${m.runtime_hours}</td>
      <td><strong>${m.product_count}</strong></td>
      <td>${m.temperature}</td>
      <td>${m.speed_rpm}</td>
      <td>${m.timestamp}</td>
    </tr>
  `).join("");
}

document.addEventListener("DOMContentLoaded", () => {
  createCharts();
  document.getElementById("machineFilter").addEventListener("change", refreshDashboard);
  refreshDashboard();
  setInterval(refreshDashboard, 5000);
});