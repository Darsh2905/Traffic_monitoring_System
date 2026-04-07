import { Menu, Search, Bell, Wifi, WifiOff, Settings } from "lucide-react";
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";

export default function Header({ onToggle, alertCount = 0 }) {
  const [search, setSearch] = useState("");
  const [connected, setConnected] = useState(true);
  const navigate = useNavigate();

  // Check backend health periodically
  useEffect(() => {
    const check = async () => {
      try {
        const r = await fetch("/api/health");
        setConnected(r.ok);
      } catch {
        setConnected(false);
      }
    };
    check();
    const id = setInterval(check, 30_000);
    return () => clearInterval(id);
  }, []);

  const handleSearch = (e) => {
    if (e.key === "Enter" && search.trim()) {
      // If looks like a plate, go to vehicle lookup; else go to detections search
      const val = search.trim().toUpperCase().replace(/\s+/g, "");
      if (val.length >= 4 && /^[A-Z0-9]+$/.test(val)) {
        navigate(`/vehicle-lookup?plate=${encodeURIComponent(val)}`);
      } else {
        navigate(`/detections?search=${encodeURIComponent(search.trim())}`);
      }
      setSearch("");
    }
  };

  return (
    <header className="topbar">
      <button className="topbar-toggle" onClick={onToggle} aria-label="Toggle sidebar">
        <Menu size={18} />
      </button>

      <div className="search-bar">
        <Search size={14} />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onKeyDown={handleSearch}
          placeholder="Search plate, run lookup… (Enter to search)"
        />
      </div>

      <div className="topbar-actions">
        <div className="live-pill">
          <span className="live-dot" />
          LIVE
        </div>

        <div
          className="icon-btn"
          title={`Alerts (${alertCount})`}
          onClick={() => navigate("/alerts")}
          style={{ cursor: "pointer" }}
        >
          <Bell size={15} />
          {alertCount > 0 && <span className="badge-dot" />}
        </div>

        <div className="icon-btn" title={connected ? "Backend connected" : "Backend offline"}>
          {connected
            ? <Wifi  size={15} style={{ color: "var(--green)" }} />
            : <WifiOff size={15} style={{ color: "var(--red)" }} />
          }
        </div>

        <button
          className="icon-btn"
          title="Settings"
          onClick={() => {}}
          style={{ border: "none" }}
        >
          <Settings size={15} />
        </button>

        <div className="avatar" title="Officer">OF</div>
      </div>
    </header>
  );
}
