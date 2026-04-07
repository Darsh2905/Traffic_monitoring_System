import { NavLink } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard, ScanLine, TriangleAlert, BarChart3,
  FileText, Search, Camera, Shield, List, Cpu,
} from "lucide-react";

const SECTIONS = [
  {
    label: "MONITORING",
    items: [
      { to: "/dashboard",     icon: <LayoutDashboard size={17} />, label: "Dashboard" },
      { to: "/detections",    icon: <ScanLine size={17} />,        label: "Detections" },
      { to: "/alerts",        icon: <TriangleAlert size={17} />,   label: "Alert Queue",  badge: "alerts" },
      { to: "/live",          icon: <Camera size={17} />,          label: "Live Monitor" },
    ],
  },
  {
    label: "INTELLIGENCE",
    items: [
      { to: "/vehicle-lookup", icon: <Search size={17} />,   label: "Vehicle Lookup" },
      { to: "/watchlist",      icon: <Shield size={17} />,   label: "Watchlist",      badge: "watch" },
    ],
  },
  {
    label: "INSIGHTS",
    items: [
      { to: "/analytics", icon: <BarChart3 size={17} />, label: "Analytics" },
      { to: "/reports",   icon: <FileText size={17} />,  label: "Reports" },
    ],
  },
];

export default function Sidebar({ collapsed, alertCount = 0, watchCount = 0 }) {
  const getBadge = (key) => {
    if (key === "alerts" && alertCount > 0)
      return <span className="nav-badge red">{alertCount > 99 ? "99+" : alertCount}</span>;
    if (key === "watch" && watchCount > 0)
      return <span className="nav-badge orange">{watchCount}</span>;
    return null;
  };

  return (
    <aside className={`sidebar ${collapsed ? "collapsed" : ""}`}>
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="logo-icon">
          <Cpu size={18} color="#fff" />
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -8 }}
              transition={{ duration: 0.2 }}
            >
              <div className="logo-text">ANPR Intelligence</div>
              <div className="logo-sub">Traffic Enforcement v3</div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Nav */}
      <nav className="sidebar-nav">
        {SECTIONS.map((sec) => (
          <div key={sec.label}>
            <div className="nav-section">{collapsed ? "·" : sec.label}</div>
            {sec.items.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
                title={collapsed ? item.label : undefined}
              >
                {item.icon}
                <AnimatePresence>
                  {!collapsed && (
                    <motion.span
                      className="nav-label"
                      initial={{ opacity: 0, width: 0 }}
                      animate={{ opacity: 1, width: "auto" }}
                      exit={{ opacity: 0, width: 0 }}
                      transition={{ duration: 0.2 }}
                    >
                      {item.label}
                    </motion.span>
                  )}
                </AnimatePresence>
                {!collapsed && item.badge && getBadge(item.badge)}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      {/* Footer */}
      <div className="sidebar-footer">
        {!collapsed && <div className="nav-section">SYSTEM</div>}
        <NavLink
          to="/cameras"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          title={collapsed ? "Cameras" : undefined}
        >
          <Camera size={17} />
          <AnimatePresence>
            {!collapsed && (
              <motion.span className="nav-label"
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                Cameras
              </motion.span>
            )}
          </AnimatePresence>
        </NavLink>
        <NavLink
          to="/database"
          className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
          title={collapsed ? "Database" : undefined}
        >
          <List size={17} />
          <AnimatePresence>
            {!collapsed && (
              <motion.span className="nav-label"
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                Database
              </motion.span>
            )}
          </AnimatePresence>
        </NavLink>
      </div>
    </aside>
  );
}
