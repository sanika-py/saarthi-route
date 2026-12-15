import { useCallback } from "react";
import { useAuth } from "@clerk/react";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const apiErrorMessage = (err) => err?.response?.data?.error?.message || err?.message || "Request failed";

export const useApi = () => {
  const { getToken } = useAuth();
  return useCallback(
    async (method, path, data) => {
      const token = await getToken();
      const res = await axios({ method, url: `${API}${path}`, data, headers: { Authorization: `Bearer ${token}` } });
      return res.data;
    },
    [getToken],
  );
};
