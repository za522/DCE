const UAVAPE_TASK_KEY = "uavape-task-status";
const UAVAPE_ARTIFACT_VERSION = "plain-copy-4";

const taskData = [
  { id: "VAPE-042", location: "North Quad, Exhibition Road edge", zone: "Campus Courtyard", confidence: "0.87", priority: "High", hazard: "battery-containing vape litter", assigned: "Team A", status: "uncollected", updated: "10:42 today", lat: 51.49870, lng: -0.17486, evidence: "mpnjucyr-Screenshot-2026-05-27-at-05.11.26.png" },
  { id: "VAPE-041", location: "North Quad, Watts Way crossing", zone: "Campus Courtyard", confidence: "0.82", priority: "High", hazard: "battery-containing vape litter", assigned: "Team A", status: "uncollected", updated: "10:38 today", lat: 51.49852, lng: -0.17458, evidence: "mpnjucze-Screenshot-2026-05-27-at-05.08.12.png" },
  { id: "VAPE-040", location: "North Quad, Ayrton Road path", zone: "Campus Courtyard", confidence: "0.76", priority: "Medium", hazard: "possible battery litter", assigned: "Team A", status: "assigned", updated: "10:31 today", lat: 51.49873, lng: -0.17562, evidence: "mpnjucz0-Screenshot-2026-05-27-at-05.10.53.png" },
  { id: "VAPE-039", location: "Park Entrance, Queen's Gate kerb", zone: "Park Entrance", confidence: "0.91", priority: "High", hazard: "battery-containing vape litter", assigned: "Unassigned", status: "needs review", updated: "10:18 today", lat: 51.49814, lng: -0.17640, evidence: "mpnjucza-Screenshot-2026-05-27-at-05.09.55.png" },
  { id: "VAPE-038", location: "Park Entrance, Imperial College Road", zone: "Park Entrance", confidence: "0.88", priority: "High", hazard: "battery-containing vape litter", assigned: "Unassigned", status: "uncollected", updated: "10:06 today", lat: 51.49808, lng: -0.17588, evidence: "mpnjucyh-Screenshot-2026-05-27-at-05.13.19.png" },
  { id: "VAPE-037", location: "Sports Centre Path, Exhibition Road", zone: "Roadside Edge", confidence: "0.78", priority: "Medium", hazard: "possible battery litter", assigned: "Team B", status: "assigned", updated: "09:54 today", lat: 51.49910, lng: -0.17486, evidence: "mpnjucz0-Screenshot-2026-05-27-at-05.10.53.png" },
  { id: "VAPE-036", location: "Sports Centre Path, Watts Way", zone: "Roadside Edge", confidence: "0.74", priority: "Medium", hazard: "possible battery litter", assigned: "Team B", status: "assigned", updated: "09:47 today", lat: 51.49858, lng: -0.17422, evidence: "mpnjucyv-Screenshot-2026-05-27-at-05.11.08.png" },
  { id: "VAPE-035", location: "Sports Centre Path, Prince Consort Road", zone: "Roadside Edge", confidence: "0.81", priority: "High", hazard: "battery-containing vape litter", assigned: "Team B", status: "uncollected", updated: "09:39 today", lat: 51.49955, lng: -0.17472, evidence: "mpnjucyr-Screenshot-2026-05-27-at-05.11.26.png" },
  { id: "VAPE-034", location: "Library Steps, Imperial College Road", zone: "Campus Courtyard", confidence: "0.72", priority: "Medium", hazard: "possible battery litter", assigned: "Team C", status: "uncollected", updated: "09:31 today", lat: 51.49812, lng: -0.17542, evidence: "mpnjucze-Screenshot-2026-05-27-at-05.08.12.png" },
  { id: "VAPE-033", location: "Library Steps, Queen's Gate side", zone: "Campus Courtyard", confidence: "0.79", priority: "Medium", hazard: "possible battery litter", assigned: "Team C", status: "assigned", updated: "09:25 today", lat: 51.49803, lng: -0.17616, evidence: "mpnjucza-Screenshot-2026-05-27-at-05.09.55.png" },
  { id: "VAPE-032", location: "Bus Stop Verge, Prince Consort Road", zone: "Roadside Edge", confidence: "0.86", priority: "High", hazard: "battery-containing vape litter", assigned: "Team A", status: "verified", updated: "09:18 today", lat: 51.49954, lng: -0.17583, evidence: "mpnjucz0-Screenshot-2026-05-27-at-05.10.53.png" },
  { id: "VAPE-031", location: "Bus Stop Verge, Prince Consort Road", zone: "Roadside Edge", confidence: "0.84", priority: "High", hazard: "battery-containing vape litter", assigned: "Team A", status: "collected", updated: "09:12 today", lat: 51.49951, lng: -0.17622, evidence: "mpnjucze-Screenshot-2026-05-27-at-05.08.12.png" },
  { id: "VAPE-030", location: "Bus Stop Verge, Exhibition Road junction", zone: "Roadside Edge", confidence: "0.77", priority: "Medium", hazard: "possible battery litter", assigned: "Team A", status: "collected", updated: "09:04 today", lat: 51.49936, lng: -0.17485, evidence: "mpnjucyh-Screenshot-2026-05-27-at-05.13.19.png" },
  { id: "VAPE-029", location: "Park Entrance, Queen's Gate crossing", zone: "Park Entrance", confidence: "0.83", priority: "High", hazard: "battery-containing vape litter", assigned: "Unassigned", status: "uncollected", updated: "08:56 today", lat: 51.49800, lng: -0.17648, evidence: "mpnjucyr-Screenshot-2026-05-27-at-05.11.26.png" },
  { id: "VAPE-028", location: "Library Steps, service path", zone: "Campus Courtyard", confidence: "0.69", priority: "Review", hazard: "uncertain object", assigned: "Team C", status: "not found", updated: "08:43 today", lat: 51.49810, lng: -0.17516, evidence: "mpnjucyv-Screenshot-2026-05-27-at-05.11.08.png" },
  { id: "VAPE-027", location: "Campus Courtyard, Prince Consort Road", zone: "Campus Courtyard", confidence: "0.75", priority: "Medium", hazard: "possible battery litter", assigned: "Team C", status: "uncollected", updated: "08:36 today", lat: 51.49952, lng: -0.17528, evidence: "mpnjucza-Screenshot-2026-05-27-at-05.09.55.png" },
  { id: "VAPE-026", location: "Park Entrance, lower path", zone: "Park Entrance", confidence: "0.71", priority: "Review", hazard: "uncertain object", assigned: "Unassigned", status: "needs review", updated: "08:22 today", lat: 51.49795, lng: -0.17572, evidence: "mpnjucyh-Screenshot-2026-05-27-at-05.13.19.png" },
  { id: "VAPE-025", location: "Sports Centre Path, Prince Consort Road", zone: "Roadside Edge", confidence: "0.80", priority: "Medium", hazard: "possible battery litter", assigned: "Team B", status: "uncollected", updated: "08:13 today", lat: 51.49957, lng: -0.17435, evidence: "mpnjucze-Screenshot-2026-05-27-at-05.08.12.png" }
];

const cleanupCorridors = [
  [[51.49946, -0.17588], [51.49923, -0.17545], [51.49903, -0.17508], [51.49878, -0.17480], [51.49855, -0.17455]],
  [[51.49920, -0.17583], [51.49892, -0.17538], [51.49862, -0.17505], [51.49835, -0.17478]],
  [[51.49848, -0.17602], [51.49826, -0.17624], [51.49805, -0.17644], [51.49782, -0.17662]]
];

function readStatuses() {
  try { return JSON.parse(localStorage.getItem(UAVAPE_TASK_KEY) || "{}"); } catch (_) { return {}; }
}

function writeStatus(id, status) {
  const statuses = readStatuses();
  statuses[id] = status;
  localStorage.setItem(UAVAPE_TASK_KEY, JSON.stringify(statuses));
  document.dispatchEvent(new CustomEvent("uavape:status", { detail: { id, status } }));
}

function statusClass(status) {
  if (status === "collected" || status === "verified") return "s-good";
  if (status === "needs review" || status === "not found") return "s-review";
  if (status === "assigned") return "s-warn";
  return "s-neutral";
}

function renderStatusPills(root = document) {
  const statuses = readStatuses();
  root.querySelectorAll("[data-task-status]").forEach((el) => {
    const id = el.dataset.taskStatus;
    const base = el.dataset.defaultStatus || "uncollected";
    const status = statuses[id] || base;
    el.className = `status ${statusClass(status)}`;
    el.textContent = status;
  });
}

function assetPath(file) {
  return location.pathname.includes("/screens/") ? `../${file}` : file;
}

function taskById(id) {
  return taskData.find((task) => task.id === id) || taskData[0];
}

function versionedHref(rawHref) {
  if (!rawHref || rawHref.startsWith("http") || rawHref.startsWith("#")) return rawHref;
  try {
    const url = new URL(rawHref, window.location.href);
    url.searchParams.set("v", UAVAPE_ARTIFACT_VERSION);
    const file = url.pathname.split("/").pop();
    if (rawHref.startsWith("../")) return `../${file}${url.search}${url.hash}`;
    if (rawHref.startsWith("screens/")) return `screens/${file}${url.search}${url.hash}`;
    return `${file}${url.search}${url.hash}`;
  } catch (_) {
    return rawHref;
  }
}

function mapColor(task) {
  if (task.status === "collected" || task.status === "verified") return "oklch(56% 0.13 149)";
  if (task.status === "assigned") return "oklch(48% 0.16 286)";
  if (task.status === "needs review" || task.status === "not found") return "oklch(61% 0.17 334)";
  if (task.priority === "High") return "oklch(60% 0.18 32)";
  return "oklch(62% 0.13 166)";
}

function markerIcon(task, selectedId) {
  const color = mapColor(task);
  const selectedClass = task.id === selectedId ? " selected" : "";
  return L.divIcon({
    className: "uavape-marker-host",
    html: `<div class="uavape-marker${selectedClass}" style="--marker-color:${color};--marker-halo:color-mix(in oklch, ${color} 18%, transparent);--marker-glow:color-mix(in oklch, ${color} 34%, transparent)"></div>`,
    iconSize: [10, 10],
    iconAnchor: [5, 5]
  });
}

function updateSelectedDetection(task) {
  const statuses = readStatuses();
  const status = statuses[task.id] || task.status;
  const panel = document.querySelector("[data-selected-detection]");
  if (panel) panel.dataset.selectedDetection = task.id;
  document.querySelectorAll("[data-selected-id]").forEach((el) => { el.textContent = task.id; });
  document.querySelectorAll("[data-selected-location]").forEach((el) => { el.textContent = task.location; });
  document.querySelectorAll("[data-selected-confidence]").forEach((el) => { el.textContent = task.confidence; });
  document.querySelectorAll("[data-selected-updated]").forEach((el) => { el.textContent = task.updated; });
  document.querySelectorAll("[data-selected-model]").forEach((el) => { el.textContent = "YOLO11n-v0.1"; });
  document.querySelectorAll("[data-selected-hazard]").forEach((el) => { el.textContent = task.hazard; });
  document.querySelectorAll("[data-selected-modal-title]").forEach((el) => { el.textContent = `Evidence detail · ${task.id}`; });
  document.querySelectorAll("[data-selected-evidence]").forEach((el) => {
    el.src = assetPath(task.evidence);
    el.alt = `Selected ML detection crop for ${task.id}`;
  });
  document.querySelectorAll("[data-task-status]").forEach((el) => {
    if (el.closest("[data-selected-detection]")) {
      el.dataset.taskStatus = task.id;
      el.dataset.defaultStatus = status;
    }
  });
  document.querySelectorAll("[data-set-status]").forEach((el) => {
    if (el.closest("[data-selected-detection]")) el.dataset.taskId = task.id;
  });
  renderStatusPills();
}

function addOperationalZones() {
  // Intentionally blank. The stakeholder prototype should show real map context,
  // detection dots, and soft hotspots only, without artificial polygon zones.
}

function initUavapeMap(container) {
  if (!window.L || !container) return;
  const mode = container.dataset.uavapeMap || "detection";
  const start = [51.49872, -0.17520];
  const map = L.map(container, {
    zoomControl: false,
    attributionControl: true,
    minZoom: 15,
    maxZoom: 20,
    scrollWheelZoom: true
  }).setView(start, mode === "overview" ? 16 : 17);

  L.control.zoom({ position: "topright" }).addTo(map);
  L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
    maxZoom: 20,
    attribution: "&copy; OpenStreetMap &copy; CARTO"
  }).addTo(map);
  addOperationalZones(map);

  let selectedId = "VAPE-042";
  let heatLayer = null;
  let heatVisible = mode === "heatmap";
  const markers = new Map();

  function renderMarkers() {
    taskData.forEach((task) => {
      if (!markers.has(task.id)) {
        const marker = L.marker([task.lat, task.lng], { icon: markerIcon(task, selectedId), keyboard: true }).addTo(map);
        marker.on("click", () => {
          selectedId = task.id;
          updateSelectedDetection(task);
          renderMarkers();
          if (mode !== "overview") map.flyTo([task.lat, task.lng], Math.max(map.getZoom(), 18), { duration: 0.45 });
        });
        markers.set(task.id, marker);
      }
      markers.get(task.id)
        .setIcon(markerIcon(task, selectedId))
        .bindPopup(`<strong>${task.id}</strong><br>${task.location}<br>Confidence ${task.confidence}<br>Status ${(readStatuses()[task.id] || task.status)}`);
    });
  }

  function setHeat(show) {
    heatVisible = show;
    if (heatLayer) {
      map.removeLayer(heatLayer);
      heatLayer = null;
    }
    if (show && L.heatLayer) {
      heatLayer = L.heatLayer(taskData.map((task) => [task.lat, task.lng, Number(task.confidence)]), {
        radius: 22,
        blur: 28,
        maxZoom: 18,
        gradient: {
          0.25: "rgba(156, 227, 125, 0.58)",
          0.55: "rgba(242, 184, 75, 0.66)",
          0.85: "rgba(233, 93, 63, 0.72)"
        }
      }).addTo(map);
    }
    document.querySelectorAll("[data-heat-toggle]").forEach((button) => {
      if (!button.closest(".map-card")) return;
      button.classList.toggle("active", show);
      button.textContent = "Hotspots";
    });
    document.querySelectorAll("[data-dots-toggle]").forEach((button) => {
      if (!button.closest(".map-card")) return;
      button.classList.toggle("active", !show);
    });
  }

  renderMarkers();
  setHeat(heatVisible);
  updateSelectedDetection(taskById(selectedId));

  document.querySelectorAll("[data-heat-toggle]").forEach((button) => {
    if (!button.closest(".map-card")) return;
    button.addEventListener("click", () => setHeat(!heatVisible));
  });
  document.querySelectorAll("[data-dots-toggle]").forEach((button) => {
    if (!button.closest(".map-card")) return;
    button.addEventListener("click", () => setHeat(false));
  });
  document.querySelectorAll("[data-map-focus]").forEach((button) => {
    if (!button.closest(".map-card")) return;
    button.addEventListener("click", () => {
      const task = taskById(selectedId);
      map.flyTo([task.lat, task.lng], 18, { duration: 0.55 });
    });
  });

  if (mode === "overview") {
    map.dragging.disable();
    map.scrollWheelZoom.disable();
    map.doubleClickZoom.disable();
  }
  window.setTimeout(() => map.invalidateSize(), 80);
}

function initLeafletMaps() {
  document.querySelectorAll("[data-uavape-map]").forEach(initUavapeMap);
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add("open");
}

function closeModal(el) {
  const modal = el.closest(".modal-backdrop");
  if (modal) modal.classList.remove("open");
}

function initSharedInteractions() {
  document.querySelectorAll('a[href$=".html"], a[href*=".html#"], a[href*=".html?"]').forEach((link) => {
    const rawHref = link.getAttribute("href");
    const nextHref = versionedHref(rawHref);
    if (nextHref) link.setAttribute("href", nextHref);
  });
  document.querySelectorAll("[data-href]").forEach((el) => {
    el.dataset.href = versionedHref(el.dataset.href);
  });
  renderStatusPills();
  document.querySelectorAll(".chip").forEach((chip) => {
    if (chip.tagName === "A") return;
    chip.addEventListener("click", () => {
      chip.classList.toggle("active");
    });
  });
  document.querySelectorAll(".btn").forEach((button) => {
    button.addEventListener("pointerdown", () => button.classList.add("pressed"));
    button.addEventListener("pointerup", () => button.classList.remove("pressed"));
    button.addEventListener("pointerleave", () => button.classList.remove("pressed"));
  });
  document.querySelectorAll("[data-open-modal]").forEach((el) => {
    el.addEventListener("click", () => openModal(el.dataset.openModal));
  });
  document.querySelectorAll("[data-close-modal]").forEach((el) => {
    el.addEventListener("click", () => closeModal(el));
  });
  document.querySelectorAll("[data-set-status]").forEach((el) => {
    el.addEventListener("click", () => {
      writeStatus(el.dataset.taskId || "VAPE-042", el.dataset.setStatus);
      const target = document.querySelector(el.dataset.confirmTarget || "#confirmation");
      if (target) {
        target.textContent = `Status updated to ${el.dataset.setStatus}. Manager queue will reflect this change.`;
        target.classList.add("show");
      }
      renderStatusPills();
      if (el.dataset.href) window.setTimeout(() => { window.location.href = versionedHref(el.dataset.href); }, 220);
    });
  });
  document.querySelectorAll(".dot").forEach((dot) => {
    dot.addEventListener("click", () => {
      document.querySelectorAll(".dot").forEach((d) => d.classList.remove("selected"));
      dot.classList.add("selected");
      const panel = document.querySelector("[data-selected-detection]");
      if (panel) panel.dataset.selectedDetection = dot.dataset.id || "VAPE-042";
      document.querySelectorAll("[data-selected-evidence]").forEach((selectedEvidence) => {
        if (dot.dataset.evidence) {
          selectedEvidence.src = dot.dataset.evidence;
          selectedEvidence.alt = `Selected ML detection crop for ${dot.dataset.id || "detection"}`;
        }
      });
      if (dot.dataset.openModal) openModal(dot.dataset.openModal);
    });
  });
  initLeafletMaps();
  document.addEventListener("uavape:status", () => renderStatusPills());
}

document.addEventListener("DOMContentLoaded", initSharedInteractions);
