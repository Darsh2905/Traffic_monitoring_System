import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Radar, Activity, Zap, ShieldAlert, Cpu } from "lucide-react";
import useWebSocket from "../hooks/useWebSocket";
import { useToast } from "../hooks/useToast";
import DetectionModal from "../components/DetectionModal";

export default function LiveMonitor() {
  const { addToast } = useToast();
  const [liveStream, setLiveStream] = useState([]);
  const [selected, setSelected] = useState(null);

  useWebSocket(
    useCallback((msg) => {
      if (msg.type === "detection") {
        setLiveStream((prev) => [msg.data, ...prev].slice(0, 50)); // store recent
        if (msg.data.urgency === "CRITICAL" || msg.data.is_stolen) {
          addToast({ type: "error", title: "EMERGENCY: " + msg.data.plate, message: "Target tracked on Live Feed" });
        }
      }
    }, [addToast])
  );

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5 }}>
      <div className="page-header">
        <div>
          <h1>Global Live Monitor</h1>
          <p>Real-time AI telemetry feed · Socket Connection Active</p>
        </div>
        <div className="page-header-actions">
          <div className="badge badge-live">
            <Activity size={12} />
            LIVE LINK ACTIVE
          </div>
        </div>
      </div>

      <div className="grid-3 mb-24">
        {/* Radar / Heatmap Simulator */}
        <div className="card" style={{ gridColumn: "span 2", padding: 0, height: "480px", position: "relative" }}>
          <div className="card-pad" style={{ position: "absolute", zIndex: 10, width: "100%" }}>
            <h2 className="card-title flex items-center gap-8">
              <Radar size={16} className="spin txt-cyan" /> Surveillance Grid
            </h2>
          </div>
          {/* Cyber grid background */}
          <div style={{
            position: "absolute", inset: 0,
            backgroundSize: "40px 40px",
            backgroundImage: "linear-gradient(rgba(34, 211, 238, 0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(34, 211, 238, 0.1) 1px, transparent 1px)",
            opacity: 0.5
          }} />
          <div style={{ position: "absolute", inset: 0, background: "radial-gradient(circle at center, transparent 0%, rgba(14,22,40,0.8) 100%)" }} />

          {/* Random floating nodes */}
          <div style={{ position: "absolute", inset: 30, overflow: "hidden" }}>
            <AnimatePresence>
              {liveStream.slice(0, 12).map((d, i) => (
                <motion.div
                  key={d.id}
                  initial={{ scale: 0, opacity: 0, top: "50%", left: "50%" }}
                  animate={{
                    scale: 1, opacity: 1,
                    top: `${10 + Math.random() * 80}%`, left: `${10 + Math.random() * 80}%`
                  }}
                  transition={{ type: "spring", damping: 12, stiffness: 100 }}
                  style={{
                    position: "absolute",
                    transform: "translate(-50%, -50%)",
                    background: d.urgency === "CRITICAL" ? "rgba(244,63,94,0.2)" : "rgba(34,211,238,0.15)",
                    border: `1px solid ${d.urgency === "CRITICAL" ? "var(--red)" : "var(--cyan)"}`,
                    padding: "4px 8px", borderRadius: 8,
                    cursor: "pointer", backdropFilter: "blur(4px)",
                    boxShadow: `0 0 16px ${d.urgency === "CRITICAL" ? "var(--red-glow)" : "var(--cyan-glow)"}`
                  }}
                  onClick={() => setSelected(d)}
                >
                  <div className="mono fw-800" style={{ fontSize: 10, color: d.urgency === "CRITICAL" ? "var(--red)" : "var(--cyan)" }}>
                    {d.plate}
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </div>

        {/* Real-time Ticker */}
        <div className="card card-pad flex-col" style={{ height: "480px" }}>
          <div className="card-title mb-16 flex items-center gap-8">
            <Zap size={16} className="txt-purple" /> Telemetry Stream
          </div>
          <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 8 }}>
            <AnimatePresence initial={false}>
              {liveStream.map((d) => (
                <motion.div
                  layout
                  key={d.id}
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="card"
                  style={{
                    padding: "10px 14px",
                    background: d.urgency === "CRITICAL" ? "rgba(244,63,94,0.1)" : "rgba(255,255,255,0.03)",
                    borderLeft: `2px solid ${d.urgency === "CRITICAL" ? "var(--red)" : "var(--purple)"}`,
                    cursor: "pointer"
                  }}
                  onClick={() => setSelected(d)}
                >
                  <div className="flex justify-between items-center mb-4">
                    <span className="mono fw-700 txt-bright text-sm">{d.plate}</span>
                    <span className="txt-dim" style={{ fontSize: 10 }}>
                      {new Date(d.timestamp).toLocaleTimeString("en-US", { hour12: false })}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="txt-dim text-xs">{d.vehicle_type} • Cam {d.camera_id}</span>
                    {d.is_watchlisted && <ShieldAlert size={12} color="var(--purple)" />}
                  </div>
                </motion.div>
              ))}
              {liveStream.length === 0 && (
                <div className="empty-state">
                  <Cpu size={24} />
                  <p>Awaiting Signal...</p>
                </div>
              )}
            </AnimatePresence>
          </div>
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
