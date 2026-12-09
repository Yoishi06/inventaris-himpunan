# HMTI Inventory

Sistem peminjaman inventaris Himpunan Mahasiswa. Repository ini berisi frontend React/Vite di `frontend/` dan REST API **FastAPI (Python)** di `backend/` dengan database **MySQL**.

## Backend FastAPI

Prasyarat: Python 3.10+, pip, dan MySQL server.

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env dengan konfigurasi MySQL dan JWT_SECRET_KEY
uvicorn app.main:app --reload
```

API tersedia di `http://localhost:8000/api/v1`. Dokumentasi interaktif tersedia di `http://localhost:8000/docs`.

### Konfigurasi Database MySQL

Buat database MySQL terlebih dahulu:

```sql
CREATE DATABASE inventory;
```

Salin `backend/.env.example` ke `backend/.env` dan sesuaikan:

```env
DATABASE_URL="mysql+aiomysql://user:password@localhost:3306/inventory"
JWT_SECRET_KEY=your-32-char-secret-key-here
APP_ENV=production
APP_DEBUG=false
```

Akun demo harus ditambahkan melalui endpoint registrasi admin atau secara manual di database:
- Anggota: `2405551038` / `member123`
- Admin: `admin` / `admin123`

Login memakai `POST /api/v1/auth/login` dengan JSON `{"identity":"...","password":"..."}`. Gunakan token yang dikembalikan sebagai header `Authorization: Bearer <token>` untuk endpoint lainnya. Endpoint inventaris, kategori, anggota, dan peminjaman memerlukan autentikasi; operasi pengelolaan hanya untuk admin.

Endpoint utama:
- `POST /api/v1/auth/login` — Masuk, diterima `{token, user}`
- `GET /api/v1/auth/me` — Data pengguna yang sedang login
- `POST /api/v1/auth/logout` — Keluar
- `GET /api/v1/items` — Daftar inventaris (`{ "data": [...] }`)
- `GET /api/v1/items/{id}` — Detail barang
- `GET /api/v1/categories` — Daftar kategori
- `GET /api/v1/loans` — Daftar peminjaman (member lihat milik sendiri, admin lihat semua)
- `POST /api/v1/loans` — Ajukan peminjaman
- `PATCH /api/v1/loans/{id}/decision` — Setujui/tolak (admin), body: `{"status": "APPROVED"|"REJECTED"}`
- `POST /api/v1/loans/{id}/return` — Catat pengembalian (admin)
- `GET/POST/PUT/DELETE /api/v1/members` — Kelola anggota (admin only)
- `GET/POST/PUT/DELETE /api/v1/categories` — Kelola kategori (admin only)
- `GET/POST/PUT/DELETE /api/v1/items` — Kelola inventaris (admin only)

Respons daftar memakai bentuk `{ "data": ... }`.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend berjalan di `http://localhost:5173` dan menggunakan API FastAPI di `http://localhost:8000/api/v1`. Jalankan kedua server secara bersamaan. Ubah URL API dengan mengatur `VITE_API_URL` (lihat `frontend/.env.example`). Token login dan keranjang peminjaman disimpan di browser; data inventaris dan transaksi berasal dari backend.

## Deployment

The root `vercel.json` configures the `frontend` and `backend` as Vercel Services in one project. Vercel Services is currently in beta. Set the Vercel project root to the repository root.

- Public frontend: `/` and all non-API paths.
- Public FastAPI routes: `/api/*`; `/up` is also routed to the backend for health checks.
- The frontend calls the API through the same-origin `/api/v1` path. Leave `VITE_API_URL` unset in Vercel so requests use the public rewrite.
- Set backend environment variables in Vercel, including `DATABASE_URL`, `JWT_SECRET_KEY`, `SECRET_KEY`, `APP_ENV=production`, and `APP_DEBUG=false`. Set `CORS_ALLOWED_ORIGINS` if the API will also be called from another origin.
- No service binding is configured: the frontend makes browser requests through the public API route; it does not call the backend from a Vercel server runtime.

## Pengujian backend

```bash
cd backend
pip install pytest pytest-asyncio httpx
pytest
```
