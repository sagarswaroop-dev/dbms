
# Inventory Management System

A full-stack, responsive Inventory Management System built from the NIST University CSE-202 (Database Management Systems) specification, featuring atomic stock transactions, foreign-key supplier integrity, and database-level trigger-driven reorder alerts.

## Architecture & Key Features

- **Database Layer (Dual-Engine Support)**
  - **SQLite (Default Zero-Config)**: Enforces `PRAGMA foreign_keys = ON`, uses exclusive write transactions (`BEGIN IMMEDIATE`) for race-free stock updates, and embeds the `trg_check_reorder` `AFTER UPDATE OF quantity_in_stock` database trigger.
  - **Oracle Database (Thin Mode)**: Ready for Oracle via `oracledb` Thin mode using [`sql/oracle_schema.sql`](sql/oracle_schema.sql) with `update_stock_proc` (`SELECT ... FOR UPDATE` row locking) and PL/SQL trigger `trg_check_reorder`.
- **Backend API (`FastAPI` + `Pydantic v2`)**
  - `GET /api/health` — Live DB engine status and summary counts.
  - `GET /api/products` & `POST /api/products` — Product directory (`LEFT JOIN suppliers`) and FK-validated product creation.
  - `POST /api/products/{product_id}/stock` — Atomic stock deduction/addition with negative-stock rollback protection and immediate trigger alert consumption.
  - `GET /api/suppliers`, `POST /api/suppliers`, `DELETE /api/suppliers/{supplier_id}` — Supplier directory with foreign-key delete protection.
  - `GET /api/notifications`, `POST /api/notifications/acknowledge`, `POST /api/notifications/{id}/acknowledge` — Real-time `PENDING` and `ACKNOWLEDGED` reorder alert management.
- **Interactive Python CLI (`backend/cli.py`)**
  - Implements the 7-option interactive menu (`View Products`, `Add New Product`, `Update Product Stock`, `View Suppliers`, `Add New Supplier`, `Check Reorder Notifications`, `Exit`).
- **Responsive Web Frontend (`React` + `TypeScript`)**
  - Desktop tables and mobile-friendly cards, live KPI summary strip, search & low-stock filtering, inline stock preview, and real-time trigger alert notifications.

## Project Structure

```text
inventory-management-system/
├── .env.example
├── .env
├── README.md
├── sql/
│   └── oracle_schema.sql          # Oracle tables, trg_check_reorder trigger, update_stock_proc
├── backend/
│   ├── requirements.txt
│   ├── cli.py                     # Interactive 7-option Python CLI
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py                # FastAPI entrypoint + static SPA serving
│   │   ├── db/
│   │   │   ├── database.py        # Unified SQLite / Oracle repository
│   │   │   └── sqlite_schema.sql  # SQLite tables & trg_check_reorder trigger
│   │   ├── routers/
│   │   │   ├── products.py
│   │   │   ├── suppliers.py
│   │   │   ├── notifications.py
│   │   │   └── system.py
│   │   └── schemas/
│   │       └── inventory.py
│   └── tests/
│       └── test_api.py
└── frontend/
    ├── package.json
    ├── build.mjs
    ├── index.html
    └── src/
        ├── App.tsx
        ├── api.ts
        ├── types.ts
        ├── index.css
        └── components/Modals.tsx
```

## Setup & Running Locally

### 1. Environment Configuration

Copy `.env.example` to `.env` (already pre-configured for SQLite out of the box):

```bash
cp .env.example .env
```

To use Oracle Database instead of SQLite:
1. Run `sql/oracle_schema.sql` in SQL*Plus / SQL Developer against your Oracle instance.
2. Install `oracledb` (`pip install oracledb`).
3. Update `.env`:
   ```env
   DB_ENGINE=oracle
   ORACLE_USER=system
   ORACLE_PASSWORD=your_password
   ORACLE_DSN=localhost:1521/XE
   ```

### 2. Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

### 3. Frontend Build

```bash
cd frontend
npm install
npm run build
```

### 4. Start the Production Application

FastAPI serves both the REST API (`/api/*`) and the built frontend (`frontend/dist`):

```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

For frontend development with Vite hot-reload:
- Terminal 1 (`backend/`): `uvicorn app.main:app --reload --port 8000`
- Terminal 2 (`frontend/`): `npm run dev` (proxies `/api` to `http://127.0.0.1:8000`)

### 5. Run the Interactive CLI (Optional)

```bash
cd backend
python cli.py
```

### 6. Run Tests

```bash
cd backend
python -m pytest -v
```

## Sharing & Cloud Deployment

This repository includes [`.gitignore`](.gitignore), [`.dockerignore`](.dockerignore), [`Dockerfile`](Dockerfile), and [`render.yaml`](render.yaml) so you can push to GitHub and deploy directly:

1. **Push to GitHub** (keeps `.env`, `node_modules/`, and local SQLite files out of git):
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Inventory Management System"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<repo-name>.git
   git push -u origin main
   ```
2. **Deploy via Docker / Render / Railway / Fly.io**:
   - **Render**: Connect your GitHub repo in Render (`New` -> `Blueprint` or `Web Service` using Docker). `render.yaml` configures health checks (`/api/health`) and environment variables.
   - **Railway / Fly.io / Cloud Run**: Point the platform at the root [`Dockerfile`](Dockerfile), which builds `frontend/dist` and serves the app on `0.0.0.0:$PORT`.
   - **Persistent Data**: Attach a persistent volume and point `SQLITE_DB_PATH` to the mounted path (e.g. `/app/data/inventory.db`), or set `DB_ENGINE=oracle` with your Oracle DSN credentials.

=======
# dbms
>>>>>>> 65162c6c3c8eeb42f435f894f7ab8678665f416e
