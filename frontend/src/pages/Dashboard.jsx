import { useEffect, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ScanLine, AlertTriangle, ShieldAlert, CheckCircle,
  Activity, Shield, Camera,
} from "lucide-react";
import {
  PieChart, Pie, Cell, AreaChart, Area,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

import MetricCard   from "../components/MetricCard";
import UploadZone   from "../components/UploadZone";
import DetectionModal from "../components/DetectionModal";
import useWebSocket from "../hooks/useWebSocket";
import { useToast }  from "../hooks/useToast";
import { fetchStats, fetchDetections, fetchAnalytics } from "../utils/api";

const COLORS   = ["#7C3AED","#06B6D4","#10B981","#F43F5E","#F59E0B","#EC4899","#3B82F6"];
const PIE_CLRS = { Car:"#06B6D4", Motorcycle:"#7C3AED", Bus:"#F59E0B", Truck:"#F43F5E", Unknown:"#4A5D7A" };

const fmt = (n) =>
  n >= 1_000_000 ? `${(n/1_000_000).toFixed(1)}M`
  : n >= 1_000   ? `${(n/1_000).toFixed(1)}K`
  : String(n);

function CustomTip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="custom-tooltip">
      <div className="custom-tooltip-label">{label}</div>
      {payload.map((p, i) => (
        <div key={i} className="custom-tooltip-item">
          <span style={{ width:8, height:8, borderRadius:2, background:p.color||"var(--purple)", display:"inline-block" }} />
          {p.name}: <strong>{p.value}</strong>
        </div>
      ))}
    </div>
  );
}

const EMPTY_STATS = {
  total_detections:0, total_stolen:0, total_violations:0, total_cleared:0,
  total_fines:0, alert_queue_size:0, unique_plates:0, avg_ocr_confidence:0,
  total_watchlisted:0, cameras_online:0,
};

let cachedStats = EMPTY_STATS;
let cachedRecent = [];
let cachedAnalytic = null;
let isFirstLoad = true;

export default function Dashboard() {
  const { addToast } = useToast();
  const [stats,    setStats]    = useState(cachedStats);
  const [recent,   setRecent]   = useState(cachedRecent);
  const [analytic, setAnalytic] = useState(cachedAnalytic);
  const [loading,  setLoading]  = useState(isFirstLoad);
  const [uploadResult, setUploadResult] = useState(null);
  const [selected, setSelected] = useState(null);

  const load = useCallback(async () => {
    try {
      const [s, d, a] = await Promise.all([
        fetchStats(), fetchDetections({ limit: 10 }), fetchAnalytics(),
      ]);
      cachedStats = s.data;
      cachedRecent = d.data;
      cachedAnalytic = a.data;
      isFirstLoad = false;
      
      setStats(s.data);
      setRecent(d.data);
      setAnalytic(a.data);
    } catch { /* backend offline */ }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { 
      load(); 
      const interval = setInterval(load, 15000);
      return () => clearInterval(interval);
  }, [load]);

  useWebSocket(useCallback((msg) => {
    if (msg.type === "detection") {
      load();
      if (msg.data?.status === "stolen") {
        addToast({ type:"error",   title:"🚨 Stolen Vehicle", message:`Plate ${msg.data.plate} detected!` });
      } else if (msg.data?.status === "major") {
        addToast({ type:"warning", title:"⚠ Major Violation", message:`${msg.data.plate} — ${msg.data.urgency}` });
      } else if (msg.data?.is_watchlisted) {
        addToast({ type:"warning", title:"👁 Watchlist Hit",   message:`${msg.data.plate} detected` });
      } else {
        addToast({ type:"info",    title:"New Detection",      message:`Plate ${msg.data.plate}` });
      }
    }
  }, [load, addToast]));

  const handleUpload = (data) => {
    setUploadResult(data);
    load();
    if (data?.results?.length > 0) {
      const r = data.results[0];
      addToast({
        type: r.is_stolen ? "error" : r.status === "major" ? "warning" : "success",
        title: `Plate Detected: ${r.plate}`,
        message: `${r.vehicle_type} · OCR ${(r.ocr_conf*100).toFixed(0)}% · ${data.processing_time_ms}ms`,
      });
    } else {
      addToast({ type: "warning", title: "No Plates Found", message: "Try a clearer image with a visible license plate." });
    }
  };

  const timeline    = analytic?.timeline || [];
  const violBreak   = (analytic?.violation_breakdown || []).slice(0, 6);
  const vehBreak    = analytic?.vehicle_breakdown || [];

  const timelineData = Array.from({ length: 24 }, (_, h) => {
    const hr  = `${String(h).padStart(2,"0")}:00`;
    const row = timeline.find((t) => t.hour === hr);
    return { hour: hr, count: row?.count || 0 };
  });

  const containerVariants = {
    hidden: {},
    show: { transition: { staggerChildren: 0.07 } },
  };
  const itemVariants = {
    hidden: { opacity: 0, y: 16 },
    show:   { opacity: 1, y: 0,  transition: { duration: 0.4 } },
  };

  return (
    <motion.div variants={containerVariants} initial="hidden" animate="show">
      {/* ── Page title ───────────────────────────────────────── */}
      <motion.div variants={itemVariants} className="page-header">
        <div>
          <h1>Command Dashboard</h1>
          <p>Real-time ANPR monitoring · Ensemble OCR · Intelligent priority queue</p>
        </div>
        <div className="page-header-actions">
          <span className="badge badge-live">● LIVE</span>
          {stats.cameras_online > 0 && (
            <span className="badge badge-online">
              <Camera size={10} /> {stats.cameras_online} online
            </span>
          )}
        </div>
      </motion.div>

      {/* ── KPI row ──────────────────────────────────────────── */}
      <motion.div variants={itemVariants} className="metric-grid cols-6 mb-24">
        <MetricCard label="Total Scans" value={fmt(stats.total_detections)}
          sub={`${stats.unique_plates} unique plates`}
          icon={<ScanLine size={20} style={{ color:"var(--cyan)" }} />}
          iconBg="rgba(6,182,212,0.12)" accent="var(--cyan)" />
        <MetricCard label="Stolen Alerts" value={stats.total_stolen}
          sub="O(1) hash lookup"
          icon={<ShieldAlert size={20} style={{ color:"var(--red)" }} />}
          iconBg="rgba(244,63,94,0.12)" accent="var(--red)" />
        <MetricCard label="Violations" value={stats.total_violations}
          sub={`₹${fmt(stats.total_fines)} levied`}
          icon={<AlertTriangle size={20} style={{ color:"var(--orange)" }} />}
          iconBg="rgba(245,158,11,0.12)" accent="var(--orange)" />
        <MetricCard label="Cleared" value={stats.total_cleared}
          sub={stats.total_detections ? `${((stats.total_cleared/stats.total_detections)*100).toFixed(0)}% clear rate` : "—"}
          icon={<CheckCircle size={20} style={{ color:"var(--green)" }} />}
          iconBg="rgba(16,185,129,0.12)" accent="var(--green)" />
        <MetricCard label="Alert Queue" value={stats.alert_queue_size}
          sub="Priority-ordered"
          icon={<Activity size={20} style={{ color:"var(--purple)" }} />}
          iconBg="rgba(124,58,237,0.12)" accent="var(--purple)" />
        <MetricCard label="Watchlisted" value={stats.total_watchlisted}
          sub="Active surveillance"
          icon={<Shield size={20} style={{ color:"var(--blue)" }} />}
          iconBg="rgba(59,130,246,0.12)" accent="var(--blue)" />
      </motion.div>

      {/* ── Hero row: banner + upload ─────────────────────────── */}
      <motion.div variants={itemVariants} className="grid-2 mb-24">
        {/* Stats banner */}
        <div className="card" style={{
          background: "linear-gradient(135deg, #0D1040 0%, #1A1060 40%, #2D1B6B 80%, #1A2037 100%)",
          border: "1px solid rgba(124,58,237,0.3)",
          padding: 24, minHeight: 160, position: "relative", overflow: "hidden",
        }}>
          <div style={{
            position:"absolute", top:-40, right:-40, width:200, height:200, borderRadius:"50%",
            background:"rgba(124,58,237,0.08)", pointerEvents:"none",
          }} />
          <div style={{ fontSize: 12, color: "rgba(255,255,255,0.5)", marginBottom: 4 }}>Welcome back, Officer</div>
          <div style={{ fontSize: 20, fontWeight: 800, color: "#fff", marginBottom: 16 }}>
            Traffic Intelligence Centre
          </div>
          <div style={{ display:"flex", gap:28, flexWrap:"wrap" }}>
            <div>
              <div className="mono fw-900" style={{ fontSize:24, color:"#fff" }}>
                ₹{fmt(stats.total_fines)}
              </div>
              <div style={{ fontSize:11, color:"rgba(255,255,255,0.45)" }}>Total Fines Levied</div>
              <div style={{ width:90, height:3, background:"rgba(255,255,255,0.1)", borderRadius:2, marginTop:8 }}>
                <div style={{ width:`${Math.min(100, stats.total_violations*4)}%`, height:"100%",
                              borderRadius:2, background:"linear-gradient(90deg,#10B981,#06B6D4)",
                              transition:"width 1s ease" }} />
              </div>
            </div>
            <div>
              <div className="mono fw-900" style={{ fontSize:24, color:"#F59E0B" }}>
                {(stats.avg_ocr_confidence*100).toFixed(1)}%
              </div>
              <div style={{ fontSize:11, color:"rgba(255,255,255,0.45)" }}>Avg OCR Accuracy</div>
              <div style={{ width:90, height:3, background:"rgba(255,255,255,0.1)", borderRadius:2, marginTop:8 }}>
                <div style={{ width:`${(stats.avg_ocr_confidence*100).toFixed(0)}%`, height:"100%",
                              borderRadius:2, background:"linear-gradient(90deg,#F59E0B,#EF4444)",
                              transition:"width 1s ease" }} />
              </div>
            </div>
          </div>
        </div>

        {/* Quick upload */}
        <div className="card card-pad">
          <div className="card-title mb-8" style={{ display:"flex", alignItems:"center", gap:8 }}>
            <ScanLine size={14} style={{ color:"var(--purple)" }} /> Quick Scan
          </div>
          <UploadZone compact onResult={handleUpload} />
        </div>
      </motion.div>

      {/* ── Charts row ───────────────────────────────────────── */}
      <motion.div variants={itemVariants} className="grid-2 mb-24">
        {/* Timeline */}
        <div className="card card-pad">
          <div className="flex justify-between items-center mb-16">
            <div>
              <div className="card-title">Detection Timeline</div>
              <div className="card-sub">Plates detected per hour today</div>
            </div>
            <span className="badge badge-live">LIVE</span>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={timelineData} margin={{ top:0, right:0, left:-22, bottom:0 }}>
              <defs>
                <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#7C3AED" stopOpacity={0.4} />
                  <stop offset="100%" stopColor="#7C3AED" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="hour" tick={{ fontSize:9, fill:"var(--txt-dim)" }} tickLine={false} axisLine={false} interval={3} />
              <YAxis tick={{ fontSize:9, fill:"var(--txt-dim)" }} tickLine={false} axisLine={false} />
              <Tooltip content={<CustomTip />} />
              <Area dataKey="count" name="Detections" stroke="#7C3AED" strokeWidth={2}
                fill="url(#areaGrad)" dot={false} activeDot={{ r:4, fill:"#7C3AED" }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Vehicle type donut */}
        <div className="card card-pad">
          <div className="card-title mb-16">Vehicle Distribution</div>
          <div style={{ display:"flex", gap:16, alignItems:"center" }}>
            <ResponsiveContainer width={140} height={140}>
              <PieChart>
                <Pie data={vehBreak.length ? vehBreak : [{ type:"None", count:1 }]}
                  dataKey="count" nameKey="type" cx="50%" cy="50%"
                  innerRadius={38} outerRadius={62} strokeWidth={2} stroke="var(--card)">
                  {(vehBreak.length ? vehBreak : [{ type:"None" }]).map((e, i) => (
                    <Cell key={i} fill={PIE_CLRS[e.type] || COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTip />} />
              </PieChart>
            </ResponsiveContainer>
            <div style={{ flex:1 }}>
              {vehBreak.map((v, i) => {
                const total = vehBreak.reduce((s,x) => s+x.count, 0);
                const pct   = total ? Math.round((v.count/total)*100) : 0;
                const clr   = PIE_CLRS[v.type] || COLORS[i % COLORS.length];
                return (
                  <div key={v.type} style={{ marginBottom:10 }}>
                    <div className="flex justify-between mb-4" style={{ fontSize:11 }}>
                      <span style={{ display:"flex", alignItems:"center", gap:6 }}>
                        <span style={{ width:7, height:7, borderRadius:2, background:clr, display:"inline-block" }} />
                        {v.type}
                      </span>
                      <span className="mono txt-bright">{pct}%</span>
                    </div>
                    <div className="progress-bar">
                      <div className="progress-fill" style={{ width:`${pct}%`, background:clr }} />
                    </div>
                  </div>
                );
              })}
              {!vehBreak.length && <div className="txt-dim fs-11">No data yet</div>}
            </div>
          </div>
        </div>
      </motion.div>

      {/* ── Bottom row ───────────────────────────────────────── */}
      <motion.div variants={itemVariants} className="grid-2 mb-24">
        {/* Recent detections */}
        <div className="card" style={{ padding:0, overflow:"hidden" }}>
          <div className="flex justify-between items-center" style={{ padding:"14px 18px 10px" }}>
            <div className="card-title">Recent Detections</div>
            <a href="/detections" style={{ fontSize:11, color:"var(--purple)", textDecoration:"none" }}>View all →</a>
          </div>
          <div style={{ maxHeight:320, overflowY:"auto" }}>
            {loading ? (
              Array.from({length:4}).map((_,i) => (
                <div key={i} style={{ margin:"0 12px 4px", height:52, borderRadius:8 }}
                  className="skeleton" />
              ))
            ) : recent.length === 0 ? (
              <div className="empty-state" style={{ padding:"24px" }}>
                <ScanLine size={28} />
                <p>No detections yet</p>
                <span>Upload an image to start</span>
              </div>
            ) : (
              recent.map((d) => (
                <div key={d.id}
                  className={`alert-item ${d.urgency.toLowerCase()}`}
                  style={{ margin:"0 12px 4px", borderRadius:"var(--radius-sm)", cursor:"pointer" }}
                  onClick={() => setSelected(d)}
                >
                  <div className="flex justify-between items-center">
                    <span className="mono fw-700 txt-bright" style={{ letterSpacing:".06em" }}>
                      {d.plate}
                    </span>
                    <span className={`badge badge-${d.status}`} style={{ fontSize:9 }}>
                      {d.status.toUpperCase()}
                    </span>
                  </div>
                  <div className="txt-dim" style={{ fontSize:10, marginTop:3 }}>
                    {d.vehicle_type}
                    {d.vehicle_record && ` · ${d.vehicle_record.make} ${d.vehicle_record.model}`}
                    {` · OCR ${(d.ocr_conf*100).toFixed(0)}%`}
                    {d.violation && ` · ${d.violation.type}`}
                    {d.is_stolen && <span style={{ color:"var(--red)" }}> · 🚨 STOLEN</span>}
                    {d.is_watchlisted && <span style={{ color:"var(--purple)" }}> · 👁 WATCHLIST</span>}
                  </div>
                </div>
              ))
            )}
          </div>
          <div style={{ height:8 }} />
        </div>

        {/* Top violations */}
        <div className="card card-pad">
          <div className="card-title mb-16">Top Violations</div>
          {violBreak.length === 0 ? (
            <div className="txt-dim fs-11">No violation data yet.</div>
          ) : violBreak.map((v, i) => {
            const maxC = Math.max(...violBreak.map((x)=>x.count));
            return (
              <div key={v.type} style={{ marginBottom:14 }}>
                <div className="flex justify-between mb-4" style={{ fontSize:12 }}>
                  <span style={{ color:COLORS[i%COLORS.length] }}>{v.type}</span>
                  <span className="mono txt-bright fw-700">{v.count}</span>
                </div>
                <div className="progress-bar" style={{ height:5 }}>
                  <div className="progress-fill"
                    style={{ width:`${maxC?(v.count/maxC)*100:0}%`, background:COLORS[i%COLORS.length] }} />
                </div>
                <div className="txt-dim" style={{ fontSize:10, marginTop:3 }}>
                  ₹{v.total_fines.toLocaleString("en-IN")} levied
                </div>
              </div>
            );
          })}
        </div>
      </motion.div>

      {/* Upload result panel */}
      <AnimatePresence>
        {uploadResult && uploadResult.results?.length > 0 && (
          <motion.div
            initial={{ opacity:0, y:16 }} animate={{ opacity:1, y:0 }} exit={{ opacity:0, y:-16 }}
            className="card card-pad"
            style={{ marginBottom:16, border:"1px solid rgba(124,58,237,0.3)",
                     background:"rgba(124,58,237,0.05)" }}
          >
            <div className="flex justify-between items-center mb-12">
              <div className="card-title">
                ✓ Pipeline Complete — {uploadResult.plate_count} plate(s) in{" "}
                <span className="txt-cyan">{uploadResult.processing_time_ms}ms</span>
              </div>
              <button className="btn btn-ghost btn-sm" onClick={() => setUploadResult(null)}>✕</button>
            </div>
            {uploadResult.results.map((r) => (
              <div key={r.id}
                style={{
                  padding:"12px 16px", borderRadius:"var(--radius-sm)",
                  background:"var(--card2)", marginBottom:8, cursor:"pointer",
                  border:"1px solid var(--border)",
                }}
                onClick={() => setSelected(r)}
              >
                <div className="flex justify-between items-center">
                  <div>
                    <div className="plate-display" style={{ fontSize:18 }}>{r.plate}</div>
                    {r.vehicle_record && (
                      <div style={{ fontSize:11, color:"var(--txt-dim)", marginTop:4 }}>
                        {r.vehicle_record.year} {r.vehicle_record.make} {r.vehicle_record.model}
                        {r.vehicle_record.color && ` · ${r.vehicle_record.color}`}
                      </div>
                    )}
                  </div>
                  <div style={{ display:"flex", flexDirection:"column", alignItems:"flex-end", gap:4 }}>
                    {r.plate_crop_b64 && (
                      <img src={`data:image/jpeg;base64,${r.plate_crop_b64}`}
                        style={{ height:36, borderRadius:4, border:"1px solid var(--border2)",
                                 background:"#fff", padding:2 }} alt={r.plate} />
                    )}
                    <span className={`badge badge-${r.status}`} style={{ fontSize:9 }}>{r.status.toUpperCase()}</span>
                  </div>
                </div>
                <div className="txt-dim" style={{ fontSize:11, marginTop:6 }}>
                  {r.vehicle_type} · Det {(r.detection_conf*100).toFixed(1)}% · OCR {(r.ocr_conf*100).toFixed(1)}%
                  {r.is_stolen && <span style={{ color:"var(--red)" }}> · 🚨 STOLEN — {r.stolen?.owner}</span>}
                  {r.violation && <span style={{ color:"var(--orange)" }}> · ⚠ {r.violation.type} ₹{r.violation.fine_amount.toLocaleString("en-IN")}</span>}
                  {r.is_watchlisted && <span style={{ color:"var(--purple)" }}> · 👁 WATCHLISTED</span>}
                </div>
              </div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Detection modal */}
      <AnimatePresence>
        {selected && (
          <DetectionModal detection={selected} onClose={() => setSelected(null)} />
        )}
      </AnimatePresence>
    </motion.div>
  );
}
