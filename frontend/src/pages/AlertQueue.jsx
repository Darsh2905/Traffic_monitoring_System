import { useEffect, useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, CheckCircle, ShieldAlert, Zap, RefreshCw, Shield } from "lucide-react";
import DetectionModal from "../components/DetectionModal";
import MetricCard     from "../components/MetricCard";
import useWebSocket   from "../hooks/useWebSocket";
import { useToast }   from "../hooks/useToast";
import { fetchAlerts, resolveAlert, resolveAllAlerts } from "../utils/api";

const URGENCY_COLOR = {
  CRITICAL:"var(--red)", SEVERE:"var(--orange)", HIGH:"var(--yellow)",
  MEDIUM:"var(--blue)", LOW:"var(--txt-dim)", CLEAR:"var(--green)",
};
const URGENCY_CLS = {
  CRITICAL:"critical", SEVERE:"severe", HIGH:"high", MEDIUM:"medium", LOW:"low",
};

function AlertCard({ alert, onView, onResolve }) {
  const color = URGENCY_COLOR[alert.urgency] || "var(--txt-dim)";
  return (
    <motion.div
      layout
      initial={{ opacity:0, x:-16 }}
      animate={{ opacity:1, x:0 }}
      exit={{ opacity:0, x:16, height:0, marginBottom:0, padding:0 }}
      transition={{ type:"spring", stiffness:300, damping:28 }}
      className={`alert-item ${URGENCY_CLS[alert.urgency] || "low"}`}
      style={{ marginBottom:8, cursor:"pointer" }}
      onClick={() => onView(alert)}
    >
      <div className="flex justify-between items-center mb-4">
        <div style={{ display:"flex", alignItems:"center", gap:8 }}>
          <span className="mono fw-900 txt-bright" style={{ fontSize:16, letterSpacing:".07em" }}>
            {alert.plate}
          </span>
          {alert.is_stolen    && <span style={{ fontSize:12 }}>🚨</span>}
          {alert.is_watchlisted && <span style={{ fontSize:12 }}>👁</span>}
        </div>
        <div className="flex items-center gap-6">
          <span className={`badge badge-${alert.status}`} style={{ fontSize:9 }}>
            {alert.status.toUpperCase()}
          </span>
          <span style={{ fontSize:10, fontWeight:700, color, fontFamily:"IBM Plex Mono,monospace" }}>
            P{alert.priority}
          </span>
        </div>
      </div>

      <div style={{ fontSize:11, color:"var(--txt-dim)", marginBottom:6, lineHeight:1.5 }}>
        {alert.vehicle_type}
        {alert.vehicle_record && (
          <span> · {alert.vehicle_record.make} {alert.vehicle_record.model}</span>
        )}
        {alert.is_stolen && alert.stolen && (
          <span style={{ color:"var(--red)" }}> · {alert.stolen.owner}</span>
        )}
        {alert.is_watchlisted && alert.watchlist_entry && (
          <span style={{ color:"var(--purple)" }}> · {alert.watchlist_entry.reason}</span>
        )}
        {alert.violation && !alert.is_stolen && (
          <span style={{ color:"var(--orange)" }}>
            {" "}· {alert.violation.type} — ₹{alert.violation.fine_amount.toLocaleString("en-IN")}
          </span>
        )}
      </div>

      <div style={{ display:"flex", alignItems:"center", gap:10, marginBottom:8 }}>
        {alert.plate_crop_b64 && (
          <img src={`data:image/jpeg;base64,${alert.plate_crop_b64}`}
            alt={alert.plate}
            style={{ height:26, borderRadius:4, border:"1px solid var(--border2)",
                     background:"#fff", padding:2 }} />
        )}
        <span style={{ fontSize:10, color:"var(--txt-muted)" }}>
          {new Date(alert.timestamp).toLocaleString("en-IN", { hour12:false })}
          {alert.country_name && ` · ${alert.country_name}`}
        </span>
      </div>

      <div className="flex gap-6" onClick={(e) => e.stopPropagation()}>
        <button className="btn btn-sm btn-outline" onClick={() => onView(alert)}>Details</button>
        <button className="btn btn-sm btn-success" onClick={() => onResolve(alert.id)}>
          <CheckCircle size={11} /> Resolve
        </button>
      </div>
    </motion.div>
  );
}

let cachedAlerts = [];
let cachedResolved = [];
let isFirstLoadAlert = true;

export default function AlertQueue() {
  const { addToast }            = useToast();
  const [alerts,   setAlerts]   = useState(cachedAlerts);
  const [resolved, setResolved] = useState(cachedResolved);
  const [selected, setSelected] = useState(null);
  const [loading,  setLoading]  = useState(isFirstLoadAlert);

  const load = useCallback(async () => {
    try {
      const res = await fetchAlerts();
      cachedAlerts = res.data;
      isFirstLoadAlert = false;
      setAlerts(res.data);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  useWebSocket(useCallback((msg) => {
    if (msg.type === "detection" &&
        ["stolen","major","minor","watchlist"].includes(msg.data?.status)) {
      load();
    }
  }, [load]));

  const handleResolve = async (id) => {
    try {
      await resolveAlert(id);
      const item = alerts.find((a) => a.id === id);
      if (item) {
        setResolved((r) => [{ ...item, status:"resolved" }, ...r]);
        setAlerts((a) => a.filter((x) => x.id !== id));
        addToast({ type:"success", title:"Alert Resolved", message:`Plate ${item.plate}` });
      }
    } catch { /* ignore */ }
  };

  const handleResolveAll = async () => {
    try {
      await resolveAllAlerts();
      setResolved((r) => [...alerts.map((a) => ({ ...a, status:"resolved" })), ...r]);
      addToast({ type:"success", title:"All Alerts Resolved", message:`${alerts.length} alert(s) cleared` });
      setAlerts([]);
    } catch { /* ignore */ }
  };

  const critCount  = alerts.filter((a) => a.urgency === "CRITICAL").length;
  const stolenCnt  = alerts.filter((a) => a.is_stolen).length;
  const watchCnt   = alerts.filter((a) => a.is_watchlisted).length;

  return (
    <motion.div initial={{ opacity:0 }} animate={{ opacity:1 }} transition={{ duration:0.3 }}>
      <div className="page-header">
        <div>
          <h1>Priority Alert Queue</h1>
          <p>Min-Heap priority ordering · P1 = Critical · Real-time WebSocket updates</p>
        </div>
        <div className="page-header-actions">
          <button className="btn btn-outline btn-sm" onClick={load}>
            <RefreshCw size={13} className={loading?"spin":""} /> Refresh
          </button>
          {alerts.length > 0 && (
            <button className="btn btn-danger btn-sm" onClick={handleResolveAll}>
              Resolve All ({alerts.length})
            </button>
          )}
        </div>
      </div>

      {/* Stats */}
      <div className="metric-grid cols-4 mb-24">
        <MetricCard label="Pending" value={alerts.length}
          sub="in queue" icon={<AlertTriangle size={20} style={{ color:"var(--orange)" }} />}
          iconBg="rgba(245,158,11,0.12)" accent="var(--orange)" />
        <MetricCard label="Critical" value={critCount}
          sub="P1 priority" icon={<ShieldAlert size={20} style={{ color:"var(--red)" }} />}
          iconBg="rgba(244,63,94,0.12)" accent="var(--red)" />
        <MetricCard label="Stolen" value={stolenCnt}
          sub="dispatch required" icon={<ShieldAlert size={20} style={{ color:"var(--red)" }} />}
          iconBg="rgba(244,63,94,0.12)" accent="var(--red)" />
        <MetricCard label="Watchlisted" value={watchCnt}
          sub="under surveillance" icon={<Shield size={20} style={{ color:"var(--purple)" }} />}
          iconBg="rgba(124,58,237,0.12)" accent="var(--purple)" />
      </div>

      {/* Action bar */}
      {alerts.length > 0 && (
        <div className="flex gap-8 mb-20">
          <button className="btn btn-primary"
            onClick={() => alerts[0] && handleResolve(alerts[0].id)}>
            <Zap size={14} /> Process Next (P{alerts[0]?.priority ?? "—"} · {alerts[0]?.urgency})
          </button>
        </div>
      )}

      <div className="grid-2">
        {/* Pending queue */}
        <div className="card card-pad">
          <div className="flex justify-between items-center mb-16">
            <div className="card-title">
              <AlertTriangle size={13} style={{ color:"var(--orange)", marginRight:6 }} />
              Pending ({alerts.length})
            </div>
            <span className="mono txt-dim" style={{ fontSize:10 }}>Ordered by severity</span>
          </div>

          {loading ? (
            Array.from({length:3}).map((_,i) => (
              <div key={i} style={{ height:100, borderRadius:8, marginBottom:8 }} className="skeleton" />
            ))
          ) : alerts.length === 0 ? (
            <div className="empty-state">
              <CheckCircle size={32} style={{ color:"var(--green)", opacity:0.5 }} />
              <p>Queue is clear — all alerts resolved!</p>
            </div>
          ) : (
            <div style={{ maxHeight:560, overflowY:"auto" }}>
              <AnimatePresence>
                {alerts.map((a) => (
                  <AlertCard key={a.id} alert={a} onView={setSelected} onResolve={handleResolve} />
                ))}
              </AnimatePresence>
            </div>
          )}
        </div>

        {/* Resolved this session */}
        <div className="card card-pad">
          <div className="flex justify-between items-center mb-16">
            <div className="card-title">
              <CheckCircle size={13} style={{ color:"var(--green)", marginRight:6 }} />
              Resolved ({resolved.length})
            </div>
          </div>

          {resolved.length === 0 ? (
            <div className="empty-state"><p>None resolved this session</p></div>
          ) : (
            <div style={{ maxHeight:560, overflowY:"auto" }}>
              <AnimatePresence>
                {resolved.map((a) => (
                  <motion.div key={a.id}
                    layout
                    initial={{ opacity:0, x:16 }} animate={{ opacity:1, x:0 }}
                    style={{
                      padding:"10px 14px", borderLeft:"3px solid var(--green)",
                      borderRadius:"0 var(--radius-sm) var(--radius-sm) 0",
                      background:"var(--card2)", marginBottom:6, opacity:0.8,
                    }}
                  >
                    <div className="flex justify-between items-center">
                      <span className="mono fw-700 txt-bright" style={{ letterSpacing:".06em" }}>{a.plate}</span>
                      <span style={{ fontSize:10, color:"var(--green)", fontFamily:"IBM Plex Mono,monospace" }}>
                        ✓ RESOLVED
                      </span>
                    </div>
                    <div className="txt-dim" style={{ fontSize:10, marginTop:3 }}>
                      {a.is_stolen ? "🚔 Patrol dispatched" :
                       a.violation ? `⚠ ₹${a.violation.fine_amount.toLocaleString("en-IN")}` : "Cleared"}
                    </div>
                  </motion.div>
                ))}
              </AnimatePresence>
            </div>
          )}
        </div>
      </div>

      <AnimatePresence>
        {selected && (
          <DetectionModal detection={selected} onClose={() => setSelected(null)} />
        )}
      </AnimatePresence>
    </motion.div>
  );
}
