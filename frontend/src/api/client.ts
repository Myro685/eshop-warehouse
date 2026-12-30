import type { Shortage } from "./types";

/** Chyba, kterou poslal server. Zpráva je česky a dá se rovnou ukázat. */
export class ApiError extends Error {
  shortages: Shortage[];

  constructor(message: string, shortages: Shortage[] = []) {
    super(message);
    this.shortages = shortages;
  }
}

type Params = Record<string, string | number | boolean | string[] | null | undefined>;

function withParams(path: string, params: Params): string {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === "") continue;
    for (const item of Array.isArray(value) ? value : [value]) query.append(key, String(item));
  }
  const text = query.toString();
  return text ? `${path}?${text}` : path;
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Server neodpovídá. Zkontrolujte připojení a zkuste to znovu.");
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(data?.message ?? "Něco se nepovedlo. Zkuste to znovu.", data?.shortages);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string, params: Params = {}) => request<T>("GET", withParams(path, params)),
  post: <T>(path: string, body: unknown = {}) => request<T>("POST", path, body),
  put: <T>(path: string, body: unknown) => request<T>("PUT", path, body),
  delete: (path: string) => request<void>("DELETE", path),
};
