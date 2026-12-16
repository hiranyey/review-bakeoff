function toQuery(params = {}) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !headers.has("content-type")) {
    headers.set("content-type", "application/json");
  }
  const response = await fetch(path, { ...options, headers });
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = body?.detail;
    let message = `Request failed (${response.status})`;
    if (typeof detail === "string") message = detail;
    else if (Array.isArray(detail) && detail[0]?.msg) message = detail[0].msg;
    throw new Error(message);
  }
  return body;
}

export const api = {
  articles(params) {
    return request("/api/articles" + toQuery(params));
  },
  article(id) {
    return request(`/api/articles/${id}`);
  },
  createArticle(payload) {
    return request("/api/articles", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateArticle(id, payload) {
    return request(`/api/articles/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  deleteArticle(id) {
    return request(`/api/articles/${id}`, { method: "DELETE" });
  },
  tags() {
    return request("/api/tags");
  },
  stats() {
    return request("/api/stats");
  },
};
