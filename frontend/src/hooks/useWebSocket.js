import { useEffect, useRef, useCallback } from "react";

const WS_URL = (() => {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  const host  = import.meta.env.VITE_WS_HOST || window.location.host;
  return `${proto}://${host}/ws`;
})();

/**
 * Lightweight WebSocket hook.
 * @param {(msg: object) => void} onMessage  — called with parsed JSON payloads
 */
export default function useWebSocket(onMessage) {
  const ws      = useRef(null);
  const handler = useRef(onMessage);

  // Keep handler ref current without re-connecting
  useEffect(() => { handler.current = onMessage; }, [onMessage]);

  const connect = useCallback(() => {
    if (ws.current && ws.current.readyState < 2) return; // already open/connecting

    const socket = new WebSocket(WS_URL);

    socket.onopen = () => {
      console.log("[WS] connected");
      // Heartbeat every 25 s to keep nginx/cloudflare alive
      socket._ping = setInterval(() => {
        if (socket.readyState === 1) socket.send("ping");
      }, 25_000);
    };

    socket.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        handler.current?.(data);
      } catch {
        /* ignore non-JSON frames */
      }
    };

    socket.onclose = () => {
      console.log("[WS] closed — reconnecting in 3 s");
      clearInterval(socket._ping);
      setTimeout(connect, 3_000);
    };

    socket.onerror = () => socket.close();
    ws.current = socket;
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearInterval(ws.current?._ping);
      ws.current?.close();
    };
  }, [connect]);
}
