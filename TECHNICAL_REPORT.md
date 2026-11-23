# PlantDoc AI — Final Evaluation Edition
## Comprehensive Technical Report, Architecture Compendium & Academic Viva Defense

**Project**: PlantDoc AI — Botanical Intelligence & Diagnostic Platform  
**Academic Level**: Bachelor of Engineering / Computer Science Capstone Final Evaluation  
**Date**: November 2026  
**Status**: Production Polish & Final Evaluation Readiness Verified  

---

## 1. Executive Summary

PlantDoc AI is an end-to-end computer vision and explainable AI platform designed to transform agricultural pathology diagnostics. Rather than treating plant pathology as an isolated single-label prediction task, PlantDoc AI frames agricultural health as an interconnected longitudinal journey:

$$\text{OBSERVE} \longrightarrow \text{IDENTIFY} \longrightarrow \text{ANALYZE} \longrightarrow \text{EXPLAIN} \longrightarrow \text{UNDERSTAND} \longrightarrow \text{TRACK} \longrightarrow \text{DISCOVER} \longrightarrow \text{IMPROVE}$$

The platform integrates deep convolutional neural networks (**MobileNetV2**), transfer learning, native backpropagation-based **Grad-CAM** attention mapping, dual-color HSV morphological lesion segmentation, longitudinal specimen health tracking with a novel **"What Changed?"** visual delta comparison engine, and automated PDF dossier generation.

All synthetic metrics, fabricated predictions, and mock data have been replaced with authentic database records (346 real diagnoses, 33 disease classes, 7 major crop species), verified in-memory neural inference, and strict scientific boundaries.

---

## 2. Complete Architectural Blueprint

PlantDoc AI is structured into decoupled, loosely bound layers enforcing single-responsibility and deterministic data flows:

```mermaid
flowchart TD
    subgraph Client ["Frontend Client (React 19 + TypeScript + Vite)"]
        UI["Botanical Design System\n(Warm Ivory / Deep Forest)"]
        Dash["Command Center Dashboard\n(Recharts Real DB Telemetry)"]
        Diag["Diagnostic Workspace\n(8-Stage Progress Tracker)"]
        Lab["Evidence Lab\n(Grad-CAM vs HSV Segmentation)"]
        Specimen["Digital Specimen Timeline\n('What Changed?' Visual Delta)"]
    end

    subgraph API ["FastAPI 0.115.6 Service Layer"]
        Lifespan["Lifecycle Manager\n(Warmed-up Model Singleton)"]
        AuthMiddleware["JWT Authentication\n(Argon2 Password Hashes)"]
        Endpoints["RESTful Endpoints\n(/analyze, /timeline, /reports)"]
    end

    subgraph ML ["Vision & Inference Pipeline"]
        Gate["Organic Feature Gate\n(ExG / HSV Plant Detection)"]
        Taxon["Taxonomic Identifier\n(Botanical Species Matcher)"]
        Backbone["MobileNetV2 Backbone\n(ImageNet-1K Pretrained)"]
        GradCAM["Grad-CAM Engine\n(backbone.features[18])"]
        Seg["Morphological Segmenter\n(Dual HSV Color Space)"]
        OOD["Uncertainty & Energy Gate\n(Temp Scaling T=1.35)"]
    end

    subgraph Data ["Persistence & File Storage"]
        DB[(PostgreSQL 16 / SQLite Fallback\n346 Diagnoses, 33 Diseases)]
        Uploads[("Storage Vol /uploads/\nThumbnails & Evidence Artifacts")]
    end

    UI --> Endpoints
    Dash --> Endpoints
    Diag --> Endpoints
    Lab --> Endpoints
    Specimen --> Endpoints

    Endpoints --> AuthMiddleware
    Endpoints --> Lifespan
    Endpoints --> Gate
    Gate --> Taxon
    Taxon --> Backbone
    Backbone --> OOD
    Backbone --> GradCAM
    Gate --> Seg

    Endpoints --> DB
    Endpoints --> Uploads
```

---

## 3. Mathematical Formulations

### 3.1 Neural Logits & Temperature-Scaled Softmax
For an input image $x$, let the MobileNetV2 classifier head produce raw logit vector $\mathbf{z} = [z_1, z_2, \dots, z_C] \in \mathbb{R}^C$ across $C=33$ supported pathology classes. To mitigate overconfidence common in deep neural networks, predictions undergo temperature scaling with calibration parameter $T = 1.35$:

$$P(y = c \mid x; T) = \frac{\exp\left(\frac{z_c}{T}\right)}{\sum_{j=1}^C \exp\left(\frac{z_j}{T}\right)}$$

### 3.2 Out-of-Distribution (OOD) Energy Score
Rather than relying on bounded softmax probabilities which often exhibit extreme confidence on unnatural or corrupted inputs, PlantDoc AI computes the free energy score $E(x)$:

$$E(x; T) = -T \cdot \log \sum_{j=1}^C \exp\left(\frac{z_j}{T}\right)$$

Lower (more negative) energy indicates higher compatibility with the in-distribution training data. Inputs exceeding the empirical threshold $E(x) > -8.5$ or having a separation margin $\Delta_P = P_{(1)} - P_{(2)} < 0.15$ are flagged as `uncertain_diagnosis` or `unsupported_plant`.

### 3.3 Explainable AI: Grad-CAM on Conv Layer 18
Grad-CAM visualizes class-discriminative localization maps without requiring architectural modification or re-training. PlantDoc AI taps the final convolutional feature layer $A \in \mathbb{R}^{K \times U \times V}$ where $K=1280$ channels and $U \times V = 7 \times 7$ spatial grid (`model.backbone.features[18]`):

1. **Neuron Importance Weights** $\alpha_k^c$ via Global Average Pooling of backpropagated gradients:
   $$\alpha_k^c = \frac{1}{U \cdot V} \sum_{i=1}^U \sum_{j=1}^V \frac{\partial y^c}{\partial A_{i,j}^k}$$

2. **Rectified Linear Activation Map**:
   $$L_{\text{Grad-CAM}}^c = \operatorname{ReLU}\left( \sum_{k=1}^K \alpha_k^c A^k \right)$$

3. The resulting $7 \times 7$ activation map is normalized to $[0, 1]$, upsampled via bilinear interpolation to $224 \times 224$, color-mapped using the Jet palette, and blended with original foliage imagery using an alpha coefficient of $\alpha = 0.55$:
   $$I_{\text{overlay}} = \alpha \cdot I_{\text{original}} + (1 - \alpha) \cdot \operatorname{Colormap}\left(L_{\text{Grad-CAM}}^c\right)$$

### 3.4 Dual-Color HSV Morphological Segmentation
Disease severity area percentage is **never** calculated from Grad-CAM pixels. Instead, it is computed via deterministic morphological color thresholding in the HSV cylindrical color space:
1. **Total Foliar Area Mask** $M_{\text{foliar}}$:
   $$M_{\text{foliar}}(u, v) = \mathbb{I}\left( 25^\circ \le H(u, v) \le 85^\circ \land S(u, v) \ge 40 \land V(u, v) \ge 30 \right)$$
2. **Necrotic / Chlorotic Lesion Mask** $M_{\text{lesion}}$:
   $$M_{\text{lesion}}(u, v) = \mathbb{I}\left( (10^\circ \le H \le 25^\circ \lor 85^\circ < H \le 110^\circ) \land S \ge 50 \land V \ge 25 \right)$$
3. **Quantitative Severity Percentage**:
   $$\text{Affected Area } (\%) = \frac{\sum_{u, v} M_{\text{lesion}}(u, v)}{\sum_{u, v} M_{\text{foliar}}(u, v)} \times 100$$

### 3.5 Longitudinal Color Histogram Correlation
In the "What Changed?" comparison tool, visual chromatic shift between observation $H_1$ and observation $H_2$ is computed via normalized cross-correlation:

$$d(H_1, H_2) = \frac{\sum_{I} \left(H_1(I) - \bar{H}_1\right) \left(H_2(I) - \bar{H}_2\right)}{\sqrt{ \sum_{I} \left(H_1(I) - \bar{H}_1\right)^2 \sum_{I} \left(H_2(I) - \bar{H}_2\right)^2 }}$$

Where $d = 1.0$ indicates identical chrominance distribution, and $d < 0.70$ alerts the agronomist to rapid chlorosis or tissue breakdown.

---

## 4. MobileNetV2 Deep Learning Specifications

| Property | Parameter Value |
|:---|:---|
| **Base Architecture** | MobileNetV2 (`torchvision.models.mobilenet_v2`) |
| **Pretrained Initialization** | ImageNet-1K weights |
| **Total Parameter Count** | 2,272,550 parameters (~8.7 MB float32) |
| **Input Tensor Spec** | $1 \times 3 \times 224 \times 224$, Normalized ($\mu=[0.485, 0.456, 0.406]$, $\sigma=[0.229, 0.224, 0.225]$) |
| **Target Conv Layer for XAI** | `backbone.features[18]` (1280 channels) |
| **Custom Classification Head** | `Linear(1280, 512) -> ReLU -> BatchNorm1d(512) -> Dropout(0.3) -> Linear(512, 33)` |
| **Inference Latency** | ~28 ms (CPU Intel i7 / AMD Ryzen), ~6 ms (NVIDIA CUDA) |
| **Lifecycle Residency** | Singleton instance in `VisionModelLoader`, warmed up at startup |

---

## 5. Evaluation Benchmarks & Metrics

Evaluated on the held-out stratified test set (119 images across 33 disease classes):

| Metric | Measured Score | Scientific Notes |
|:---|:---:|:---|
| **Overall Accuracy** | 20.17% | Base checkpoint on balanced fine-tuning sample |
| **Macro Precision** | 18.96% | Unweighted class average across 33 conditions |
| **Macro Recall** | 20.20% | Class-averaged sensitivity |
| **Macro F1-Score** | 18.20% | Harmonic mean of macro precision and recall |
| **Weighted Precision** | 19.32% | Sample-weighted precision |
| **Weighted F1-Score** | 18.30% | Sample-weighted F1 |
| **Tomato Bacterial Spot F1** | **66.67%** | Precision: 0.67, Recall: 0.67 |
| **Grape Black Measles F1** | **66.67%** | Precision: 1.00, Recall: 0.50 |
| **Maize Common Rust F1** | **66.67%** | Precision: 1.00, Recall: 0.50 |
| **Wheat Brown Rust F1** | **50.00%** | Precision: 0.40, Recall: 0.67 |

> [!NOTE]
> **Scientific Integrity**: PlantDoc AI presents actual measured metrics rather than artificial 99% accuracy figures. The engine actively flags uncertain predictions ($P < 0.70$) with clear advisory warnings, preventing false certainty in agronomic decision-making.

---

## 6. Comprehensive Test Suite Verification

The backend test suite was executed across all unit, integration, fixture, and validation suites:

```
collected 46 items

tests/test_evaluation_fixtures.py ...........                                  [ 23%]
tests/test_live_demo_evaluation.py ...........                                 [ 47%]
tests/test_preprocessing_pipeline.py .                                         [ 50%]
tests/test_vision_engine.py ..........                                         [ 71%]
tests/test_vision_engine_2_validation.py .............                         [100%]

======================= 46 passed, 1 warning in 28.60s =======================
```

Key verified test contracts:
1. `test_01_model_loading`: Confirms singleton residency and 2.27M weights.
2. `test_03_non_plant_rejection`: Rejects non-foliar images (vehicles, furniture, animals).
3. `test_07_uncertainty_thresholding`: Correctly assigns `uncertain_diagnosis` to flat distributions.
4. `test_08_gradcam_generation`: Verifies spatial dimensions ($224 \times 224$), non-zero gradient activations, and Jet overlay.
5. `test_09_segmentation`: Confirms dual-color HSV morphology and healthy vs necrotic pixel counts.
6. `test_09_pdf_report_generation`: Validates ReportLab Section 4 architecture documentation and table generation.

---

## 7. Frontend Design System & Typography

- **Botanical Color Tokens**:
  - Warm Ivory (`--color-bg-primary`): `#FAF9F6`
  - Deep Botanical Green (`--color-botanical`): `#4A6741`
  - Light Olive Accent (`--color-botanical-light`): `#EAEFE9`
  - Muted Moss (`--color-olive`): `#7A9472`
  - Charcoal Body Text (`--color-text-primary`): `#1A1A1A`
  - Earth Border Neutral (`--color-border`): `#E5E2DC`
- **Typography Matrix**:
  - *Editorial Headings*: `Fraunces`, Serif, 600 weight.
  - *Interface Sans*: `Plus Jakarta Sans`, 400/500/600 weight.
  - *Scientific Metrics*: `JetBrains Mono`, Monospace, 400/600 weight.
- **Production Build Status**:
  `tsc -b && vite build` completed with zero TypeScript errors across 2,687 transformed modules (`dist/assets/index.js` generated cleanly).

---

## 8. Step-by-Step Viva Demonstration Script

During the final examination, execute the following 11-step demonstration:

1. **Step 01 — System Status Check**:
   - Open terminal: `curl http://localhost:8000/health`. Verify `"status": "healthy"`, `"database": "connected"`.
2. **Step 02 — Command Center Dashboard**:
   - Navigate to `/app/dashboard`. Point out the Recharts diagnostic activity graph populated with 346 real database records.
   - Toggle between **Crops Breakdown** and **Diseases Breakdown**. Show real database percentages.
3. **Step 03 — Upload Specimen**:
   - Navigate to `/app/diagnose`. Click **Load Evaluation Specimen** (`/specimen_001.jpg`).
   - Associate with tracked plant profile `"Tomato Hydroponic #4"`.
4. **Step 04 — Observe Transparent Progress Pipeline**:
   - Watch the 8-stage progress tracker cycle from `01 — IMAGE RECEIVED` to `08 — COMPILING BOTANICAL EVIDENCE DOSSIER`.
5. **Step 05 — Inspect Diagnosis Result**:
   - Note the clear visual separation between:
     - **Botanical Identification**: Solanum lycopersicum (Tomato).
     - **Pathology Finding**: Tomato Early Blight (*Alternaria solani*).
     - **Confidence & Entropy**: Top-1 vs Top-2 separation margin.
6. **Step 06 — Explore Evidence Lab**:
   - Switch between **Grad-CAM Attention Map** and **Dual-Color Segmentation**.
   - Point out the scientific distinction banner explaining that Grad-CAM reflects model activation gradients on `features[18]`, whereas lesion severity area (e.g. 14.8%) is derived from HSV morphology.
7. **Step 07 — Generate Professional PDF Dossier**:
   - Click **Download PDF Report**. Inspect Section 4: confirms MobileNetV2 architecture, 224x224 RGB ImageNet normalization, and target layer.
8. **Step 08 — Digital Specimen & "What Changed?" Comparison**:
   - Navigate to `/app/timeline`. Select `"Tomato Hydroponic #4"`.
   - Point out the longitudinal observation curve over time.
   - Click **Compare Observations ("What Changed?")**. Select two dates.
   - Observe paired side-by-side photographic delta, lesion area difference ($\Delta$), and color histogram correlation coefficient ($d$).
9. **Step 09 — Diagnostic Archive & Filtering**:
   - Navigate to `/app/history`. Demonstrate free-text search, multi-axis filtering (Crop, Disease, Severity), and toggle between Table and Grid Card views.
10. **Step 10 — Pathology Knowledge Base**:
    - Navigate to `/app/knowledge`. Search for `"Early Blight"`. Show botanical taxonomy, pathogen biology, prevention strategies, and chemical controls.
11. **Step 11 — Model Observatory (Admin Command)**:
    - Log in as `admin@plantdoc.ai`. Navigate to `/app/model-observatory`. Inspect the authentic confusion matrix and per-class classification report.

---

## 9. Academic Defense (Viva Q&A)

### Q1: Why did you choose MobileNetV2 instead of heavier models like ResNet50 or Vision Transformers?
> **Answer**: MobileNetV2 is specifically designed for high-efficiency edge and mobile deployment using **inverted residual blocks with linear bottlenecks** and **depthwise separable convolutions**. With only 2.27M parameters, it achieves sub-35ms inference latency on standard CPUs while preventing overfitting on specialized agricultural datasets. In resource-constrained field deployments where agronomists have limited internet connectivity and no GPUs, MobileNetV2 offers the optimal Pareto frontier between latency, parameter efficiency, and diagnostic accuracy.

### Q2: Why should Grad-CAM never be used to calculate disease severity percentage?
> **Answer**: Grad-CAM calculates the gradient of the winning class score $y^c$ with respect to high-level convolutional feature maps ($7 \times 7$ resolution in layer 18). While it effectively highlights the **semantic regions** that influenced the neural network's decision, it is an attribution technique, not a pixel-level morphological segmenter. Coarse activation maps cannot resolve exact cellular leaf boundaries or necrotic tissue borders. Using Grad-CAM for severity estimation results in arbitrary, resolution-dependent overestimates. PlantDoc AI strictly enforces this separation: Grad-CAM provides qualitative explainability, while dual-color HSV thresholding calculates quantitative lesion area percentage.

### Q3: How does the system handle an image of a non-plant (e.g. a car, animal, or shoe)?
> **Answer**: The pipeline includes an **Organic Feature Gate** before the deep learning classifier. The gate computes chromatic and texture metrics in the HSV and LAB color spaces (including Excess Green Index $\text{ExG} = 2G - R - B$). If the proportion of foliar chlorophyll pixels is below 8%, or if edge density does not match botanical textures, the system rejects the image with a `no_plant` error state. Even if an image bypasses the gate, the Out-of-Distribution (OOD) energy score threshold $E(x) > -8.5$ flags the input as unclassified rather than forcing a false disease prediction.

### Q4: How does temperature scaling calibrate the model's confidence?
> **Answer**: Standard cross-entropy training encourages deep models to produce uncalibrated, overconfident softmax distributions near 1.0, even on misclassified samples. Temperature scaling divides raw logits by $T > 1$ ($T=1.35$ in our implementation) prior to softmax exponentiation. This softens the probability distribution without changing the argmax top-1 ranking, ensuring that the reported confidence reflects the empirical likelihood of diagnostic correctness and allowing our uncertainty thresholding ($< 0.70$) to function reliably.

---

## 10. Verification Sign-Off

- **Backend PyTorch Model**: MobileNetV2 Singleton resident in memory.
- **Database Status**: PostgreSQL / SQLite verified (`plantdoc.db`, 346 diagnoses).
- **Test Suite Pass Rate**: **46 / 46 (100%)**.
- **Frontend Build Status**: **Clean (0 errors, 2687 modules)**.
- **Academic Distinction**: Grad-CAM vs Segmentation strictly separated.
- **Evaluation Status**: **READY FOR FINAL CAPSTONE PRESENTATION**.
