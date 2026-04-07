import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, AlertTriangle, Info, X } from "lucide-react";

const ICONS = {
  success: <CheckCircle size={16} style={{ color: "var(--green)" }} />,
  error:   <XCircle    size={16} style={{ color: "var(--red)" }} />,
  warning: <AlertTriangle size={16} style={{ color: "var(--orange)" }} />,
  info:    <Info       size={16} style={{ color: "var(--blue)" }} />,
};

function ToastItem({ toast, onRemove }) {
  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: 60, scale: 0.95 }}
      animate={{ opacity: 1, x: 0,  scale: 1 }}
      exit={{    opacity: 0, x: 60,  scale: 0.95 }}
      transition={{ type: "spring", stiffness: 400, damping: 35 }}
      className={`toast ${toast.type}`}
      onClick={() => onRemove(toast.id)}
      style={{ cursor: "pointer" }}
    >
      <div className="toast-icon">{ICONS[toast.type]}</div>
      <div className="toast-body">
        {toast.title   && <div className="toast-title">{toast.title}</div>}
        {toast.message && <div className="toast-msg">{toast.message}</div>}
      </div>
      <X size={14} style={{ color: "var(--txt-dim)", flexShrink: 0, marginTop: 1 }} />
    </motion.div>
  );
}

export default function ToastContainer({ toasts, onRemove }) {
  return (
    <div className="toast-container">
      <AnimatePresence mode="popLayout">
        {toasts.map((t) => (
          <ToastItem key={t.id} toast={t} onRemove={onRemove} />
        ))}
      </AnimatePresence>
    </div>
  );
}
