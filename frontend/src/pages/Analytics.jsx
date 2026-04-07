import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  BarChart, Bar, PieChart, Pie, Cell, RadialBarChart, RadialBar,
  AreaChart, Area, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { RefreshCw } from "lucide-react";
import { fetchAnalytics, fetchStats } from "../utils/api";

const COLORS = ["#7C3AED","#06B6D4","#10B981","#F43F5E","#F59E0B","#EC4899","#3B82F6","#8B5CF6"];

function Tip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="custom-tooltip">
      {label && <div className="custom-tooltip-label">{label}</div>}
      {payload.map((p, i) => (
        <div key={i} className="custom-tooltip-item">
          <span style={{ width:8, height:8, borderRadius:2, background:p.color||"var(--purple)", display:"inline-block" }} />
          {p.name}:{" "}
          <strong>{typeof p.value === "number" && p.value > 1000
            ? `₹${p.value.toLocaleString("en-IN")}` : p.value}</strong>
        </div>
      ))}
    </div>
  );
}

export default function Analytics() {
  const [analytic, setAnalytic] = useState(null);
  const [stats,    setStats]    = useState(null);
  const [loading,  setLoading]  = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [a, s] = await Promise.all([fetchAnalytics(), fetchStats()]);
      setAnalytic(a.data);
      setStats(s.data);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  if (loading) {
    return (
      <div className="fade-in">
        <div className="page-header"><h1>Analytics</h1></div>
        <div className="grid-2">
          {Array.from({length:6}).map((_,i) => (
            <div key={i} style={{ height:220, borderRadius:14 }} className="skeleton" />
          ))}
        </div>
      </div>
    );
  }

  const viol      = analytic?.violation_breakdown || [];
  const status    = analytic?.status_breakdown    || [];
  const vehicle   = analytic?.vehicle_breakdown   || [];
  const timeline  = analytic?.timeline            || [];
  const country   = analytic?.country_breakdown   || [];
  const cameras   = analytic?.camera_stats        || [];
  const stolen    = analytic?.top_stolen          || [];

  const timelineData = Array.from({ length: 24 }, (_, h) => {
    const hr = `${String(h).padStart(2,"0")}:00`;
    const r  = timeline.find((t) => t.hour === hr);
    return { hour: hr, count: r?.count || 0 };
  });

  const severityData = viol.map((v, i) => ({
    name: v.type, value: v.count, severity: v.severity,
    fill: COLORS[i % COLORS.length],
  }));

  const containerV = { hidden:{}, show:{ transition:{ staggerChildren:0.08 } } };
  const itemV      = { hidden:{ opacity:0, y:16 }, show:{ opacity:1, y:0, transition:{duration:0.4} } };

  return (
    <motion.div variants={containerV} initial="hidden" animate="show">
      <motion.div variants={itemV} className="page-header">
        <div>
          <h1>Analytics</h1>
          <p>Comprehensive traffic intelligence insights · All time</p>
        </div>
        <button className="btn btn-outline btn-sm" onClick={load}>
          <RefreshCw size={13} /> Refresh
        </button>
      </motion.div>

      {/* Stats summary row */}
      {stats && (
        <motion.div variants={itemV} style={{
          display:"flex", gap:12, flexWrap:"wrap", marginBottom:24,
          padding:"14px 18px", background:"var(--card)", border:"1px solid var(--border)",
          borderRadius:"var(--radius)", alignItems:"center",
        }}>
          {[
            { label:"Total Scans",   v:stats.total_detections,         color:"var(--cyan)"   },
            { label:"Stolen Alerts", v:stats.total_stolen,             color:"var(--red)"    },
            { label:"Violations",    v:stats.total_violations,         color:"var(--orange)" },
            { label:"Fines Levied",  v:`₹${(stats.total_fines/1000).toFixed(1)}K`, color:"var(--green)" },
            { label:"Avg Accuracy",  v:`${(stats.avg_ocr_confidence*100).toFixed(1)}%`, color:"var(--purple)" },
            { label:"Cameras Online",v:stats.cameras_online,           color:"var(--cyan)"   },
          ].map((s) => (
            <div key={s.label} style={{ textAlign:"center", minWidth:90 }}>
              <div className="mono fw-800" style={{ fontSize:20, color:s.color }}>{s.v}</div>
              <div style={{ fontSize:10, color:"var(--txt-dim)" }}>{s.label}</div>
            </div>
          ))}
        </motion.div>
      )}

      {/* Row 1: Timeline + Violation bar */}
      <motion.div variants={itemV} className="grid-2 mb-20">
        <div className="card card-pad">
          <div className="card-title mb-4">Detection Timeline</div>
          <div className="card-sub mb-16">Hourly scan rate</div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={timelineData} margin={{ top:0, right:0, left:-22, bottom:0 }}>
              <defs>
                <linearGradient id="grad1" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#7C3AED" stopOpacity={0.4} />
                  <stop offset="100%" stopColor="#7C3AED" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="hour" tick={{ fontSize:9, fill:"var(--txt-dim)" }}
                tickLine={false} axisLine={false} interval={3} />
              <YAxis tick={{ fontSize:9, fill:"var(--txt-dim)" }} tickLine={false} axisLine={false} />
              <Tooltip content={<Tip />} />
              <Area dataKey="count" name="Detections" stroke="#7C3AED" strokeWidth={2}
                fill="url(#grad1)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-pad">
          <div className="card-title mb-4">Violation Breakdown</div>
          <div className="card-sub mb-16">By type · count &amp; total fines</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={viol} margin={{ top:0, right:0, left:-20, bottom:0 }}>
              <XAxis dataKey="type" tick={{ fontSize:8, fill:"var(--txt-dim)" }}
                tickLine={false} axisLine={false} />
              <YAxis tick={{ fontSize:9, fill:"var(--txt-dim)" }} tickLine={false} axisLine={false} />
              <Tooltip content={<Tip />} />
              <Bar dataKey="count" name="Count" fill="#F59E0B" radius={[3,3,0,0]} maxBarSize={24} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </motion.div>

      {/* Row 2: Vehicle type + Status + Country */}
      <motion.div variants={itemV} className="grid-3 mb-20">
        <div className="card card-pad">
          <div className="card-title mb-16">Vehicle Types</div>
          <ResponsiveContainer width="100%" height={180}>
            <PieChart>
              <Pie data={vehicle.length ? vehicle : [{ type:"None",count:1 }]}
                dataKey="count" nameKey="type" cx="50%" cy="50%"
                innerRadius={42} outerRadius={68} strokeWidth={2} stroke="var(--card)">
                {(vehicle.length ? vehicle : [{type:"None"}]).map((_,i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip content={<Tip />} />
              <Legend iconType="circle" iconSize={8}
                formatter={(v) => <span style={{ fontSize:10, color:"var(--txt-dim)" }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-pad">
          <div className="card-title mb-16">Alert Status</div>
          <ResponsiveContainer width="100%" height={180}>
            <PieChart>
              <Pie data={status.length ? status : [{status:"None",count:1}]}
                dataKey="count" nameKey="status" cx="50%" cy="50%"
                outerRadius={68} strokeWidth={2} stroke="var(--card)">
                {(status.length ? status : [{status:"None"}]).map((e,i) => (
                  <Cell key={i} fill={
                    e.status==="stolen"?"#F43F5E":
                    e.status==="major"?"#F59E0B":
                    e.status==="minor"?"#3B82F6":
                    e.status==="clear"?"#10B981":
                    e.status==="watchlist"?"#7C3AED":"#4A5D7A"
                  } />
                ))}
              </Pie>
              <Tooltip content={<Tip />} />
              <Legend iconType="circle" iconSize={8}
                formatter={(v) => <span style={{ fontSize:10, color:"var(--txt-dim)" }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-pad">
          <div className="card-title mb-16">Countries Detected</div>
          <div style={{ maxHeight:180, overflowY:"auto" }}>
            {country.slice(0,10).map((c, i) => {
              const max = Math.max(...country.map((x)=>x.count));
              return (
                <div key={c.country} style={{ marginBottom:8 }}>
                  <div className="flex justify-between" style={{ fontSize:11, marginBottom:3 }}>
                    <span className="txt-bright">{c.country}</span>
                    <span className="mono txt-dim">{c.count}</span>
                  </div>
                  <div className="progress-bar" style={{ height:3 }}>
                    <div className="progress-fill" style={{
                      width:`${max?(c.count/max)*100:0}%`,
                      background:COLORS[i % COLORS.length],
                    }} />
                  </div>
                </div>
              );
            })}
            {!country.length && <div className="txt-dim fs-11">No country data yet.</div>}
          </div>
        </div>
      </motion.div>

      {/* Row 3: Severity radial + Fines bar + Cameras */}
      <motion.div variants={itemV} className="grid-2 mb-20">
        <div className="card card-pad">
          <div className="card-title mb-4">Violation Severity Radar</div>
          <div className="card-sub mb-16">Severity score vs detection count</div>
          <ResponsiveContainer width="100%" height={200}>
            <RadialBarChart cx="50%" cy="50%" innerRadius={20} outerRadius={90}
              data={severityData} startAngle={180} endAngle={-180}>
              <RadialBar minAngle={5} dataKey="value" background={{ fill:"rgba(255,255,255,0.03)" }}
                label={{ position:"insideStart", fill:"var(--txt-dim)", fontSize:9 }} />
              <Tooltip content={<Tip />} />
              <Legend iconType="circle" iconSize={8}
                formatter={(v) => <span style={{ fontSize:10, color:"var(--txt-dim)" }}>{v}</span>} />
            </RadialBarChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-pad">
          <div className="card-title mb-4">Fine Revenue by Category</div>
          <div className="card-sub mb-16">Total fines levied (₹)</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={viol} margin={{ top:0, right:0, left:0, bottom:0 }}>
              <XAxis dataKey="type" tick={{ fontSize:8, fill:"var(--txt-dim)" }}
                tickLine={false} axisLine={false} />
              <YAxis tick={{ fontSize:9, fill:"var(--txt-dim)" }} tickLine={false} axisLine={false} />
              <Tooltip content={<Tip />} />
              <Bar dataKey="total_fines" name="Fines (₹)" fill="#10B981" radius={[3,3,0,0]} maxBarSize={24} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </motion.div>

      {/* Camera stats + Top stolen */}
      <motion.div variants={itemV} className="grid-2 mb-20">
        {cameras.length > 0 && (
          <div className="card card-pad">
            <div className="card-title mb-12">Camera Performance</div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Camera</th>
                  <th>Status</th>
                  <th>Detections Today</th>
                </tr>
              </thead>
              <tbody>
                {cameras.map((c) => (
                  <tr key={c.id}>
                    <td style={{ fontSize:12 }}>{c.name}</td>
                    <td><span className={`badge badge-${c.status}`}>{c.status.toUpperCase()}</span></td>
                    <td className="mono txt-bright">{c.detections_today}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {stolen.length > 0 && (
          <div className="card card-pad">
            <div className="card-title mb-12">Top Wanted Vehicles</div>
            <table className="data-table">
              <thead>
                <tr><th>Plate</th><th>Owner</th><th>FIR</th><th>Description</th></tr>
              </thead>
              <tbody>
                {stolen.map((s) => (
                  <tr key={s.case_id}>
                    <td className="mono fw-700 txt-bright" style={{ fontSize:12 }}>{s.plate}</td>
                    <td style={{ fontSize:11 }}>{s.owner}</td>
                    <td className="mono txt-dim" style={{ fontSize:10 }}>{s.case_id}</td>
                    <td style={{ fontSize:10, color:"var(--txt-dim)" }}>{s.description || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </motion.div>
    </motion.div>
  );
}
