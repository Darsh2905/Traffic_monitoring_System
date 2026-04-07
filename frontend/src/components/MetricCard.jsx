import { motion } from "framer-motion";

export default function MetricCard({ label, value, sub, icon, iconBg, accent, trend, trendDir, style = {} }) {
  return (
    <motion.div
      className="metric-card"
      style={{ "--accent": accent, ...style }}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      whileHover={{ y: -3, transition: { duration: 0.2 } }}
    >
      <div className="metric-top">
        <div className="metric-icon" style={{ background: iconBg || "rgba(124,58,237,0.12)" }}>
          {icon}
        </div>
        {trend !== undefined && (
          <div className={`metric-trend ${trendDir || "flat"}`}>
            {trendDir === "up" ? "↑" : trendDir === "down" ? "↓" : "—"} {trend}
          </div>
        )}
      </div>
      <motion.div
        className="metric-value"
        key={String(value)}
        initial={{ opacity: 0, scale: 0.85 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        {value ?? "—"}
      </motion.div>
      <div className="metric-label">{label}</div>
      {sub && <div className="metric-sub">{sub}</div>}
    </motion.div>
  );
}
