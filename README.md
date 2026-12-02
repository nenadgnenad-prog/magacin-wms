# SMART WAREHOUSE — Warehouse Management System

Flask + SQLite WMS demonstrator with a shared operational data model, a 2D warehouse map and an interactive Three.js 3D digital twin.

## Run locally (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

Open http://127.0.0.1:5000. The database is created automatically on first start. Use `py baza.py` only when you intentionally want to delete and recreate the sample data.

## What is connected

- Dashboard KPIs, employees, forklifts, trucks, docks, stock locations and activity log read from the same SQLite database.
- Receiving and dispatch operations update pallet/location records and create events.
- The 3D Digital Twin reads `/api/stanje`; clicking a rack field reads the actual pallet records from `/api/polje/<red>/<polje>`.
- Forklift and truck positions in the 3D view are derived from WMS records.
- `/api/health` checks application and database availability.

## Simulation vs real operations

The sample database contains fictional demo data. Simulation is enabled locally by default and moves demo forklifts/trucks. It is not GPS/telematics data and must not be treated as a live company's stock record. Set `MAGACIN_SIMULACIJA=0` to stop automatic simulated movements; manual WMS operations remain available.

## 3D Blender model

The viewer tries to load `static/models/magacin.glb`. If it is not present, it builds a Three.js warehouse from the live WMS location data. See [BLENDER_DIGITAL_TWIN.md](BLENDER_DIGITAL_TWIN.md) for exporting the original Blender scene. The GLB is not included until it has been exported from the original `.blend` file and copied into `static/models/`.

## Deployment

The repository includes a Render blueprint, Gunicorn entry point and persistent SQLite disk configuration. Deploying it creates a public demo URL; it does not make the demo production-safe for a real warehouse. Before using real company data, add user authentication/roles, audit controls, backups, HTTPS/domain configuration, data validation and a managed production database.

## Project structure

- `app.py` — Flask routes, WMS operations and optional simulation
- `baza.py` — SQLite schema and fictional seed data
- `templates/index.html` — operations dashboard
- `templates/digital_twin.html` — interactive 3D warehouse
- `tools/export_blender_model.py` — Blender GLB exporter
