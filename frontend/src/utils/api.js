import axios from "axios";

const BASE = import.meta.env.VITE_API_URL || "";
const api  = axios.create({ baseURL: BASE, timeout: 120_000 });

// ── Detection ──────────────────────────────────────────────────────────
export const detectImage = (file, onProgress) => {
  const fd = new FormData();
  fd.append("image", file);
  console.log("[ANPR] Uploading image:", file.name, file.size, "bytes");
  return api.post("/api/detect", fd, {
    timeout: 120_000,
    onUploadProgress: onProgress,
  }).then(res => {
    console.log("[ANPR] Detection result:", res.data);
    return res;
  }).catch(err => {
    console.error("[ANPR] Detection failed:", err.response?.status, err.response?.data || err.message);
    throw err;
  });
};

export const fetchDetections = (params = {})  => api.get("/api/detections",          { params });
export const fetchDetection  = (id)            => api.get(`/api/detections/${id}`);
export const fetchPlateHistory = (plate)       => api.get(`/api/plate-history/${plate}`);

// ── Stats & Analytics ──────────────────────────────────────────────────
export const fetchStats     = ()             => api.get("/api/stats");
export const fetchAnalytics = ()             => api.get("/api/analytics");
export const fetchTrends    = (days = 7)     => api.get("/api/stats/trends", { params: { days } });

// ── Alerts ─────────────────────────────────────────────────────────────
export const fetchAlerts      = ()    => api.get("/api/alerts");
export const resolveAlert     = (id)  => api.post(`/api/alerts/${id}/resolve`);
export const resolveAllAlerts = ()    => api.post("/api/alerts/resolve-all");

// ── Challan ────────────────────────────────────────────────────────────
export const generateChallan = (id) => api.post(`/api/challan/${id}`);

// ── Vehicle Registry ───────────────────────────────────────────────────
export const lookupVehicle  = (plate)          => api.get(`/api/vehicles/${plate}`);
export const fetchVehicles  = (params = {})    => api.get("/api/vehicles", { params });

// ── Cameras ────────────────────────────────────────────────────────────
export const fetchCameras         = ()                        => api.get("/api/cameras");
export const fetchCamera          = (id)                      => api.get(`/api/cameras/${id}`);
export const updateCameraStatus   = (id, status)              => api.patch(`/api/cameras/${id}/status`, null, { params: { status } });

// ── Watchlist ──────────────────────────────────────────────────────────
export const fetchWatchlist = ()              => api.get("/api/watchlist");
export const addToWatchlist = (plate, reason, category, priority, notes) =>
  api.post("/api/watchlist", null, { params: { plate, reason, category, priority, notes } });
export const removeFromWatchlist = (id)       => api.delete(`/api/watchlist/${id}`);

// ── Reference data ─────────────────────────────────────────────────────
export const fetchStolen      = ()   => api.get("/api/stolen");
export const fetchViolCatalog = ()   => api.get("/api/violations-catalog");
export const fetchUsers       = ()   => api.get("/api/users");

// ── Export ─────────────────────────────────────────────────────────────
export const exportCSV  = (status) => api.get("/api/export/csv",  { params: { status }, responseType: "blob" });
export const exportJSON = (status) => api.get("/api/export/json", { params: { status }, responseType: "blob" });

export default api;
