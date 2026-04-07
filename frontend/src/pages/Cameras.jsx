import { motion } from "framer-motion";
import { Camera, MapPin, VideoOff } from "lucide-react";

export default function Cameras() {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }}>
      <div className="page-header">
        <div>
          <h1>Camera Networks</h1>
          <p>Manage RTSP Feeds and hardware configurations</p>
        </div>
      </div>
      
      <div className="grid-3">
        {/* Placeholder Cameras */}
        {[1, 2, 3, 4, 5, 6].map(i => (
          <div key={i} className="card camera-card" style={{ padding: 0 }}>
            <div className="camera-feed">
              <Camera size={24} style={{ color: "var(--txt-dim)", zIndex: 20 }} />
              <div className="camera-scanline" />
              <div className="camera-grid-overlay" />
            </div>
            <div className="card-pad">
              <div className="flex justify-between items-center mb-8">
                <span className="card-title">CAM-{100 + i}</span>
                <span className="badge badge-live">LIVE</span>
              </div>
              <div className="txt-dim flex items-center gap-6" style={{ fontSize: 11 }}>
                <MapPin size={11} /> Intersection {i * 4}
              </div>
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
}
