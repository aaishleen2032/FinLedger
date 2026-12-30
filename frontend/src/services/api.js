import { store, notify } from "../store";
import axios from "axios";
import { useEffect, useState } from "react";
export const baseURL = import.meta.env.VITE_API_URL || "/api";
const api = axios.create({
  baseURL,
  withCredentials: true,
  headers: { "X-FinLedger": "1" },
  timeout: 20000,
});
let refreshing;
api.interceptors.response.use(
  (response) => {
    const { url, method } = response.config;
    if (
      method !== "get" &&
      /^\/(transactions|accounts|budgets|goals|loans|investments|payments|transfers|rules|scenarios)/.test(
        url,
      )
    )
      store.dispatch(
        notify(method === "delete" ? "Record deleted" : "Changes saved"),
      );
    if (response.data?.committed) store.dispatch(notify("Statement imported"));
    return response;
  },
  async (error) => {
    const req = error.config;
    if (
      error.response?.status === 401 &&
      req &&
      !req.retried &&
      !["/auth/login", "/auth/refresh", "/auth/signup"].includes(req.url)
    ) {
      req.retried = true;
      try {
        refreshing ??= api.post("/auth/refresh").finally(() => {
          refreshing = null;
        });
        await refreshing;
        return api(req);
      } catch (e) {
        if (e.response?.status === 401)
          window.dispatchEvent(new Event("signedout"));
        throw e;
      }
    }
    throw error;
  },
);
export const message = (error) =>
  typeof error.response?.data?.detail === "string"
    ? error.response.data.detail
    : "Could not reach FinLedger. Please try again.";
export function useData(url, refresh = 0) {
  const [state, set] = useState({});
  useEffect(() => {
    if (!url) return;
    let cancelled = false;
    api
      .get(url)
      .then(({ data }) => {
        if (!cancelled) set({ url, refresh, data });
      })
      .catch((e) => {
        if (!cancelled) set({ url, refresh, error: message(e) });
      });
    return () => {
      cancelled = true;
    };
  }, [url, refresh]);
  return state.url === url && state.refresh === refresh ? state : {};
}
export default api;
