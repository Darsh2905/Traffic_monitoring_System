import { useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, Loader, CheckCircle, AlertTriangle, X } from "lucide-react";
import { detectImage } from "../utils/api";

export default function UploadZone({ onResult, compact = false }) {
  const inputRef           = useRef(null);
  const [drag, setDrag]    = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError]  = useState(null);
  const [preview, setPreview] = useState(null);
  const [progress, setProgress] = useState(0);
  const [done, setDone]    = useState(false);

  const process = async (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("Please upload a valid image (JPG / PNG / WEBP).");
      return;
    }
    console.log("[UploadZone] Processing file:", file.name, file.type, file.size, "bytes");
    setError(null);
    setDone(false);
    setProgress(0);
    setPreview(URL.createObjectURL(file));
    setLoading(true);
    try {
      const res = await detectImage(file, (e) => {
        if (e.total) {
          const pct = Math.round((e.loaded / e.total) * 100);
          setProgress(pct);
          console.log("[UploadZone] Upload progress:", pct + "%");
        }
      });
      console.log("[UploadZone] Detection complete:", res.data);
      setDone(true);
      onResult?.(res.data);
    } catch (e) {
      console.error("[UploadZone] Error:", e);
      const msg = e?.response?.data?.detail || e?.message || "Processing failed. Is the backend running?";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0];
    console.log("[UploadZone] File selected:", file?.name);
    if (file) process(file);
    // Reset input so the same file can be re-selected
    e.target.value = "";
  };

  const handleClick = () => {
    if (!loading) {
      console.log("[UploadZone] Click → opening file picker");
      inputRef.current?.click();
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDrag(false);
    const file = e.dataTransfer.files?.[0];
    console.log("[UploadZone] File dropped:", file?.name);
    if (file) process(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDrag(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDrag(false);
  };

  const clearPreview = (e) => {
    e.stopPropagation();
    setPreview(null);
    setDone(false);
    setError(null);
  };

  return (
    <div>
      {/* Hidden file input — only triggered programmatically */}
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        style={{ display: "none" }}
        onChange={handleFileSelect}
      />

      <div
        className={`upload-zone ${drag ? "drag" : ""}`}
        style={{ padding: compact ? "20px" : "36px", minHeight: compact ? 80 : 140, position: "relative", cursor: loading ? "wait" : "pointer" }}
        onClick={handleClick}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <AnimatePresence mode="wait">
          {loading ? (
            <motion.div key="loading"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
              <div style={{ position: "relative", width: 48, height: 48 }}>
                <svg width="48" height="48" style={{ transform: "rotate(-90deg)" }}>
                  <circle cx="24" cy="24" r="20" fill="none" stroke="rgba(124,58,237,0.15)" strokeWidth="3" />
                  <circle cx="24" cy="24" r="20" fill="none" stroke="var(--purple)" strokeWidth="3"
                    strokeDasharray={`${2 * Math.PI * 20}`}
                    strokeDashoffset={`${2 * Math.PI * 20 * (1 - progress / 100)}`}
                    strokeLinecap="round" style={{ transition: "stroke-dashoffset 0.3s ease" }} />
                </svg>
                <Loader size={18} style={{ position: "absolute", top: "50%", left: "50%",
                  transform: "translate(-50%,-50%)", color: "var(--purple)", animation: "spin 1s linear infinite" }} />
              </div>
              <div style={{ color: "var(--txt-bright)", fontWeight: 600, fontSize: 13 }}>
                {progress >= 100 ? "Running AI Pipeline…" : `Uploading… ${progress > 0 ? `${progress}%` : ""}`}
              </div>
              <div className="txt-dim fs-11">YOLOv8 → Ensemble OCR → Vehicle Lookup (may take 10–15s)</div>
            </motion.div>
          ) : done ? (
            <motion.div key="done"
              initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
              style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
              <CheckCircle size={32} style={{ color: "var(--green)" }} />
              <div style={{ color: "var(--green)", fontWeight: 700, fontSize: 13 }}>Detection Complete</div>
              <div className="txt-dim fs-11">Click to scan another image</div>
            </motion.div>
          ) : (
            <motion.div key="idle"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
              <div style={{
                width: compact ? 40 : 52, height: compact ? 40 : 52,
                borderRadius: "var(--radius)",
                background: "rgba(124,58,237,0.12)",
                display: "flex", alignItems: "center", justifyContent: "center",
                border: "1px solid rgba(124,58,237,0.2)",
              }}>
                <Upload size={compact ? 20 : 24} style={{ color: "var(--purple)" }} />
              </div>
              <div style={{ color: "var(--txt-bright)", fontWeight: 600, fontSize: compact ? 12 : 13 }}>
                {drag ? "Drop to scan" : "Drop vehicle image or click to browse"}
              </div>
              {!compact && <div className="txt-dim fs-11">JPG · PNG · WEBP — up to 20MB</div>}
              {!compact && (
                <div className="mono txt-dim" style={{ fontSize: 9, marginTop: 2 }}>
                  YOLOv8 → Ensemble OCR → Vehicle Lookup → Alert Queue
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            style={{
              marginTop: 8, padding: "8px 12px",
              background: "rgba(244,63,94,0.08)", border: "1px solid rgba(244,63,94,0.2)",
              borderRadius: "var(--radius-sm)", color: "var(--red)", fontSize: 12,
              display: "flex", alignItems: "center", gap: 6,
            }}
          >
            <AlertTriangle size={13} />
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {preview && !loading && (
          <motion.div
            initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            style={{ marginTop: 10, position: "relative", display: "inline-block", maxWidth: "100%" }}
          >
            <img src={preview} alt="preview"
              style={{
                maxWidth: "100%", maxHeight: compact ? 100 : 180,
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--border2)", objectFit: "contain", display: "block",
              }} />
            <button
              onClick={clearPreview}
              style={{
                position: "absolute", top: 4, right: 4,
                background: "rgba(0,0,0,0.7)", border: "none", borderRadius: 4,
                color: "#fff", cursor: "pointer", padding: "2px 4px",
                display: "flex", alignItems: "center",
              }}
            >
              <X size={12} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
