const API_BASE = import.meta.env.VITE_API_URL || "/api";

export function getAccessToken(): string | null {
  return localStorage.getItem("rw_access_token");
}

export function setTokens(access: string, refresh?: string) {
  localStorage.setItem("rw_access_token", access);
  if (refresh) localStorage.setItem("rw_refresh_token", refresh);
}

export function clearTokens() {
  localStorage.removeItem("rw_access_token");
  localStorage.removeItem("rw_refresh_token");
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (res.status === 401 && localStorage.getItem("rw_refresh_token")) {
    const refreshRes = await fetch(`${API_BASE}/auth/token/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: localStorage.getItem("rw_refresh_token") }),
    });
    if (refreshRes.ok) {
      const data = await refreshRes.json();
      setTokens(data.access, data.refresh);
      headers["Authorization"] = `Bearer ${data.access}`;
      res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    } else {
      clearTokens();
    }
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      message =
        errData.detail ||
        (typeof errData === "object"
          ? Object.values(errData).flat().join(" ")
          : message);
    } catch {
      // ignore JSON parse error
    }
    throw new Error(message);
  }

  if (res.status === 204) return {} as T;
  return res.json();
}
