const API_URL = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/$/, '');
const TOKEN_KEY = 'ih_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export async function api(path, { method = 'GET', body, auth = true } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
  } catch {
    throw new Error(`Tidak dapat terhubung ke API (${API_URL}). Pastikan backend FastAPI sedang berjalan.`);
  }

  const payload = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && auth) setToken(null);
    const validationMessage = payload?.errors && Object.values(payload.errors).flat()[0];
    
    // Friendly messages for common error scenarios
    let friendlyMessage = validationMessage || payload?.message || `Permintaan gagal (${response.status}).`;
    if (response.status === 409 && path.startsWith('/items/') && method === 'DELETE') {
      friendlyMessage = 'Barang tidak bisa dihapus karena memiliki riwayat peminjaman yang sudah disetujui/dikembalikan. Silakan lihat menu Peminjaman untuk detailnya.';
    }
    
    const error = new Error(friendlyMessage);
    error.status = response.status;
    throw error;
  }
  return payload;
}

export function apiData(payload) {
  return payload?.data ?? [];
}
