import axios from "axios";

// In dev, Vite proxies /api -> http://127.0.0.1:8000 (see vite.config.js).
// If you set VITE_API_BASE_URL, we will use it (useful for production).
const baseURL = import.meta.env.VITE_API_BASE_URL || "";

export const api = axios.create({
  baseURL,
  timeout: 120_000,
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    // Browser CORS blocks often show up as "Network Error" with no response.
    if (!error?.response) {
      const target = baseURL || "Vite dev proxy (/api → http://127.0.0.1:8000)";
      const hint = `Cannot reach backend API (${target}). Make sure Django is running on port 8000.`;
      error.message = error.message ? `${error.message} — ${hint}` : hint;
    }
    return Promise.reject(error);
  },
);
