const API_BASE = process.env.REACT_APP_API_BASE_URL || "http://127.0.0.1:8000";
const TOKEN_KEY = "klb_lms_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token, remember = false) {
  clearToken();
  if (!token) return;
  if (remember) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    sessionStorage.setItem(TOKEN_KEY, token);
  }
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
}

function toQuery(params) {
  if (!params) return "";
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    if (Array.isArray(value)) {
      value.forEach((item) => {
        if (item !== undefined && item !== null && item !== "") search.append(key, item);
      });
      return;
    }
    search.append(key, value);
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

function formatErrorDetail(data) {
  if (!data) return null;
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return data.join(" ");
  if (data.detail) return Array.isArray(data.detail) ? data.detail.join(" ") : String(data.detail);
  if (data.error) return String(data.error);
  if (typeof data === "object") {
    const parts = Object.entries(data)
      .filter(([key]) => key !== "status")
      .map(([key, value]) => {
        const label = key === "non_field_errors" ? "" : `${key.replace(/_/g, " ")}: `;
        const text = Array.isArray(value) ? value.join(" ") : typeof value === "object" ? JSON.stringify(value) : String(value);
        return `${label}${text}`.trim();
      })
      .filter(Boolean);
    if (parts.length) return parts.join(" ");
  }
  return null;
}

async function parsePayload(response) {
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      return await response.json();
    } catch (error) {
      return null;
    }
  }
  try {
    const text = await response.text();
    return text || null;
  } catch (error) {
    return null;
  }
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  const isFormData = options.body instanceof FormData;

  if (token) headers.set("Authorization", `Token ${token}`);
  if (options.body && !isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (!headers.has("Accept")) headers.set("Accept", "application/json, text/csv, */*");

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch (error) {
    const networkError = new Error("We could not reach the server. Check your connection and try again.");
    networkError.status = 0;
    throw networkError;
  }

  if (response.status === 204) return null;

  const data = await parsePayload(response);
  if (!response.ok) {
    const detail =
      formatErrorDetail(data) ||
      "Something went wrong while completing your request. Try again. If the problem continues, contact support.";
    const error = new Error(detail);
    error.status = response.status;
    error.data = data;
    if (response.status === 401) {
      clearToken();
      window.dispatchEvent(new CustomEvent("klb:unauthorized", { detail: { message: detail } }));
    }
    throw error;
  }

  return data;
}

export async function download(path, filename = "download.csv") {
  const token = getToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Token ${token}`);
  const response = await fetch(`${API_BASE}${path}`, { headers });
  if (!response.ok) {
    const data = await parsePayload(response);
    const error = new Error(formatErrorDetail(data) || "The file could not be downloaded.");
    error.status = response.status;
    throw error;
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export const api = {
  get: (path, params) => request(`${path}${toQuery(params)}`),
  post: (path, body, options = {}) =>
    request(path, {
      method: "POST",
      body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
      ...options,
    }),
  put: (path, body) => request(path, { method: "PUT", body: JSON.stringify(body ?? {}) }),
  patch: (path, body) =>
    request(path, {
      method: "PATCH",
      body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
    }),
  delete: (path) => request(path, { method: "DELETE" }),
  download,
};

