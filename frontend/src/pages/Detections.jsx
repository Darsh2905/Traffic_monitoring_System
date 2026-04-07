import { useEffect, useState, useCallback } from "react";
import { motion } from "framer-motion";
import { RefreshCw, Search, Download, Upload } from "lucide-react";
import DetectionTable from "../components/DetectionTable";
import UploadZone     from "../components/UploadZone";
import useWebSocket   from "../hooks/useWebSocket";
import { useToast }   from "../hooks/useToast";
import { fetchDetections, exportCSV } from "../utils/api";

const STATUS_OPTS = ["all","stolen","watchlist","major","minor","clear","resolved"];
const PAGE = 50;

let cachedDetections = [];
let cachedTotal = 0;
let isFirstLoadDet = true;

export default function Detections() {
  const { addToast } = useToast();
  const [detections, setDetections] = useState(cachedDetections);
  const [filter,  setFilter]   = useState("all");
  const [search,  setSearch]   = useState("");
  const [loading, setLoading]  = useState(isFirstLoadDet);
  const [page,    setPage]     = useState(0);
  const [total,   setTotal]    = useState(cachedTotal);
  const [showUpload, setShowUpload] = useState(false);

  const load = useCallback(async () => {
    try {
      const params = { skip: page * PAGE, limit: PAGE };
      if (filter !== "all") params.status = filter;
      if (search) params.search = search;
      const res = await fetchDetections(params);
      
      cachedDetections = res.data;
      cachedTotal = res.data.length;
      isFirstLoadDet = false;
      
      setDetections(res.data);
      setTotal(res.data.length);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  }, [filter, page, search]);

  useEffect(() => { load(); }, [load]);

  // Reset to page 0 when filter/search changes
  useEffect(() => { setPage(0); }, [filter, search]);

  useWebSocket(useCallback((msg) => {
    if (msg.type === "detection" && page === 0) load();
  }, [load, page]));

  const handleExport = async () => {
    try {
      const res = await exportCSV(filter !== "all" ? filter : undefined);
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url; a.download = "anpr_detections.csv"; a.click();
      URL.revokeObjectURL(url);
    } catch { /* ignore */ }
  };

  const handleUploadResult = (data) => {
    load();
    setShowUpload(false);
    if (data?.results?.length > 0) {
      const r = data.results[0];
      addToast({
        type: r.is_stolen ? "error" : r.status === "major" ? "warning" : "success",
        title: `Detected: ${r.plate}`,
        message: `${r.vehicle_type} · OCR ${(r.ocr_conf*100).toFixed(0)}% · ${data.processing_time_ms}ms`,
      });
    } else {
      addToast({ type: "warning", title: "No Plates Found", message: "Try a clearer image." });
    }
  };

  return (
    <motion.div initial={{ opacity:0 }} animate={{ opacity:1 }} transition={{ duration:0.3 }}>
      <div className="page-header">
        <div>
          <h1>Detection Feed</h1>
          <p>Full detection log — 10-stage pipeline · Vehicle registry lookup · Real-time</p>
        </div>
        <div className="page-header-actions">
          <button className="btn btn-outline btn-sm" onClick={handleExport}>
            <Download size={13} /> Export CSV
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowUpload(s=>!s)}>
            <Upload size={13} /> Scan Image
          </button>
        </div>
      </div>

      {/* Upload panel */}
      {showUpload && (
        <motion.div
          initial={{ opacity:0, height:0 }} animate={{ opacity:1, height:"auto" }}
          exit={{ opacity:0, height:0 }}
          className="card card-pad mb-24"
        >
          <UploadZone compact onResult={handleUploadResult} />
        </motion.div>
      )}

      {/* Filter + search bar */}
      <div className="card mb-20" style={{ padding:0, overflow:"hidden" }}>
        <div className="filter-bar">
          {STATUS_OPTS.map((s) => (
            <button key={s}
              className={`filter-btn ${filter === s ? "active" : ""}`}
              onClick={() => setFilter(s)}>
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
          <div style={{ flex:1 }} />
          <div className="search-bar" style={{ maxWidth:280, height:32 }}>
            <Search size={13} />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search plate, vehicle type…"
            />
          </div>
          <button className="btn btn-ghost btn-sm" onClick={load}>
            <RefreshCw size={13} className={loading ? "spin" : ""} />
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0 }}>
        <div className="flex justify-between items-center" style={{ padding:"16px 20px", borderBottom:"1px solid var(--border)" }}>
          <div className="card-title">
            Detections
            <span className="mono txt-dim" style={{ fontSize:11, marginLeft:8 }}>
              ({detections.length} results)
            </span>
          </div>
          <div className="flex gap-8 items-center">
            {loading && <RefreshCw size={13} className="spin txt-dim" />}
          </div>
        </div>

        <DetectionTable detections={detections} />

        {/* Pagination */}
        <div className="flex justify-between items-center"
          style={{ padding:"12px 16px", borderTop:"1px solid var(--border)" }}>
          <button className="btn btn-outline btn-sm" disabled={page===0}
            onClick={() => setPage(p=>p-1)}>
            ← Previous
          </button>
          <span className="txt-dim mono fs-11">Page {page+1}</span>
          <button className="btn btn-outline btn-sm"
            disabled={detections.length < PAGE}
            onClick={() => setPage(p=>p+1)}>
            Next →
          </button>
        </div>
      </div>
    </motion.div>
  );
}
