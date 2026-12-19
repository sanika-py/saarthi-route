import { useCallback } from "react";
import axios from "axios";
import { useAuthBridge } from "../components/auth/DemoAuth";

const API = `${process.env.REACT_APP_BACKEND_URL || ""}/api`;

export const apiErrorMessage = (err) => err?.response?.data?.error?.message || err?.message || "Request failed";

export const useApi = () => {
  const { getHeaders } = useAuthBridge();
  return useCallback(
    async (method, path, data) => {
      const headers = await getHeaders();
      const res = await axios({ method, url: `${API}${path}`, data, headers });
      return res.data;
    },
    [getHeaders],
  );
};
