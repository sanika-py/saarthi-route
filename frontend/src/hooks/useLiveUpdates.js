import { useEffect, useState } from "react";
import { useAuth } from "@clerk/react";
import { useQueryClient } from "@tanstack/react-query";

const WS_URL = `${process.env.REACT_APP_BACKEND_URL.replace(/^http/, "ws")}/api/ws`;
const REFRESH_KEYS = [["incidents"], ["incident"], ["candidates"], ["timeline"], ["summary"], ["hospital-requests"], ["ambulance"], ["evidence"]];

// WebSocket push; if the socket is down, poll every 3 s until it reconnects.
export const useLiveUpdates = () => {
  const { getToken } = useAuth();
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
      const token = await getToken();
      if (closed) return;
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
    };
    connect();
    return () => {
      closed = true;
      clearInterval(poll);
      clearTimeout(retry);
      if (ws) ws.close();
    };
  }, [getToken, qc]);
  return status;
};

export const LiveIndicator = ({ status }) => (
  <span className="inline-flex items-center gap-2 text-sa-caption text-sa-muted-strong" data-testid="live-indicator" data-status={status}>
    <span className={`h-2 w-2 rounded-full ${status === "live" ? "bg-sa-ink" : "border border-sa-ink"}`} aria-hidden="true" />
    {status === "live" ? "Live updates" : status === "polling" ? "Reconnecting · refreshing every 3 s" : "Connecting"}
  </span>
);
