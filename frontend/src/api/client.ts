// AI 辅助生成，见根目录 README.md
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';
/** 后端静态资源的源；同源部署时为当前站点。 */
export const API_ORIGIN = new URL(BASE_URL, window.location.origin).origin;
const TOKEN_KEY = 'wf_access_token';

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (handler: () => void) => {
  onUnauthorized = handler;
};

async function request<T>(path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response: Response;
  try {
    response = await fetch(BASE_URL + path, {
      method: body === undefined ? 'GET' : 'POST',
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError('NETWORK_ERROR', '无法连接服务器', 0);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = data?.error;
    if (error?.code === 'UNAUTHORIZED') onUnauthorized();
    throw new ApiError(error?.code ?? 'INTERNAL_ERROR', error?.message ?? '请求失败', response.status);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body: unknown = {}) => request<T>(path, body),
};

export const errorMessage = (error: unknown) => (error instanceof Error ? error.message : '请求失败');
