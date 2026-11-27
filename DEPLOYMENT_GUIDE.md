# PlantDoc AI — Production Deployment Guide
## Full-Stack Deployment: Vercel (Frontend) + Render / Cloud (FastAPI Backend) + Managed PostgreSQL

This document provides complete, step-by-step instructions for deploying **PlantDoc AI** in production with high availability, secure authentication, and zero-latency deep learning inference.

---

## 1. System Architecture Overview

```
 [ Client Browser ]
        │
        ├───► [ Vercel Edge CDN ] ──────────────► Frontend (React 19 + Vite SPA)
        │                                         - Static HTML/CSS/JS Assets
        │                                         - Client-side Routing (SPA Rewrites)
        │
        └───► [ Render / Python Host ] ────────► Backend (FastAPI + Uvicorn)
                    │                             - MobileNetV2 Singleton (In-Memory)
                    │                             - Grad-CAM on Conv Layer 18
                    │                             - Dual-Color HSV Segmentation
                    │                             - ReportLab PDF Generation
                    │
                    ├───► [ Managed PostgreSQL ] (Supabase / Neon / Render DB)
                    │     - User Accounts & Argon2 Hashes
                    │     - 505 Historical Diagnoses & Artifact Records
                    │     - Botanical Taxonomy & Solutions Catalog
                    │
                    └───► [ Uploads Volume ] (Render Disk / Ephemeral Fallback)
                          - Foliar Specimen Imagery & Evidence Overlays
```

---

## 2. Part 1 — Deploying the FastAPI Backend (Render)

### Option A: One-Click Blueprint Deployment (Recommended)
1. Fork or push the PlantDoc AI repository to your GitHub account.
2. Log in to [Render.com](https://render.com).
3. Click **New +** > **Blueprint**.
4. Select your `PlantDoc AI` repository. Render will automatically detect [render.yaml](./render.yaml).
5. Click **Apply**. Render will automatically provision:
   - Managed PostgreSQL database (`plantdoc-db`)
   - FastAPI web service (`plantdoc-api`) with all environment variables pre-configured.

---

### Option B: Manual Web Service Deployment
1. Log in to [Render.com](https://render.com) and click **New +** > **Web Service**.
2. Connect your GitHub repository.
3. Configure the following service settings:
   - **Name**: `plantdoc-api`
   - **Region**: Same region as your database (e.g., `Oregon (US West)` or `Frankfurt (EU)`)
   - **Branch**: `main`
   - **Root Directory**: `backend`
   - **Runtime**: `Python 3`
   - **Build Command**:
     ```bash
     pip install --upgrade pip && pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Plan**: `Free` (or Starter for 24/7 uptime without spin-down)

4. In **Advanced Settings**, configure:
   - **Health Check Path**: `/health`
   - **Auto-Deploy**: `Yes`

5. Add the following **Environment Variables**:

| Variable Name | Recommended Value | Purpose |
|:---|:---|:---|
| `PYTHON_VERSION` | `3.12.7` | Specifies Python 3.12 runtime |
| `MODEL_PROVIDER` | `mobilenet` | Activates PyTorch MobileNetV2 transfer learning engine |
| `MODEL_PATH` | `ml/checkpoints/mobilenet_v2_plantdoc.pt` | Path to weights checkpoint (~9.34 MB) |
| `JWT_SECRET` | *(Click "Generate" or provide 64-char hex)* | Cryptographic key for HS256 JWT tokens |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `120` | Session lifetime (2 hours) |
| `CORS_ORIGINS` | `https://your-app.vercel.app,http://localhost:5173` | Allowed frontend domains (comma-separated) |
| `DATABASE_URL` | `postgresql://user:pass@host:5432/plantdoc_ai` | PostgreSQL connection string |
| `UPLOAD_DIR` | `uploads` | Directory for specimen uploads and Grad-CAM artifacts |

6. Click **Create Web Service**. Wait for the build to complete.
7. Once deployed, copy your backend URL (e.g., `https://plantdoc-api.onrender.com`).
8. Verify health check by visiting:
   ```
   https://plantdoc-api.onrender.com/health
   ```
   *Expected Response*: `{"status":"healthy","app":"PlantDoc AI","version":"1.0.0","model_provider":"mobilenet"}`

---

## 3. Part 2 — Database Setup & One-Command Data Migration

### Step 1: Provision Managed PostgreSQL
You can use:
- **Render PostgreSQL** (included in Blueprint)
- **Supabase** ([supabase.com](https://supabase.com)) — Free 500 MB PostgreSQL
- **Neon** ([neon.tech](https://neon.tech)) — Serverless Free PostgreSQL

Copy your database connection string (`DATABASE_URL`).
> **Note**: If your provider gives a URL starting with `postgres://`, PlantDoc AI automatically normalizes it to `postgresql://` internally.

### Step 2: Migrate All Existing Data to PostgreSQL
The repository includes a battle-tested production migration tool ([migrate_to_postgres.py](file:///c:/Users/joshi/Desktop/PlantDoc%20AI/backend/migrate_to_postgres.py)) that transfers all historical diagnoses, image artifact records, users, and botanical knowledge from `plantdoc.db` to your live PostgreSQL database with automatic SSL negotiation (`sslmode=require`) and sequence synchronization:

Run from your terminal (passing the database URL directly or via environment variable):
```bash
cd backend
python migrate_to_postgres.py "postgresql://user:password@your-pg-host:5432/plantdoc_ai"
```
*(On Windows PowerShell)*:
```powershell
cd backend
.\.venv\Scripts\python.exe migrate_to_postgres.py "postgresql://user:password@your-pg-host:5432/plantdoc_ai"
```

*Output Confirmation*:
```
=================================================================
PLANTDOC AI — SQLITE TO POSTGRESQL PRODUCTION MIGRATOR
=================================================================
Source Database : sqlite:///.../backend/plantdoc.db
Target Database : ...-a.oregon-postgres.render.com/plantdoc_ai?sslmode=require
=================================================================

[1/4] Connecting to databases...
      Connected successfully to: PostgreSQL 18.7 on x86_64-pc-linux-gnu
[2/4] Ensuring target PostgreSQL schema and tables exist...
      Target schema verified and synchronized.
[3/4] Transferring records...
      - Users                  : 5 records copied
      - Crops                  : 7 records copied
      - Diseases               : 33 records copied
      - Plant Profiles         : 4 records copied
      - Model Versions         : 1 records copied
      - Model Class Metrics    : 33 records copied
      - Diagnoses              : 557 records copied
      - Image Artifacts        : 2072 records copied
      - Health Observations    : 10 records copied
      - Solution Resources     : 84 records copied
      - Solution Search Logs   : 25 records copied
[4/4] Synchronizing PostgreSQL autoincrement sequences...
      Diagnoses sequence successfully synchronized.
=================================================================
MIGRATION COMPLETE: 2831 total records migrated into PostgreSQL.
All users, crops, diseases, diagnoses, and artifacts are now live in PostgreSQL!
=================================================================
```

---

## 4. Part 3 — Deploying the Frontend (Vercel)

1. Log in to [Vercel.com](https://vercel.com) and click **Add New...** > **Project**.
2. Import your GitHub `PlantDoc AI` repository.
3. Configure the **Project Settings**:
   - **Framework Preset**: `Vite`
   - **Root Directory**: Click `Edit` and select **`frontend`** *(Critical!)*
   - **Build Command**: `npm run build` (Default)
   - **Output Directory**: `dist` (Default)
   - **Install Command**: `npm install` (Default)

4. Expand **Environment Variables** and add:
   - **Key**: `VITE_API_BASE_URL`
   - **Value**: `https://your-backend-name.onrender.com` *(Your Render backend URL without trailing slash)*

   *(Optional alias)*:
   - **Key**: `VITE_API_URL`
   - **Value**: `https://your-backend-name.onrender.com`

5. Click **Deploy**.
6. Vercel will install dependencies, run `tsc -b && vite build`, and deploy your SPA in ~45 seconds.
7. Open your Vercel deployment URL (e.g., `https://plantdoc-ai.vercel.app`).

### SPA Routing & Cache Header Verification
The frontend includes [frontend/vercel.json](file:///c:/Users/joshi/Desktop/PlantDoc%20AI/frontend/vercel.json) pre-configured with:
- Client-side routing rewrites (`/(.*) -> /index.html`), ensuring that direct links and page refreshes on nested routes (`/app/diagnose`, `/app/timeline`, `/app/history`) never return 404.
- Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`).
- Immutable caching for bundled Vite assets (`/assets/*`).

---

## 5. Part 4 — Image Storage Configuration

### Free-Tier Ephemeral vs. Persistent Storage
- **Current Behavior**: Foliar uploads and Grad-CAM overlays are stored in `backend/uploads/` and served via `@router.get("/api/v1/diagnosis/artifacts/{filename}")`.
- **Render Free Tier**: Disk storage is ephemeral. Images uploaded during a session remain accessible while the container runs, but are cleared on redeployment.
- **Persistent Production Solutions**:
  1. **Render Persistent Disk**: Attach a 1 GB Persistent Disk mounted at `/var/data/uploads` in Render Dashboard, and set `UPLOAD_DIR=/var/data/uploads`.
  2. **Object Storage (AWS S3 / Supabase Storage / Cloudinary)**: The `StorageService` class ([backend/app/services/storage_service.py](file:///c:/Users/joshi/Desktop/PlantDoc%20AI/backend/app/services/storage_service.py)) provides an abstraction layer ready for S3 / Cloudinary client swap if external object storage is preferred.

---

## 6. Part 5 — Post-Deployment Verification Checklist

Once deployed, execute this 20-point verification checklist on your live Vercel URL:

- [ ] **01. Homepage**: Loads botanical hero, visual transformation pipeline, and CTA buttons.
- [ ] **02. Navigation**: Header navigation bar transitions smoothly between sections.
- [ ] **03. SPA Refresh**: Refreshing `/app/timeline` or `/app/history` directly loads without 404 errors.
- [ ] **04. User Registration**: Registering a new account succeeds and auto-logs in.
- [ ] **05. Login & Logout**: Login with `demo@plantdoc.ai` / `demo1234` issues a valid JWT token.
- [ ] **06. Route Protection**: Attempting to access `/app` while logged out redirects to `/login`.
- [ ] **07. Image Upload**: Drag-and-drop ingestion accepts JPEG, PNG, and WebP leaves.
- [ ] **08. Organic Gate**: Non-plant images (cars, shoes) trigger appropriate validation warnings.
- [ ] **09. Disease Diagnosis**: Transparent 8-stage progress tracker runs through completion.
- [ ] **10. MobileNetV2 Inference**: Model outputs classified disease and crop identification.
- [ ] **11. Uncertainty Analysis**: Flat distributions are correctly flagged with unconfirmed advisories.
- [ ] **12. Grad-CAM Evidence**: Activation heatmap overlays display on convolutional layer `features[18]`.
- [ ] **13. Morphological Segmentation**: Dual-color HSV segmentation separates necrotic lesions from foliar lamina.
- [ ] **14. Diagnostic Archive**: New diagnoses are saved and appear in `/app/history`.
- [ ] **15. History Search & Filters**: Multi-axis filters (crop, disease, severity) update table/grid views.
- [ ] **16. Plant Health Timeline**: Digital specimen tracking shows observation history curves.
- [ ] **17. "What Changed?" Tool**: Dual-observation comparison computes color histogram correlation and lesion delta.
- [ ] **18. PDF Report Generation**: Clicking "Download PDF" generates a ReportLab dossier.
- [ ] **19. Knowledge Base**: Pathology dictionary and disease details load properly.
- [ ] **20. Model Observatory**: Admin login (`admin@plantdoc.ai` / `admin123`) loads confusion matrix and class metrics.

---

## 7. Troubleshooting & Common Cloud Errors

### 1. CORS Error: "Access-Control-Allow-Origin missing"
- **Cause**: Backend does not recognize your Vercel URL.
- **Fix**: In Render Dashboard, update `CORS_ORIGINS` to include your Vercel URL:
  ```
  CORS_ORIGINS=https://plantdoc-ai.vercel.app,https://your-custom-domain.com
  ```
  *Note*: PlantDoc AI backend also includes automated regex matching for all `https://*.vercel.app` preview deployments.

### 2. Render Free Tier Spin-Down (Cold Start)
- **Symptom**: First API request after 15 minutes of inactivity takes 30-50 seconds.
- **Cause**: Render Free tier puts inactive services to sleep.
- **Fix**:
  - The UI shows an automatic loading state while waking up.
  - For academic evaluation, make one request to `https://your-api.onrender.com/health` 2 minutes before your presentation to wake up the instance.
  - Or, upgrade to Render Starter ($7/month) for permanent zero-spin-down uptime.

### 3. Database URL: "NoSuchModuleError: Can't load plugin: sqlalchemy.dialects:postgres"
- **Cause**: SQLAlchemy 2.0 requires `postgresql://` instead of `postgres://`.
- **Status**: Handled automatically in [backend/app/core/database.py](file:///c:/Users/joshi/Desktop/PlantDoc%20AI/backend/app/core/database.py).

### 4. Vercel 404 on Refresh
- **Cause**: Missing SPA rewrite configuration.
- **Status**: Handled automatically in [frontend/vercel.json](file:///c:/Users/joshi/Desktop/PlantDoc%20AI/frontend/vercel.json).
