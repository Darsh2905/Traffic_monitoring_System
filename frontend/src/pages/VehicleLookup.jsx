import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search, Car, User, Shield, Wrench, Leaf, Tag,
  CheckCircle, AlertTriangle, Clock, MapPin,
} from "lucide-react";
import { lookupVehicle, fetchPlateHistory } from "../utils/api";

function StatusChip({ valid, validText, invalidText }) {
  return valid
    ? <span className="status-chip chip-valid"><CheckCircle size={11} /> {validText||"Valid"}</span>
    : <span className="status-chip chip-invalid"><AlertTriangle size={11} /> {invalidText||"Expired"}</span>;
}

function InfoRow({ label, value, color }) {
  return (
    <div className="info-row">
      <span className="info-label">{label}</span>
      <span className="info-value" style={color?{color}:{}}>{value??<span style={{color:"var(--txt-muted)"}}>—</span>}</span>
    </div>
  );
}

function Section({ title, icon, children, accent }) {
  return (
    <div className="vehicle-info-section" style={accent?{borderLeftColor:accent,borderLeftWidth:2}:{}}>
      <div className="vehicle-info-section-title">{icon}{title}</div>
      {children}
    </div>
  );
}

const URGENCY_CLR = {
  CRITICAL:"var(--red)", SEVERE:"var(--orange)", HIGH:"var(--yellow)",
  MEDIUM:"var(--blue)", LOW:"var(--txt-dim)", CLEAR:"var(--green)",
};

export default function VehicleLookup() {
  const [searchParams] = useSearchParams();
  const [query,    setQuery]    = useState(searchParams.get("plate") || "");
  const [vehicleRec, setVehicleRec] = useState(null);
  const [history,  setHistory]  = useState(null);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);

  const doSearch = async (plate) => {
    const q = (plate || query).toUpperCase().replace(/\s+/g,"");
    if (!q || q.length < 3) return;
    setLoading(true); setError(null); setVehicleRec(null); setHistory(null);
    try {
      const [vr, hist] = await Promise.allSettled([
        lookupVehicle(q),
        fetchPlateHistory(q),
      ]);
      if (vr.status === "fulfilled") setVehicleRec(vr.value.data);
      if (hist.status === "fulfilled") setHistory(hist.value.data);
      if (vr.status === "rejected" && hist.status === "rejected") {
        setError(`No data found for plate: ${q}`);
      }
    } catch {
      setError("Lookup failed. Check the backend.");
    } finally { setLoading(false); }
  };

  // Auto-search if plate param provided
  useEffect(() => {
    if (searchParams.get("plate")) doSearch(searchParams.get("plate"));
  }, []);

  const vr = vehicleRec;

  return (
    <motion.div initial={{ opacity:0 }} animate={{ opacity:1 }} transition={{ duration:0.3 }}>
      <div className="page-header">
        <div>
          <h1>Vehicle Lookup</h1>
          <p>Search any plate for full vehicle record, compliance status &amp; detection history</p>
        </div>
      </div>

      {/* Search bar */}
      <div className="card card-pad mb-24" style={{ maxWidth:560 }}>
        <div style={{ display:"flex", gap:10, alignItems:"center" }}>
          <div className="search-bar" style={{ flex:1, height:42, fontSize:15 }}>
            <Search size={16} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value.toUpperCase())}
              onKeyDown={(e) => e.key==="Enter" && doSearch()}
              placeholder="Enter plate number (e.g. KA01MF1234)"
              className="mono"
              style={{ fontSize:14, letterSpacing:".05em" }}
            />
          </div>
          <button className="btn btn-primary" onClick={() => doSearch()} disabled={loading}>
            {loading ? <span className="spin">⟳</span> : <Search size={14} />}
            {loading ? "Searching…" : "Lookup"}
          </button>
        </div>
        {error && (
          <div style={{ marginTop:10, fontSize:12, color:"var(--red)",
            background:"rgba(244,63,94,0.08)", padding:"8px 12px",
            borderRadius:"var(--radius-xs)", border:"1px solid rgba(244,63,94,0.2)" }}>
            {error}
          </div>
        )}
      </div>

      <AnimatePresence>
        {(vr || history) && !loading && (
          <motion.div
            initial={{ opacity:0, y:20 }}
            animate={{ opacity:1, y:0 }}
            exit={{ opacity:0 }}
            transition={{ duration:0.4 }}
          >
            {/* Hero header */}
            <div className="card card-pad mb-20" style={{
              background:"linear-gradient(135deg, #0D1040 0%, #1A1060 50%, #0A0F1E 100%)",
              border:"1px solid rgba(124,58,237,0.3)",
            }}>
              <div style={{ display:"flex", alignItems:"flex-start", justifyContent:"space-between", flexWrap:"wrap", gap:16 }}>
                <div>
                  <div className="plate-display" style={{ fontSize:28, marginBottom:8 }}>
                    {vr?.plate || history?.plate}
                  </div>
                  {vr && (
                    <div style={{ fontSize:16, fontWeight:700, color:"#fff", marginBottom:4 }}>
                      {[vr.year, vr.make, vr.model, vr.variant].filter(Boolean).join(" ")}
                    </div>
                  )}
                  {vr?.color && (
                    <div style={{ fontSize:12, color:"rgba(255,255,255,0.5)" }}>{vr.color}</div>
                  )}
                </div>
                {vr && (
                  <div style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
                    <StatusChip valid={vr.insurance_valid} validText="Insurance OK" invalidText="Insurance Expired" />
                    <StatusChip valid={vr.mot_valid}       validText="MOT Valid"    invalidText="MOT Expired" />
                    <StatusChip valid={vr.tax_paid}        validText="Tax Paid"     invalidText="Tax Overdue" />
                  </div>
                )}
              </div>
              {history && (
                <div style={{ marginTop:16, display:"flex", gap:24, flexWrap:"wrap" }}>
                  {[
                    { label:"Total Sightings", v:history.total_sightings, color:"var(--cyan)" },
                    { label:"FIR Status",      v:history.stolen_record ? "STOLEN — "+history.stolen_record : "Clear", color:history.stolen_record?"var(--red)":"var(--green)" },
                  ].map((s) => (
                    <div key={s.label}>
                      <div className="mono fw-800" style={{ fontSize:18, color:s.color }}>{s.v}</div>
                      <div style={{ fontSize:10, color:"rgba(255,255,255,0.4)" }}>{s.label}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="grid-2 mb-20">
              {/* Vehicle details */}
              {vr && (
                <div>
                  <Section title="Vehicle Specifications" icon={<Car size={13} />}>
                    <InfoRow label="Make"         value={vr.make} />
                    <InfoRow label="Model"        value={vr.model} />
                    <InfoRow label="Variant"      value={vr.variant} />
                    <InfoRow label="Year"         value={vr.year} />
                    <InfoRow label="Body Type"    value={vr.body_type} />
                    <InfoRow label="Colour"       value={vr.color} />
                    <InfoRow label="Fuel"         value={vr.fuel_type} />
                    <InfoRow label="Engine"       value={vr.engine_cc ? `${vr.engine_cc} cc` : null} />
                    <InfoRow label="Transmission" value={vr.transmission} />
                    <InfoRow label="Emission"     value={vr.emission_class} />
                  </Section>

                  <Section title="Registration" icon={<Tag size={13} />}>
                    <InfoRow label="Registered"   value={vr.registration_date} />
                    <InfoRow label="Expiry"        value={vr.registration_expiry} />
                    <InfoRow label="Chassis No."  value={vr.chassis_number} />
                    <InfoRow label="Engine No."   value={vr.engine_number} />
                    <InfoRow label="Country"      value={vr.country_name} />
                  </Section>
                </div>
              )}

              {/* Owner + Compliance */}
              {vr && (
                <div>
                  <Section title="Registered Owner" icon={<User size={13} />}>
                    <InfoRow label="Name"    value={vr.owner_name} color="var(--txt-bright)" />
                    <InfoRow label="Phone"   value={vr.owner_phone} />
                    <InfoRow label="Email"   value={vr.owner_email} />
                    <InfoRow label="Address" value={vr.owner_address} />
                    <InfoRow label="ID / DL" value={vr.owner_nid} />
                  </Section>

                  <Section title="Insurance" icon={<Shield size={13} />}
                    accent={vr.insurance_valid?"var(--green)":"var(--red)"}>
                    <div style={{ marginBottom:10 }}>
                      <StatusChip valid={vr.insurance_valid} validText="Active" invalidText="Lapsed" />
                    </div>
                    <InfoRow label="Company"  value={vr.insurance_company} />
                    <InfoRow label="Policy"   value={vr.insurance_policy} />
                    <InfoRow label="Expiry"   value={vr.insurance_expiry}
                      color={vr.insurance_valid?"var(--green)":"var(--red)"} />
                  </Section>

                  <Section title="MOT / Fitness &amp; Tax" icon={<Wrench size={13} />}
                    accent={vr.mot_valid?"var(--green)":"var(--red)"}>
                    <div style={{ marginBottom:10, display:"flex", gap:8 }}>
                      <StatusChip valid={vr.mot_valid} validText="MOT OK" invalidText="MOT Failed" />
                      <StatusChip valid={vr.tax_paid}  validText="Tax OK"  invalidText="Tax Overdue" />
                    </div>
                    <InfoRow label="MOT Expiry" value={vr.mot_expiry}
                      color={vr.mot_valid?"var(--green)":"var(--red)"} />
                    <InfoRow label="Tax Due"    value={vr.tax_due_date}
                      color={vr.tax_paid?"var(--green)":"var(--red)"} />
                    <InfoRow label="Emission"   value={vr.emission_class} />
                  </Section>
                </div>
              )}
            </div>

            {/* Detection history */}
            {history && history.sightings.length > 0 && (
              <div className="card" style={{ padding: 0 }}>
                <div style={{ padding:"12px 16px", borderBottom:"1px solid var(--border)" }}>
                  <div className="card-title">
                    <Clock size={13} style={{ marginRight:6, color:"var(--cyan)" }} />
                    Detection History
                    <span className="mono txt-dim" style={{ fontSize:11, marginLeft:8 }}>
                      {history.total_sightings} sighting(s)
                    </span>
                  </div>
                </div>
                <table className="data-table">
                  <thead>
                    <tr><th>Date / Time</th><th>Status</th><th>Urgency</th><th>OCR Conf.</th><th>Source</th><th>Country</th></tr>
                  </thead>
                  <tbody>
                    {history.sightings.map((s) => (
                      <tr key={s.id}>
                        <td className="mono txt-dim" style={{ fontSize:11 }}>
                          {new Date(s.timestamp).toLocaleString("en-IN", { hour12:false })}
                        </td>
                        <td><span className={`badge badge-${s.status}`} style={{ fontSize:9 }}>{s.status.toUpperCase()}</span></td>
                        <td style={{ fontSize:11, color:URGENCY_CLR[s.urgency]||"inherit", fontWeight:600 }}>{s.urgency}</td>
                        <td className="mono" style={{ fontSize:11 }}>{(s.ocr_conf*100).toFixed(1)}%</td>
                        <td style={{ fontSize:11 }}>{s.source}</td>
                        <td style={{ fontSize:11 }}>{s.country_name||"—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {history && history.sightings.length === 0 && (
              <div className="card">
                <div className="empty-state">
                  <Clock size={28} />
                  <p>No detection history yet</p>
                  <span>This plate has not been scanned through the system</span>
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Empty state */}
      {!loading && !vr && !history && !error && (
        <div className="card">
          <div className="empty-state" style={{ padding:"64px 24px" }}>
            <Search size={48} style={{ opacity:0.2 }} />
            <p>Enter a plate number to begin lookup</p>
            <span>Search for vehicle specs, owner details, insurance, MOT, tax &amp; detection history</span>
          </div>
        </div>
      )}
    </motion.div>
  );
}
