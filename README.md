# AHACE — Adaptive Hybrid Compression Engine

Lossless file compression web app (**Django API + React/Vite UI**) that creates portable `.ahac` archives (metadata + SHA256 proof), supports **verify/decompress**, and logs **run history** to **MySQL**.

After compressing, the file size is reduced **when possible** (lossless compression can't shrink every file). You can always **decompress/verify** later and get the **original file back exactly** (size + SHA256 checks).

## Features

- Objectives: `speed` / `ratio` / `balanced`
- Adaptive codec selection using quick entropy + content-type sniffing
- Codecs: `zstd`, `brotli`, `lzma`, `zlib` + optional custom `RLE`
- Chunked compression (multi-threaded) for large files
- Safe “no expansion” fallback for incompressible inputs
- Strict mode (`must_reduce=true`) to fail instead of falling back when the input can’t be reduced (lossless)
- Verify `.ahac` / `.amax` archives and download the restored original
- Stores archives on disk and run/events in MySQL (dashboard in the UI)

## Repo layout

- `backend/` — Django API + compression engine
- `frontend/` — React UI (Vite + Tailwind)
- `db/` — MySQL schema + stored procedures (safe to share)

## Quickstart (local)

### 1) Database (MySQL)

1. Create a database named `ahace`.
2. Import schema + stored procedures:
   - `mysql -u root -p ahace < db/ahace_schema.sql`

### 2) Backend (Django API)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# configure DB connection (examples)
$env:AHACE_DB_NAME="ahace"
$env:AHACE_DB_USER="root"
$env:AHACE_DB_PASSWORD="your_password"
$env:AHACE_DB_HOST="127.0.0.1"
$env:AHACE_DB_PORT="3306"

python manage.py runserver 127.0.0.1:8000
```

### 3) Frontend (React UI)

```powershell
cd frontend
npm install

# optional: point UI at a different API base URL
# echo VITE_API_BASE_URL=http://127.0.0.1:8000 > .env.local

npm run dev
```

Open `http://localhost:5173`.

## API (backend)

- `POST /api/v1/compress`
  - form fields: `file`, `objective`, `output` (`binary|json|base64`), `gpu` (`true|false`), `custom_algo` (`true|false`), `must_reduce` (`true|false`)
  - response headers (binary mode): `X-AHACE-Metadata`, `X-Compression-Run-Id`
- `POST /api/v1/decompress` (verify archive; returns JSON)
- `POST /api/v1/decompress-download` (returns original bytes as download)
- `POST /api/v1/decompress-download/<run_id>` (decompress from stored run)
- `GET /api/v1/runs` and `GET /api/v1/runs/<run_id>/events`
