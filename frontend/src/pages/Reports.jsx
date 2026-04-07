import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { FileText, Download, RefreshCw, Database, Shield, AlertCircle } from "lucide-react";
import { fetchDetections, fetchStolen, fetchViolCatalog, generateChallan, exportCSV, exportJSON } from "../utils/api";

const STATUS_MAP = {
  stolen:    ["badge-stolen",   "STOLEN"],
  major:     ["badge-major",    "MAJOR"],
  minor:     ["badge-minor",    "MINOR"],
  clear:     ["badge-clear",    "CLEAR"],
  resolved:  ["badge-resolved", "RESOLVED"],
  watchlist: ["badge-watchlist","WATCHLIST"],
};

function StatusBadge({ status }) {
  const [cls, label] = STATUS_MAP[status] || STATUS_MAP.clear;
  return <span className={`badge ${cls}`}>{label}</span>;
}

export default function Reports() {
  const [detections,  setDetections]  = useState([]);
  const [stolen,      setStolen]      = useState([]);
  const [violations,  setViolations]  = useState([]);
  const [loading,     setLoading]     = useState(true);
  const [activeTab,   setActiveTab]   = useState("challans");
  const [challanLoading, setChallanLoading] = useState({});

  const load = async () => {
    setLoading(true);
    try {
      const [d, s, v] = await Promise.all([
        fetchDetections({ limit: 100, status: undefined }),
        fetchStolen(),
        fetchViolCatalog(),
      ]);
      setDetections(d.data.filter((x) => x.violation || x.is_stolen));
      setStolen(s.data);
      setViolations(v.data);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const downloadChallan = async (id, plate) => {
    setChallanLoading((p) => ({ ...p, [id]: true }));
    try {
      const res  = await generateChallan(id);
      const b64  = res.data.pdf_b64;
      const blob = new Blob([Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))],
                            { type: "application/pdf" });
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement("a");
      a.href = url; a.download = `echallan_${res.data.challan_number}.pdf`; a.click();
      URL.revokeObjectURL(url);
    } catch { /* ignore */ }
    finally { setChallanLoading((p) => ({ ...p, [id]: false })); }
  };

  const handleExport = async (fmt) => {
    try {
      const res = fmt === "csv" ? await exportCSV() : await exportJSON();
      const url = URL.createObjectURL(res.data);
      const a   = document.createElement("a");
      a.href = url; a.download = `anpr_report.${fmt}`; a.click();
      URL.revokeObjectURL(url);
    } catch { /* ignore */ }
  };

  const containerV = { hidden:{}, show:{ transition:{ staggerChildren:0.07 } } };
  const itemV = { hidden:{ opacity:0, y:14 }, show:{ opacity:1, y:0, transition:{duration:0.4} } };

  return (
    <motion.div variants={containerV} initial="hidden" animate="show">
      <motion.div variants={itemV} className="page-header">
        <div>
          <h1>Reports &amp; Challans</h1>
          <p>Generate e-Challans · Stolen vehicle FIR log · Violations catalog · Data export</p>
        </div>
        <div className="page-header-actions">
          <button className="btn btn-outline btn-sm" onClick={() => handleExport("csv")}>
            <Download size={13} /> CSV
          </button>
          <button className="btn btn-outline btn-sm" onClick={() => handleExport("json")}>
            <Download size={13} /> JSON
          </button>
          <button className="btn btn-ghost btn-sm" onClick={load}>
            <RefreshCw size={13} className={loading?"spin":""} />
          </button>
        </div>
      </motion.div>

      {/* Tabs */}
      <motion.div variants={itemV} className="tabs mb-20" style={{ maxWidth:460 }}>
        {["challans","stolen","violations"].map((t) => (
          <button key={t} className={`tab ${activeTab===t?"active":""}`}
            onClick={() => setActiveTab(t)}>
            {t==="challans" ? "e-Challans" : t==="stolen" ? "Stolen Register" : "Violations Catalog"}
          </button>
        ))}
      </motion.div>

      {/* ── e-Challans ──────────────────────────────────────── */}
      {activeTab === "challans" && (
        <motion.div variants={itemV} className="card" style={{ padding: 0 }}>
          <div style={{ padding:"12px 16px", borderBottom:"1px solid var(--border)" }}>
            <div className="card-title">
              <FileText size={13} style={{ marginRight:6, color:"var(--purple)" }} />
              Challan-Eligible Detections
              <span className="mono txt-dim" style={{ fontSize:11, marginLeft:8 }}>
                ({detections.length} records)
              </span>
            </div>
          </div>
          {loading ? (
            <div style={{ padding:40, textAlign:"center" }}>
              <RefreshCw size={24} className="spin txt-dim" />
            </div>
          ) : detections.length === 0 ? (
            <div className="empty-state">
              <FileText size={32} />
              <p>No challan-eligible detections</p>
              <span>Upload images to generate challans</span>
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Plate</th>
                  <th>Vehicle</th>
                  <th>Violation / Alert</th>
                  <th>Fine</th>
                  <th>Status</th>
                  <th>Country</th>
                  <th>Timestamp</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {detections.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <div className="mono fw-700 txt-bright" style={{ fontSize:13, letterSpacing:".06em" }}>
                        {d.plate}
                      </div>
                      {d.vehicle_record && (
                        <div style={{ fontSize:10, color:"var(--txt-dim)" }}>
                          {d.vehicle_record.make} {d.vehicle_record.model}
                        </div>
                      )}
                    </td>
                    <td style={{ fontSize:12 }}>{d.vehicle_type}</td>
                    <td>
                      {d.is_stolen
                        ? <span style={{ color:"var(--red)", fontSize:12 }}>🚨 {d.stolen?.case_id}</span>
                        : d.violation
                        ? <span style={{ color:"var(--orange)", fontSize:12 }}>{d.violation.type}</span>
                        : <span className="txt-dim">—</span>}
                    </td>
                    <td className="mono fw-700" style={{ color:"var(--orange)", fontSize:13 }}>
                      {d.violation ? `₹${d.violation.fine_amount.toLocaleString("en-IN")}` : "—"}
                    </td>
                    <td><StatusBadge status={d.status} /></td>
                    <td style={{ fontSize:11 }}>{d.country_name || "—"}</td>
                    <td className="mono txt-dim" style={{ fontSize:10 }}>
                      {new Date(d.timestamp).toLocaleString("en-IN", { hour12:false })}
                    </td>
                    <td>
                      <button
                        className="btn btn-sm btn-outline"
                        disabled={challanLoading[d.id]}
                        onClick={() => downloadChallan(d.id, d.plate)}
                        title="Download e-Challan PDF"
                      >
                        {challanLoading[d.id]
                          ? <RefreshCw size={11} className="spin" />
                          : <><Download size={11} /> Challan</>
                        }
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </motion.div>
      )}

      {/* ── Stolen Register ──────────────────────────────────── */}
      {activeTab === "stolen" && (
        <motion.div variants={itemV} className="card" style={{ padding: 0 }}>
          <div style={{ padding:"12px 16px", borderBottom:"1px solid var(--border)" }}>
            <div className="card-title">
              <Shield size={13} style={{ marginRight:6, color:"var(--red)" }} />
              Stolen Vehicle Register
              <span className="mono txt-dim" style={{ fontSize:11, marginLeft:8 }}>
                ({stolen.length} records)
              </span>
            </div>
          </div>
          <table className="data-table">
            <thead>
              <tr><th>Plate</th><th>Owner</th><th>Phone</th><th>FIR Case</th><th>Police Station</th><th>Report Date</th><th>Description</th><th>Reward</th></tr>
            </thead>
            <tbody>
              {stolen.map((s) => (
                <tr key={s.case_id}>
                  <td className="mono fw-700 txt-bright" style={{ fontSize:13 }}>{s.plate}</td>
                  <td style={{ fontSize:12 }}>{s.owner}</td>
                  <td style={{ fontSize:11 }}>{s.phone || "—"}</td>
                  <td className="mono txt-dim" style={{ fontSize:11 }}>{s.case_id}</td>
                  <td style={{ fontSize:11 }}>{s.police_station || "—"}</td>
                  <td className="mono txt-dim" style={{ fontSize:11 }}>{s.report_date || "—"}</td>
                  <td style={{ fontSize:11, color:"var(--txt-dim)" }}>{s.vehicle_description || "—"}</td>
                  <td className="mono" style={{ fontSize:12, color:"var(--green)" }}>
                    {s.reward_amount > 0 ? `₹${s.reward_amount.toLocaleString("en-IN")}` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </motion.div>
      )}

      {/* ── Violations Catalog ───────────────────────────────── */}
      {activeTab === "violations" && (
        <motion.div variants={itemV} className="card" style={{ padding: 0 }}>
          <div style={{ padding:"12px 16px", borderBottom:"1px solid var(--border)" }}>
            <div className="card-title">
              <AlertCircle size={13} style={{ marginRight:6, color:"var(--orange)" }} />
              Traffic Violations Catalog
              <span className="mono txt-dim" style={{ fontSize:11, marginLeft:8 }}>
                ({violations.length} types)
              </span>
            </div>
          </div>
          <table className="data-table">
            <thead>
              <tr><th>Violation</th><th>Section</th><th>Fine</th><th>Repeat Fine</th><th>Severity</th><th>Points</th><th>Description</th></tr>
            </thead>
            <tbody>
              {violations.map((v) => (
                <tr key={v.id}>
                  <td className="fw-600 txt-bright" style={{ fontSize:12 }}>{v.type}</td>
                  <td className="mono txt-dim" style={{ fontSize:11 }}>{v.section}</td>
                  <td className="mono fw-700" style={{ color:"var(--orange)", fontSize:13 }}>
                    ₹{v.fine_amount.toLocaleString("en-IN")}
                  </td>
                  <td className="mono" style={{ color:"var(--red)", fontSize:12 }}>
                    {v.repeat_fine ? `₹${v.repeat_fine.toLocaleString("en-IN")}` : "—"}
                  </td>
                  <td>
                    <div style={{ display:"flex", alignItems:"center", gap:6 }}>
                      <div className="progress-bar" style={{ width:50, height:5 }}>
                        <div className="progress-fill" style={{
                          width:`${v.severity*10}%`,
                          background: v.severity>=9?"var(--red)":v.severity>=7?"var(--orange)":"var(--blue)",
                        }} />
                      </div>
                      <span className="mono txt-dim" style={{ fontSize:10 }}>{v.severity}/10</span>
                    </div>
                  </td>
                  <td className="mono" style={{ fontSize:12, color:"var(--txt)" }}>{v.points || 0}</td>
                  <td style={{ fontSize:11, color:"var(--txt-dim)", maxWidth:200 }}>{v.description || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </motion.div>
      )}
    </motion.div>
  );
}
