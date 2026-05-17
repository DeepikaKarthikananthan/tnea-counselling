import axios from "axios";

const baseURL = process.env.NEXT_PUBLIC_API_URL;

if (!baseURL) {
  console.warn("NEXT_PUBLIC_API_URL is not set — API calls will fail until it is configured.");
}

export const apiClient = axios.create({
  baseURL: baseURL ?? "http://127.0.0.1:8000",
  timeout: 15_000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      console.error("API error", error.response?.status, error.response?.data ?? error.message);
    } else {
      console.error("Unknown API error", error);
    }
    return Promise.reject(error);
  },
);
