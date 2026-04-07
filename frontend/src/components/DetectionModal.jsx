import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  X, Download, FileText, AlertTriangle, CheckCircle,
  Car, Shield, User, ShieldAlert, Activity, Clock,
  Phone, MapPin, CreditCard, Wrench, Leaf, Tag,
} from "lucide-react";
import { generateChallan } from "../utils/api";

const STATUS_MAP = {
  stolen:    { cls: "badge-stolen",    text: "STOLEN VEHICLE"   },
  major:     { cls: "badge-major",     text: "MAJOR VIOLATION"  },
  minor:     { cls: "badge-minor",     text: "MINOR VIOLATION"  },
  clear:     { cls: "badge-clear",     text: "CLEARED"          },
  resolved:  { cls: "badge-resolved",  text: "RESOLVED"         },
  watchlist: { cls: "badge-watchlist", text: "WATCHLISTED"      },
};

const URGENCY_COLOR = {
  CRITICAL: "var(--red)",
  SEVERE:   "var(--orange)",
  HIGH:     "var(--yellow)",
  MEDIUM:   "var(--blue)",
  LOW:      "var(--txt-dim)",
  CLEAR:    "var(--green)",
};

function InfoRow({ label, value, color, chip }) {
  return (
    <div className="info-row">
      <span className="info-label">{label}</span>
      {chip
        ? <span className={`status-chip ${chip}`}>{value ?? "—"}</span>
        : <span className="info-value" style={color ? { color } : {}}>{value ?? "—"}</span>
      }
    </div>
  );
}

function Section({ title, icon, children, accent }) {
  return (
    <div className="vehicle-info-section" style={accent ? { borderLeftColor: accent, borderLeftWidth: 2 } : {}}>
      <div className="vehicle-info-section-title">
        {icon}
        {title}
      </div>
      {children}
    </div>
  );
}

function StatusChip({ valid, validText, invalidText }) {
  return valid
    ? <span className="status-chip chip-valid"><CheckCircle size={11} /> {validText || "Valid"}</span>
    : <span className="status-chip chip-invalid"><AlertTriangle size={11} /> {invalidText || "Invalid / Expired"}</span>;
}

export default function DetectionModal({ detection: d, onClose }) {
  const [loadingPdf, setLoadingPdf] = useState(false);
  const [pdfError, setPdfError]     = useState(null);
  const [activeTab, setActiveTab]   = useState("detection");

  const badge = STATUS_MAP[d.status] || STATUS_MAP.clear;
  const vr    = d.vehicle_record;
  const tabs  = ["detection", ...(vr ? ["vehicle", "owner", "compliance"] : []),
                 ...(d.is_stolen || d.violation ? ["action"] : [])];

  const downloadChallan = async () => {
    setLoadingPdf(true); setPdfError(null);
    try {
      const res  = await generateChallan(d.id);
      const b64  = res.data.pdf_b64;
      const blob = new Blob([Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))],
                            { type: "application/pdf" });
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement("a");
      a.href     = url;
      a.download = `echallan_${res.data.challan_number}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setPdfError("Failed to generate challan. Try again.");
    } finally {
      setLoadingPdf(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <motion.div
        className="modal"
        style={{ maxWidth: 640 }}
        onClick={(e) => e.stopPropagation()}
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 20 }}
        transition={{ type: "spring", stiffness: 380, damping: 30 }}
      >
        {/* ── Header ─────────────────────────────────────────── */}
        <div className="modal-header">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
              <div className="plate-display">{d.plate}</div>
              <span className={`badge ${badge.cls}`}>{badge.text}</span>
            </div>
            {vr && (
              <div style={{ fontSize: 13, color: "var(--txt)", fontWeight: 600 }}>
                {[vr.year, vr.make, vr.model, vr.variant].filter(Boolean).join(" ")}
                {vr.color && <span style={{ color: "var(--txt-dim)" }}> · {vr.color}</span>}
              </div>
            )}
            <div style={{ fontSize: 11, color: "var(--txt-dim)", marginTop: 3 }}>
              {d.country_name && `${d.country_name} · `}
              {d.vehicle_type}
              {" · "}
              <span style={{ color: URGENCY_COLOR[d.urgency] || "inherit" }}>
                {d.urgency}
              </span>
            </div>
          </div>
          <button className="btn btn-ghost btn-icon" onClick={onClose}><X size={18} /></button>
        </div>

        {/* ── Plate crop ───────────────────────────────────────── */}
        {d.plate_crop_b64 && (
          <div style={{ marginBottom: 16, textAlign: "center" }}>
            <img
              src={`data:image/jpeg;base64,${d.plate_crop_b64}`}
              alt={d.plate}
              style={{
                maxHeight: 72, maxWidth: "100%",
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--border2)",
                background: "#fff", padding: 4,
                boxShadow: "0 4px 16px rgba(0,0,0,0.4)",
              }}
            />
          </div>
        )}

        {/* ── Tabs ─────────────────────────────────────────────── */}
        <div className="tabs" style={{ marginBottom: 16 }}>
          {tabs.map((t) => (
            <button key={t} className={`tab ${activeTab === t ? "active" : ""}`}
              onClick={() => setActiveTab(t)}>
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.2 }}
          >

            {/* ── Detection tab ──────────────────────────────────── */}
            {activeTab === "detection" && (
              <Section title="Detection Details" icon={<Activity size={13} />}>
                <InfoRow label="Plate" value={d.plate} color="var(--txt-bright)" />
                <InfoRow label="Valid Format"
                  value={d.is_valid_plate ? "Confirmed ✓" : "Unconfirmed"}
                  color={d.is_valid_plate ? "var(--green)" : "var(--orange)"} />
                <InfoRow label="Vehicle Type" value={d.vehicle_type} />
                <InfoRow label="Detection Conf"
                  value={`${(d.detection_conf * 100).toFixed(1)}%`}
                  color={d.detection_conf > 0.75 ? "var(--green)" : "var(--orange)"} />
                <InfoRow label="OCR Confidence"
                  value={`${(d.ocr_conf * 100).toFixed(1)}%`}
                  color={d.ocr_conf > 0.80 ? "var(--green)" : d.ocr_conf > 0.60 ? "var(--orange)" : "var(--red)"} />
                <InfoRow label="DB Lookup" value={`${d.hash_lookup_ns.toLocaleString()} ns`} />
                <InfoRow label="Priority" value={`P${d.priority} — ${d.urgency}`}
                  color={URGENCY_COLOR[d.urgency]} />
                <InfoRow label="Country" value={[d.country_name, d.continent].filter(Boolean).join(" · ") || "Unknown"} />
                <InfoRow label="Source" value={d.source} />
                <InfoRow label="Timestamp" value={new Date(d.timestamp).toLocaleString("en-IN")} />
              </Section>
            )}

            {/* ── Vehicle tab ────────────────────────────────────── */}
            {activeTab === "vehicle" && vr && (
              <>
                <Section title="Vehicle Specifications" icon={<Car size={13} />}>
                  <InfoRow label="Make & Model" value={[vr.make, vr.model].filter(Boolean).join(" ")} />
                  <InfoRow label="Variant" value={vr.variant} />
                  <InfoRow label="Year" value={vr.year} />
                  <InfoRow label="Body Type" value={vr.body_type} />
                  <InfoRow label="Colour" value={vr.color} />
                  <InfoRow label="Fuel Type" value={vr.fuel_type} />
                  <InfoRow label="Engine" value={vr.engine_cc ? `${vr.engine_cc} cc` : "N/A"} />
                  <InfoRow label="Transmission" value={vr.transmission} />
                  <InfoRow label="Emission Class" value={vr.emission_class} />
                </Section>
                <Section title="Registration" icon={<Tag size={13} />}>
                  <InfoRow label="Registered Since" value={vr.registration_date} />
                  <InfoRow label="Reg. Expiry" value={vr.registration_expiry} />
                  <InfoRow label="Chassis No." value={vr.chassis_number} />
                  <InfoRow label="Engine No." value={vr.engine_number} />
                </Section>
              </>
            )}

            {/* ── Owner tab ──────────────────────────────────────── */}
            {activeTab === "owner" && vr && (
              <Section title="Registered Owner" icon={<User size={13} />}>
                <InfoRow label="Full Name" value={vr.owner_name} color="var(--txt-bright)" />
                <InfoRow label="Phone" value={vr.owner_phone} />
                <InfoRow label="Email" value={vr.owner_email} />
                <InfoRow label="Address" value={vr.owner_address} />
                <InfoRow label="National ID / DL" value={vr.owner_nid} />
                <InfoRow label="Country" value={vr.country_name} />
              </Section>
            )}

            {/* ── Compliance tab ────────────────────────────────── */}
            {activeTab === "compliance" && vr && (
              <>
                <Section title="Insurance" icon={<Shield size={13} />} accent={vr.insurance_valid ? "var(--green)" : "var(--red)"}>
                  <div className="flex items-center gap-8 mb-8">
                    <StatusChip valid={vr.insurance_valid} validText="Active" invalidText="Lapsed / Expired" />
                  </div>
                  <InfoRow label="Company" value={vr.insurance_company} />
                  <InfoRow label="Policy No." value={vr.insurance_policy} />
                  <InfoRow label="Expiry" value={vr.insurance_expiry}
                    color={vr.insurance_valid ? "var(--green)" : "var(--red)"} />
                </Section>

                <Section title="MOT / Fitness Certificate" icon={<Wrench size={13} />} accent={vr.mot_valid ? "var(--green)" : "var(--red)"}>
                  <div className="flex items-center gap-8 mb-8">
                    <StatusChip valid={vr.mot_valid} validText="Valid" invalidText="Expired — Vehicle unfit for road" />
                  </div>
                  <InfoRow label="MOT / FC Expiry" value={vr.mot_expiry}
                    color={vr.mot_valid ? "var(--green)" : "var(--red)"} />
                  {vr.fitness_cert_expiry && <InfoRow label="Fitness Cert. Expiry" value={vr.fitness_cert_expiry} />}
                </Section>

                <Section title="Road Tax & Emissions" icon={<Leaf size={13} />} accent={vr.tax_paid ? "var(--green)" : "var(--red)"}>
                  <div className="flex items-center gap-8 mb-8">
                    <StatusChip valid={vr.tax_paid} validText="Tax Paid" invalidText="Tax Overdue" />
                  </div>
                  <InfoRow label="Tax Due Date" value={vr.tax_due_date}
                    color={vr.tax_paid ? "var(--green)" : "var(--red)"} />
                  <InfoRow label="Emission Class" value={vr.emission_class} />
                  <InfoRow label="Modifications" value={vr.has_modifications ? "Yes — Declared" : "None declared"} />
                </Section>
              </>
            )}

            {/* ── Action tab ─────────────────────────────────────── */}
            {activeTab === "action" && (
              <>
                {d.is_stolen && d.stolen && (
                  <Section title="STOLEN VEHICLE — FIR Details" icon={<ShieldAlert size={13} />} accent="var(--red)">
                    <InfoRow label="Owner"          value={d.stolen.owner} color="var(--txt-bright)" />
                    <InfoRow label="Contact"        value={d.stolen.phone} />
                    <InfoRow label="Address"        value={d.stolen.address} />
                    <InfoRow label="FIR Case"       value={d.stolen.case_id} color="var(--red)" />
                    <InfoRow label="Police Station" value={d.stolen.police_station} />
                    <InfoRow label="Report Date"    value={d.stolen.report_date} />
                    <InfoRow label="Description"    value={d.stolen.vehicle_description} />
                    {d.stolen.reward_amount > 0 && (
                      <InfoRow label="Reward"
                        value={`₹${d.stolen.reward_amount.toLocaleString("en-IN")}`}
                        color="var(--green)" />
                    )}
                  </Section>
                )}

                {d.is_watchlisted && d.watchlist_entry && (
                  <Section title="WATCHLIST ALERT" icon={<Shield size={13} />} accent="var(--purple)">
                    <InfoRow label="Category" value={d.watchlist_entry.category?.toUpperCase()} color="var(--purple)" />
                    <InfoRow label="Reason"   value={d.watchlist_entry.reason} />
                    <InfoRow label="Priority" value={`P${d.watchlist_entry.priority}`} />
                    {d.watchlist_entry.notes && (
                      <div style={{ marginTop: 8, padding: "8px 10px", background: "rgba(124,58,237,0.08)",
                                   borderRadius: "var(--radius-xs)", fontSize: 11, color: "var(--txt)" }}>
                        {d.watchlist_entry.notes}
                      </div>
                    )}
                  </Section>
                )}

                {d.violation && (
                  <Section title="Traffic Violation" icon={<AlertTriangle size={13} />} accent="var(--orange)">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                      <span style={{ color: "var(--orange)", fontWeight: 700 }}>{d.violation.type}</span>
                      <span className="mono fw-800" style={{ color: "var(--orange)", fontSize: 18 }}>
                        ₹{d.violation.fine_amount.toLocaleString("en-IN")}
                      </span>
                    </div>
                    <InfoRow label="Section"     value={d.violation.section} />
                    <InfoRow label="Severity"    value={`${d.violation.severity} / 10`} />
                    <InfoRow label="Points"      value={`${d.violation.points || 0} demerit point(s)`} />
                    {d.violation.repeat_fine && (
                      <InfoRow label="Repeat Offence Fine"
                        value={`₹${d.violation.repeat_fine.toLocaleString("en-IN")}`}
                        color="var(--red)" />
                    )}
                    {d.violation.description && (
                      <div style={{ marginTop: 8, fontSize: 11, color: "var(--txt-dim)", lineHeight: 1.5 }}>
                        {d.violation.description}
                      </div>
                    )}
                  </Section>
                )}

                {/* Generate e-Challan */}
                <div className="flex gap-8" style={{ marginTop: 8 }}>
                  <button
                    className="btn btn-primary"
                    style={{ flex: 1 }}
                    onClick={downloadChallan}
                    disabled={loadingPdf || (!d.violation && !d.is_stolen)}
                  >
                    {loadingPdf
                      ? <><span className="spin">⟳</span> Generating…</>
                      : <><FileText size={14} /> Download e-Challan PDF</>
                    }
                  </button>
                  <button className="btn btn-outline" onClick={onClose}>Close</button>
                </div>
                {pdfError && (
                  <div style={{ marginTop: 8, color: "var(--red)", fontSize: 11 }}>{pdfError}</div>
                )}
                {(!d.violation && !d.is_stolen) && (
                  <div style={{ marginTop: 8, fontSize: 11, color: "var(--txt-dim)", textAlign: "center" }}>
                    No challan required — vehicle cleared.
                  </div>
                )}
              </>
            )}
          </motion.div>
        </AnimatePresence>

        {/* Default close button when not on action tab */}
        {activeTab !== "action" && (
          <div style={{ marginTop: 16, display: "flex", justifyContent: "flex-end" }}>
            <button className="btn btn-outline btn-sm" onClick={onClose}>Close</button>
          </div>
        )}
      </motion.div>
    </div>
  );
}
