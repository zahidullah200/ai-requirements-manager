import axios from "axios";

const TOKEN_KEY = "requirements-token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api/",
  timeout: 30_000,
});

client.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) config.headers.Authorization = `Token ${token}`;
  return config;
});

/** Call `handler` when the server no longer accepts the saved token. */
export function onSessionExpired(handler) {
  const id = client.interceptors.response.use(undefined, (error) => {
    if (error.response?.status === 401 && tokenStore.get()) handler();
    return Promise.reject(error);
  });
  return () => client.interceptors.response.eject(id);
}

/** Turn any failed request into one sentence for the user. */
export function errorMessage(error) {
  if (error.code === "ECONNABORTED") return "The server took too long to answer. Please try again.";
  if (!error.response) return "The server cannot be reached. Check that the backend is running.";
  const { status, data } = error.response;
  if (status === 429) return "Too many requests. Please wait a little and try again.";
  if (data && typeof data === "object") {
    const first = Object.values(data).flat()[0];
    if (typeof first === "string") return first;
  }
  if (status === 502) return "The server cannot be reached. Check that the backend is running.";
  return "Something went wrong. Please try again.";
}

export default client;
