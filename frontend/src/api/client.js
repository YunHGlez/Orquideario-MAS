function cookie(name) {
  return document.cookie
    .split("; ")
    .find((item) => item.startsWith(`${name}=`))
    ?.split("=")
    .slice(1)
    .join("=");
}

async function parseResponse(response) {
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "No fue posible completar la solicitud.");
    error.status = response.status;
    throw error;
  }
  return data;
}

async function request(path, options = {}, retry = true) {
  const method = options.method || "GET";
  const headers = { ...options.headers };
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (!["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    const csrf = cookie("csrf_access_token");
    if (csrf) headers["X-CSRF-TOKEN"] = decodeURIComponent(csrf);
  }

  const response = await fetch(path, {
    credentials: "include",
    ...options,
    headers,
  });

  const canRefresh =
    !path.endsWith("/login") && !path.endsWith("/refresh");
  if (response.status === 401 && retry && canRefresh) {
    const refreshCsrf = cookie("csrf_refresh_token");
    const refreshed = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "include",
      headers: refreshCsrf
        ? { "X-CSRF-TOKEN": decodeURIComponent(refreshCsrf) }
        : {},
    });
    if (refreshed.ok) return request(path, options, false);
  }
  return parseResponse(response);
}

export const api = {
  get: (path) => request(path),
  post: (path, data) =>
    request(path, { method: "POST", body: JSON.stringify(data) }),
  upload: (path, formData) =>
    request(path, { method: "POST", body: formData }),
  patch: (path, data) =>
    request(path, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (path) => request(path, { method: "DELETE" }),
};
