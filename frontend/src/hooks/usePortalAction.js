import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";

const KEYS = ["hospital-requests", "candidates", "timeline", "summary", "ambulance"];

// Posts one reception action; on any outcome the affected views reload, so a STALE rejection shows the newer state.
export const usePortalAction = () => {
  const api = useApi();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(null);
  const run = async (key, path, body, success) => {
    setBusy(key);
    try {
      await api("post", path, body);
      toast.success(success);
      return true;
    } catch (e) {
      const code = e?.response?.data?.error?.code;
      toast.error(code === "STALE" ? "A newer response exists. The list has been refreshed; review it and respond again." : apiErrorMessage(e));
      return false;
    } finally {
      setBusy(null);
      KEYS.forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
    }
  };
  return { run, busy };
};
