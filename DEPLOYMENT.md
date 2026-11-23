# PlantDoc AI — Production Deployment Guide

This guide details the deployment architecture, configuration, containerization, and verification steps for rolling out **PlantDoc AI** in production environments.

---

## 1. Architecture Overview

PlantDoc AI follows a decoupled three-tier microservice architecture:
1. **Frontend Presentation Layer**: Static Single-Page Application (SPA) compiled via Vite/React 19, served through high-performance Nginx with caching headers, compression, and security headers.
2. **Application & Vision Service Layer**: Asynchronous FastAPI (Python 3.12) backend managing RESTful endpoints, computer vision preprocessing pipelines (OpenCV), and PyTorch MobileNetV2 in-memory inference.
3. **Data Persistence Tier**: PostgreSQL 16 relational database maintaining user accounts, plant profiles, longitudinal observations, and historical diagnostic records with strict foreign-key integrity.

```
 Client (Browser)
       │
       ▼
 ┌───────────┐         ┌───────────────────────────────┐
 │   Nginx   │ ──/───► │ Frontend (React SPA / Vite)   │
 │ (Reverse  │         └───────────────────────────────┘
 │   Proxy)  │ ──/api/ ──► ┌───────────────────────────┐
 └───────────┘             │ FastAPI Application       │
                           │  ├── OpenCV Preprocessing │
                           │  ├── PyTorch MobileNetV2  │
                           │  └── Grad-CAM Layer 18    │
                           └──────────────┬────────────┘
                                          │
                                          ▼
                           ┌───────────────────────────┐
                           │ PostgreSQL 16 / Storage   │
                           └───────────────────────────┘
```

---

## 2. Environment Configuration

Copy `.env.example` to `.env` in the project root:

```bash
cp .env.example .env
```

Ensure the following variables are configured:
- `JWT_SECRET`: Generate a 64-character random hex string (`openssl rand -hex 32`).
- `MODEL_PROVIDER`: Set to `mobilenet` to activate the PyTorch transfer learning model.
- `DATABASE_URL`: Production PostgreSQL connection string (`postgresql://user:password@host:5432/dbname`).
- `CORS_ORIGINS`: FQDN of your frontend domain without trailing slashes.

---

## 3. Deployment with Docker Compose (Recommended)

### A. Prerequisites
- Docker Engine 24.0+
- Docker Compose v2.20+

### B. Launching Services
```bash
docker compose up -d --build
```

### C. Post-Deployment Database Initialization
Once containers are healthy, run database migrations and initial seed data:
```bash
docker compose exec backend alembic upgrade head
docker compose exec backend python seed.py
```

### D. Verification
- API Health Check: `curl -f http://localhost:8000/health`
- Swagger Documentation: Navigate to `http://localhost:8000/api/docs`
- Frontend Portal: Navigate to `http://localhost:5173` (or production port)

---

## 4. Bare-Metal / Systemd Production Setup

### A. Backend Service
1. Create a dedicated application user:
   ```bash
   sudo useradd -m -s /bin/bash plantdoc
   ```
2. Set up virtual environment and install dependencies:
   ```bash
   cd /opt/plantdoc/backend
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. Create Systemd Unit (`/etc/systemd/system/plantdoc-backend.service`):
   ```ini
   [Unit]
   Description=PlantDoc AI FastAPI Application
   After=network.target postgresql.service

   [Service]
   User=plantdoc
   Group=plantdoc
   WorkingDirectory=/opt/plantdoc/backend
   Environment="PATH=/opt/plantdoc/backend/.venv/bin"
   EnvironmentFile=/opt/plantdoc/.env
   ExecStart=/opt/plantdoc/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```
4. Enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now plantdoc-backend
   ```

### B. Frontend Service (Nginx)
1. Build frontend distribution:
   ```bash
   cd /opt/plantdoc/frontend
   npm ci
   npm run build
   ```
2. Nginx Site Configuration (`/etc/nginx/sites-available/plantdoc`):
   ```nginx
   server {
       listen 80;
       server_name plantdoc.yourdomain.com;

       root /opt/plantdoc/frontend/dist;
       index index.html;

       location / {
           try_files $uri $uri/ /index.html;
       }

       location /api/ {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           client_max_body_size 20M;
       }

       location /uploads/ {
           alias /opt/plantdoc/backend/uploads/;
           expires 30d;
           add_header Cache-Control "public, no-transform";
       }
   }
   ```
3. Enable site and reload Nginx:
   ```bash
   sudo ln -s /etc/nginx/sites-available/plantdoc /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   ```

---

## 5. Security & Hardening Checklist

- [x] **Zero Plaintext Secrets**: Passwords hashed using Argon2 (`argon2-cffi`).
- [x] **Model Singleton Memory**: Loaded once during FastAPI lifecycle warmup; no per-request disk reloading.
- [x] **Rate Limiting & Size Checks**: Enforce `MAX_UPLOAD_SIZE_MB=15` and MIME-type binary signature validation (reject non-image payloads).
- [x] **CORS Isolation**: Restrict allowed HTTP origins in production.
- [x] **TLS/SSL Encryption**: Use Let's Encrypt / Certbot (`certbot --nginx -d plantdoc.yourdomain.com`).

---

## 6. Backup & Recovery

- **PostgreSQL Database**:
  ```bash
  pg_dump -U plantdoc -h localhost plantdoc_ai | gzip > /backups/plantdoc_$(date +%F).sql.gz
  ```
- **Foliar Image Uploads**:
  ```bash
  rsync -avz /opt/plantdoc/backend/uploads/ /backups/uploads/
  ```
