import { motion } from "framer-motion";
import { List, Database as DbIcon, ShieldAlert } from "lucide-react";

export default function Database() {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }}>
      <div className="page-header">
        <div>
          <h1>Global Registries</h1>
          <p>Mock databases linked for India, UK, US, Germany & Australia.</p>
        </div>
      </div>
      <div className="card">
        <div className="empty-state" style={{ padding: "64px 24px" }}>
          <DbIcon size={48} style={{ color: "var(--purple)", opacity: 0.5, marginBottom: 12 }} />
          <h2 className="card-title" style={{ fontSize: 18 }}>Enterprise Database Manager</h2>
          <p style={{ marginTop: 8 }}>Secure identity management and table schemas are currently locked in production view.</p>
          <span style={{ marginTop: 16 }} className="badge badge-maintenance"><ShieldAlert size={12} /> Restricted Access</span>
        </div>
      </div>
    </motion.div>
  );
}
