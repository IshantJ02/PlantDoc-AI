# PlantDoc AI

**Intelligent Computer Vision-Based Plant Disease Diagnosis and Decision Support System**

A production-quality academic project demonstrating computer vision, deep learning, explainable AI, and full-stack engineering. Built as a BE/CSE final-year capstone project.

---

## System Overview

PlantDoc AI analyzes leaf images through a multi-stage diagnostic pipeline:

1. **Image Validation** — Quality assessment (blur, brightness, resolution)
2. **Plant Identification** — CNN-based crop species classification
3. **Disease Classification** — Disease identification using transfer learning
4. **Severity Estimation** — Affected area percentage via segmentation
5. **Explainability** — Grad-CAM heatmaps showing model attention
6. **Knowledge Retrieval** — Structured disease information and recommendations
7. **Report Generation** — Downloadable PDF diagnostic reports

### Supported Crops

| Crop | Scientific Name | Diseases |
|------|----------------|----------|
| Tomato | *Solanum lycopersicum* | 10 |
| Potato | *Solanum tuberosum* | 3 |
| Rice | *Oryza sativa* | 4 |
| Maize | *Zea mays* | 4 |
| Wheat | *Triticum aestivum* | 4 |
| Apple | *Malus domestica* | 4 |
| Grape | *Vitis vinifera* | 4 |

---

## Technology Stack

### Backend
- **Framework**: FastAPI (Python 3.12)
- **Database**: PostgreSQL 16 with SQLAlchemy ORM
- **Authentication**: JWT (HS256) + Argon2 password hashing
- **ML/CV**: PyTorch, torchvision, OpenCV, Pillow
- **Reports**: ReportLab PDF generation
- **Migrations**: Alembic

### Frontend
- **Framework**: React 19 + TypeScript
- **Build**: Vite 6
- **Styling**: Tailwind CSS 4
- **State**: React Context + TanStack Query
- **Charts**: Recharts
- **Icons**: Lucide React
- **Animations**: Framer Motion

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Proxy**: Nginx (production frontend)

---

## Project Structure

```
PlantDoc AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # FastAPI route handlers
│   │   ├── core/            # Config, security, database, logging
│   │   ├── cv/              # Image quality validation
│   │   ├── knowledge/       # Seed data for knowledge base
│   │   ├── ml/              # ML provider abstraction
│   │   │   └── providers/   # Development, Local, Production providers
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── repositories/    # Data access layer
│   │   ├── reports/         # PDF report generator
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   └── services/        # Business logic layer
│   ├── migrations/          # Alembic database migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── features/        # Feature modules (auth)
│   │   ├── lib/             # API client, utilities
│   │   ├── pages/           # Page components
│   │   ├── styles/          # Design system CSS
│   │   └── types/           # TypeScript type definitions
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 22+
- PostgreSQL 16 (or Docker)

### Option 1: Docker (Recommended)

```bash
docker compose up -d
```

Access:
- Frontend: http://localhost:5173
- API Docs: http://localhost:8000/api/docs
- Health Check: http://localhost:8000/health

### Option 2: Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp ../.env.example .env
# Edit .env with your PostgreSQL connection string

# Run migrations
alembic upgrade head

# Seed the database
python seed.py

# Start the server
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Default Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@plantdoc.ai | admin123 |
| Demo User | demo@plantdoc.ai | demo1234 |

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login |
| GET | `/api/v1/auth/me` | Get current user |

### Diagnosis
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/diagnosis/analyze` | Upload and analyze a leaf image |
| GET | `/api/v1/diagnosis/{id}` | Get diagnosis details |
| GET | `/api/v1/diagnosis/history/list` | List user's diagnosis history |
| GET | `/api/v1/diagnosis/dashboard/stats` | Dashboard statistics |

### Knowledge Base
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/crops` | List supported crops |
| GET | `/api/v1/diseases` | List diseases |
| GET | `/api/v1/diseases/search?q=` | Search knowledge base |

### Feedback & Timeline
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/feedback` | Submit diagnosis feedback |
| GET | `/api/v1/timeline/profiles` | List plant profiles |
| POST | `/api/v1/timeline/profiles` | Create plant profile |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/reports/{diagnosis_id}` | Download PDF report |

### Admin (requires admin role)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/admin/statistics` | System-wide statistics |
| GET | `/api/v1/admin/users` | List all users |
| GET | `/api/v1/admin/model-performance` | Model evaluation metrics |

---

---

## PlantDoc Vision Engine

The **PlantDoc Vision Engine** upgrades image analysis from basic heuristic features into an authentic deep learning inference pipeline powered by **MobileNetV2** with transfer learning, native Grad-CAM explainability, and uncertainty-aware decision thresholds.

### Pipeline Architecture

```
                     IMAGE
                       │
                       ▼
             ┌──────────────────┐
             │ IMAGE VALIDATOR  │ (MIME, Format, Min 32x32 Resolution)
             └────────┬─────────┘
                      │
              ┌───────┴────────┐
              │                │
          NON-PLANT          PLANT
              │                │
              ▼                ▼
           REJECT       PLANT IDENTIFIER (Botanical Taxonomy Matcher)
                               │
                       ┌───────┴────────┐
                       │                │
                    UNKNOWN          KNOWN
                       │                │
                       │                ▼
                       │        DISEASE MODEL (MobileNetV2 Backbone)
                       │                │
                       │         ┌──────┴──────┐
                       │         │             │
                       │      CONFIDENT     UNCERTAIN (< 0.70 Threshold)
                       │         │             │
                       │         ▼             ▼
                       │      GRAD-CAM      UNCONFIRMED
                       │    (features[18])    ADVISORY
                       │         │             │
                       └─────────┼─────────────┘
                                 ▼
                          DIAGNOSIS ENGINE
                                 │
               ┌─────────────────┼─────────────────┐
               ▼                 ▼                 ▼
            HISTORY         PLANT HEALTH      RESOURCES
               │                 │                 │
               └─────────────────┼─────────────────┘
                                 ▼
                            PDF REPORT
```

### Deep Learning Model Specifications

- **Backbone**: `torchvision.models.mobilenet_v2` (Pretrained on ImageNet-1K)
- **Target Conv Layer**: `model.backbone.features[18]` (1280-channel Conv2dNormActivation)
- **Classification Head**:
  ```python
  nn.Sequential(
      nn.Dropout(p=0.3),
      nn.Linear(1280, 512),
      nn.ReLU(inplace=True),
      nn.BatchNorm1d(512),
      nn.Dropout(p=0.3),
      nn.Linear(512, 33)
  )
  ```
- **Total Parameters**: 2,897,697 parameters (~11.8 MB checkpoint)
- **Supported Conditions**: 33 crop-disease classes across 7 agricultural crops (Tomato, Potato, Rice, Maize, Wheat, Apple, Grape).
- **Execution**: Optimized for CPU inference (< 35ms) and GPU acceleration when available.
- **Model In-Memory Caching**: Loaded once during FastAPI application startup (`lifespan`) and warmed up with a dummy tensor to ensure zero-latency response on user queries.

---

### Machine Learning Pipeline Commands

All ML commands can be run directly from either the project root or the `backend/` directory:

#### 1. Train MobileNetV2 (Transfer Learning + Fine-Tuning)
```powershell
cd backend
.\.venv\Scripts\python.exe -m ml.training.train --phase1-epochs 5 --phase2-epochs 5 --batch-size 16
```
- **Phase 1**: Trains classification head while freezing the MobileNetV2 backbone (`lr=1e-3`, AdamW).
- **Phase 2**: Unfreezes upper residual blocks (14–18) for fine-tuning (`lr=1e-4`, CosineAnnealingLR).
- Automatically saves `mobilenet_v2_plantdoc.pt`, `model_version.json`, and `training_curves.png`.

#### 2. Evaluate Model Checkpoint
```powershell
cd backend
.\.venv\Scripts\python.exe -m ml.evaluation.evaluate
```
- Evaluates on the held-out test split (15% stratified split).
- Generates:
  - `ml/evaluation_results/confusion_matrix.png` (High-resolution 33x33 matrix)
  - `ml/evaluation_results/metrics.json` (Accuracy, Precision, Recall, F1 macro/weighted)
  - `ml/evaluation_results/evaluation_report.md` (Per-class classification report)
- Automatically synchronizes metrics into the database's `ModelVersion` and `ModelClassMetric` tables for the Admin Observatory.

#### 3. Standalone Inference with Grad-CAM
```powershell
cd backend
.\.venv\Scripts\python.exe -m ml.inference.predict --image "path/to/leaf.jpg"
```
Outputs structured prediction JSON with top-1 class, confidence score, alternatives, and saves the Grad-CAM attention overlay.

#### 4. Run Comprehensive Vision Test Suite
```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest tests/test_vision_engine.py
```
Validates all 10 criteria: model loading, preprocessing, plant gate, non-plant rejection, corrupted image handling, known disease classification, uncertainty thresholding, Grad-CAM generation, VisionEngine pipeline, and history persistence.

---

### Explainability (Grad-CAM)

PlantDoc uses genuine Gradient-weighted Class Activation Mapping (Grad-CAM):
1. Registers forward and backward hooks on MobileNetV2's final convolutional layer (`backbone.features[18]`).
2. Computes the gradient of the predicted class score $y^c$ with respect to feature activation maps $A^k$.
3. Calculates importance weights $\alpha_k^c$ via global average pooling of gradients.
4. Generates a weighted linear combination passed through ReLU to isolate positive contributing features.
5. Overlays the normalized jet colormap heatmap onto the original specimen with 55% alpha blending.

---

### Academic Disclosures & Known Limitations

- **Dataset Scope**: The disease model is specialized for the 33 agricultural classes in its catalog. Images of species outside this matrix are identified botanically but marked as `unsupported_plant` to prevent forced false diagnoses.
- **Uncertainty Guardrails**: Predictions with confidence under `0.70` or ambiguous distribution entropy are marked as `UNCONFIRMED` in the UI to prevent erroneous treatment recommendations.
- **Non-Plant Rejection**: Photos of people, vehicles, rooms, and animals are caught by the organic feature vision gate and rejected prior to classification.

---

## License

MIT License — See [LICENSE](./LICENSE) for details.

---

*PlantDoc AI — Computer Vision · Deep Learning · Explainable AI*
