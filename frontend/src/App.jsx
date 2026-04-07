import { Routes, Route, Navigate } from "react-router-dom";
import { useState } from "react";
import Sidebar       from "./components/Sidebar";
import Header        from "./components/Header";
import Dashboard     from "./pages/Dashboard";
import LiveMonitor   from "./pages/LiveMonitor";
import Detections    from "./pages/Detections";
import AlertQueue    from "./pages/AlertQueue";
import Analytics     from "./pages/Analytics";
import Reports       from "./pages/Reports";
import VehicleLookup from "./pages/VehicleLookup";
import Cameras       from "./pages/Cameras";
import Database      from "./pages/Database";

export default function App() {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="shell">
      <Sidebar collapsed={collapsed} />

      <div className={`main-area ${collapsed ? "collapsed" : ""}`}>
        <Header collapsed={collapsed} onToggle={() => setCollapsed(c => !c)} />

        <div className="page-content">
          <Routes>
            <Route path="/"           element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard"  element={<Dashboard />} />
            <Route path="/live"       element={<LiveMonitor />} />
            <Route path="/detections" element={<Detections />} />
            <Route path="/alerts"     element={<AlertQueue />} />
            <Route path="/analytics"  element={<Analytics />} />
            <Route path="/reports"    element={<Reports />} />
            <Route path="/vehicle-lookup"   element={<VehicleLookup />} />
            <Route path="/watchlist"  element={<Navigate to="/alerts" replace />} />
            <Route path="/cameras"    element={<Cameras />} />
            <Route path="/database"   element={<Database />} />
            <Route path="*"           element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}
