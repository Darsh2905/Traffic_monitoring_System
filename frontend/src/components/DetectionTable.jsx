import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ScanLine } from "lucide-react";
import DetectionModal from "./DetectionModal";

const STATUS_MAP = {
  stolen:    { cls: "badge-stolen",    text: "STOLEN"    },
  major:     { cls: "badge-major",     text: "MAJOR"     },
  minor:     { cls: "badge-minor",     text: "MINOR"     },
  clear:     { cls: "badge-clear",     text: "CLEAR"     },
  resolved:  { cls: "badge-resolved",  text: "RESOLVED"  },
  watchlist: { cls: "badge-watchlist", text: "WATCHLIST" },
};

const URGENCY_CLR = {
  CRITICAL: "var(--red)", SEVERE: "var(--orange)", HIGH: "var(--yellow)",
  MEDIUM: "var(--blue)", LOW: "var(--txt-dim)", CLEAR: "var(--green)",
};

function ConfBar({ value }) {
  const pct   = (value * 100).toFixed(1);
  const color = value > 0.85 ? "var(--green)" : value > 0.65 ? "var(--orange)" : "var(--red)";
  return (
    <div className="conf-bar">
      <span className="mono" style={{ color, minWidth: 38, fontSize: 11 }}>{pct}%</span>
      <div className="conf-bar-track">
        <div className="conf-bar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  );
}

export default function DetectionTable({ detections = [], onResolve, showActions = false }) {
  const [selected, setSelected] = useState(null);

  if (!detections.length) {
    return (
      <div className="empty-state" style={{ padding: "48px 24px" }}>
        <ScanLine size={36} />
        <p>No detections found</p>
        <span>Upload an image or adjust filters</span>
      </div>
    );
  }

  return (
    <>
      <div style={{ overflowX: "auto" }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Plate</th>
              <th>Crop</th>
              <th>Vehicle</th>
              <th>Det. Conf</th>
              <th>OCR Conf</th>
              <th>Status</th>
              <th>Urgency</th>
              <th>Country</th>
              <th>Timestamp</th>
              {showActions && <th style={{ width: 100 }}>Actions</th>}
            </tr>
          </thead>
          <tbody>
            {detections.map((d, idx) => {
              const badge = STATUS_MAP[d.status] || STATUS_MAP.clear;
              return (
                <motion.tr
                  key={d.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: Math.min(idx * 0.02, 0.3) }}
                  style={{ cursor: "pointer" }}
                  onClick={() => setSelected(d)}
                >
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                      <span className="mono fw-700 txt-bright" style={{ letterSpacing: ".06em" }}>
                        {d.plate}
                      </span>
                      {d.is_valid_plate && (
                        <span style={{ fontSize: 9, color: "var(--green)",
                          background: "rgba(16,185,129,.1)", padding: "1px 5px", borderRadius: 4 }}>
                          ✓
                        </span>
                      )}
                      {d.is_stolen && (
                        <span style={{ fontSize: 9, color: "var(--red)" }}>🚨</span>
                      )}
                      {d.is_watchlisted && (
                        <span style={{ fontSize: 9, color: "var(--purple)" }}>👁</span>
                      )}
                    </div>
                    {d.vehicle_record && (
                      <div style={{ fontSize: 10, color: "var(--txt-dim)", marginTop: 2 }}>
                        {d.vehicle_record.make} {d.vehicle_record.model}
                        {d.vehicle_record.year && ` · ${d.vehicle_record.year}`}
                      </div>
                    )}
                  </td>
                  <td>
                    {d.plate_crop_b64
                      ? <img src={`data:image/jpeg;base64,${d.plate_crop_b64}`}
                          style={{ height: 28, borderRadius: 4, border: "1px solid var(--border)",
                                   background: "#fff", padding: 2, verticalAlign: "middle" }}
                          alt={d.plate} />
                      : <span className="txt-dim">—</span>
                    }
                  </td>
                  <td>
                    <div style={{ fontSize: 12 }}>{d.vehicle_type}</div>
                    {d.violation && (
                      <div style={{ fontSize: 10, color: "var(--orange)", marginTop: 2 }}>
                        {d.violation.type}
                      </div>
                    )}
                  </td>
                  <td><ConfBar value={d.detection_conf} /></td>
                  <td><ConfBar value={d.ocr_conf} /></td>
                  <td><span className={`badge ${badge.cls}`}>{badge.text}</span></td>
                  <td>
                    <span style={{ fontSize: 11, color: URGENCY_CLR[d.urgency] || "inherit", fontWeight: 600 }}>
                      {d.urgency}
                    </span>
                  </td>
                  <td style={{ fontSize: 11 }}>{d.country_name || "—"}</td>
                  <td className="mono txt-dim" style={{ fontSize: 10, whiteSpace: "nowrap" }}>
                    {new Date(d.timestamp).toLocaleString("en-IN", { hour12: false })}
                  </td>
                  {showActions && (
                    <td onClick={(e) => e.stopPropagation()}>
                      <div className="flex gap-6">
                        <button className="btn btn-sm btn-outline" onClick={() => setSelected(d)}>
                          View
                        </button>
                        {d.status !== "resolved" && onResolve && (
                          <button className="btn btn-sm btn-success" onClick={() => onResolve?.(d.id)}>
                            Resolve
                          </button>
                        )}
                      </div>
                    </td>
                  )}
                </motion.tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <AnimatePresence>
        {selected && (
          <DetectionModal detection={selected} onClose={() => setSelected(null)} />
        )}
      </AnimatePresence>
    </>
  );
}
