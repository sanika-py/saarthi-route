import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuthBridge } from "../components/auth/DemoAuth";

const WS_BASE = process.env.REACT_APP_BACKEND_URL
  ? process.env.REACT_APP_BACKEND_URL.replace(/^http/, "ws")
  : `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;
const WS_URL = `${WS_BASE}/api/ws`;
const REFRESH_KEYS = [["incidents"], ["incident"], ["candidates"], ["timeline"], ["summary"], ["hospital-requests"], ["ambulance"], ["evidence"], ["verification"], ["proposals"], ["routing"]];

// WebSocket push; if the socket is down, poll every 3 s until it reconnects.
export const useLiveUpdates = () => {
  const { getWsToken } = useAuthBridge();
  const qc = useQueryClient();
  const [status, setStatus] = useState("connecting");

  useEffect(() => {
    let ws;
    let closed = false;
    let retry;
    const refresh = () => REFRESH_KEYS.forEach((k) => qc.invalidateQueries({ queryKey: k }));
    const poll = setInterval(() => {
      if (!ws || ws.readyState !== WebSocket.OPEN) refresh();
    }, 3000);
    const connect = async () => {
      const token = await getWsToken();
      if (closed) return;
      try {
        ws = new WebSocket(`${WS_URL}?token=${encodeURIComponent(token)}`);
        ws.onopen = () => setStatus("live");
        ws.onmessage = (m) => {
          const { type } = JSON.parse(m.data);
          if (type !== "hello" && type !== "pong") refresh();
        };
        ws.onclose = () => {
          if (closed) return;
          setStatus("polling");
          retry = setTimeout(connect, 3000);
        };
        ws.onerror = () => {
          if (!closed) setStatus("polling");
        };
      } catch {
        if (!closed) setStatus("polling");
      }
    };
    connect();
    return () => {
      closed = true;
      clearInterval(poll);
      clearTimeout(retry);
      if (ws) ws.close();
    };
  }, [getWsToken, qc]);
  return status;
};

export const LiveIndicator = ({ status }) => (
  <span className="inline-flex items-center gap-2 text-sa-caption text-sa-muted-strong" data-testid="live-indicator" data-status={status}>
    <span className={`h-2 w-2 rounded-full ${status === "live" ? "bg-sa-ink" : "border border-sa-ink"}`} aria-hidden="true" />
    {status === "live" ? "Live updates" : status === "polling" ? "Refreshing every 3 s" : "Connecting"}
  </span>
);
