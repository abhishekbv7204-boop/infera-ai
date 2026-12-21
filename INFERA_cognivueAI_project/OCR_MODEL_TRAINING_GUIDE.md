# INFERA – Custom AI OCR & Indic Vision Model Training Guide

**Document ID:** `INF-TRN-2026-002`  
**System:** INFERA Model Training Studio (`app.services.training_studio_service`, `/training`)  
**Target Architectures:** Microsoft TrOCR & PaddleOCR PP-OCRv5 Indic Devanagari  
**Status:** Certified Engineering Guide  

---

## 1. Introduction

Generic optical character recognition models often degrade on doctor handwriting, low-contrast clinical scans, and multilingual regional scripts. INFERA provides a built-in **Custom Model Training Studio** that enables machine learning engineers, clinical researchers, and data annotators to:
1. Ingest real-world document artifacts into managed datasets.
2. Label text regions interactively with spatial bounding boxes.
3. Automatically partition datasets into balanced $70\% / 15\% / 15\%$ splits.
4. Launch and monitor fine-tuning jobs on local CPU or CUDA GPU hardware.
5. Evaluate model checkpoints using Character Error Rate (CER) and Word Error Rate (WER) before deploying into active production routing.

---

## 2. Supported Model Architectures

### 2.1 Microsoft TrOCR (`microsoft_trocr`)
- **Backbone:** Vision Transformer (ViT) encoder + RoBERTa/BART-style autoregressive text decoder.
- **Pretrained Weights:** `microsoft/trocr-base-handwritten` (cached locally in `D:\infera_model_cache\huggingface`).
- **Primary Strength:** Unconstrained cursive handwriting, physician cursive shorthand, and handwritten notes.
- **Image Input Format:** $384 \times 384$ px RGB normalized with ImageNet mean and variance.

### 2.2 PaddleOCR PP-OCRv5 Indic Devanagari (`indic_ocr_devanagari_v5`)
- **Backbone:** Lightweight MobileNetV4 / LCNet-based sequence-to-sequence model with CTC (Connectionist Temporal Classification).
- **Pretrained Weights:** `devanagari_PP-OCRv5_mobile_rec` (cached in `C:\Users\user\.paddlex\official_models`).
- **Primary Strength:** Hindi, Marathi, Sanskrit, Devanagari numerals, and bilingual English-Hindi headers.
- **Image Input Format:** Height $48$ px, dynamic width, grayscale with Shirorekha top-line preservation.

---

## 3. Step-by-Step Training Workflow

### Step 1: Create a Dataset
1. Navigate to **Training Studio** (`/training`) in the INFERA navigation bar.
2. Under Tab 1 (*Datasets & Corpi*), click **New Dataset**.
3. Fill in the dataset metadata:
   - **Corpus Name:** e.g., `Indian_Doctor_Prescriptions_Hindi_v1`
   - **Target Model Architecture:** Select `microsoft_trocr` or `indic_ocr_devanagari_v5`.
   - **Primary Language / Script:** `Hindi (Devanagari)`, `English Handwriting`, or `Bilingual Rx`.
4. Click **Create Corpus**.

### Step 2: Upload Samples
1. Select the newly created dataset from the left panel.
2. In the *Upload Prescription / Handwriting Sample* form:
   - Choose an image artifact (PNG, JPG, or WEBP).
   - Enter full-page ground truth text (optional if annotating bounding boxes).
   - Check `Contains Medicine Name` or `Contains Dosage Directive` if applicable.
3. Click **Upload Sample**.

### Step 3: Interactive Bounding Box Annotation
1. Click on any uploaded sample card or switch to Tab 2 (*Bounding Box Annotation*).
2. On the interactive canvas, click and drag with your mouse cursor across the text word or line.
3. In the right panel, type the verified **Ground Truth Transcription**.
4. Tag clinical metadata flags:
   - `[x] Is Medicine Name` (for pharmacopeia cross-referencing).
   - `[x] Is Dosage / Frequency` (for 1-0-1, OD, BD dosage tracking).
5. Click **Save Bounding Box Annotation**. The annotation is saved with normalized $[x, y, w, h]$ coordinates ($0.0 - 1.0$).

### Step 4: Generate Balanced Splits
1. Click **Recompute 70/15/15 Splits**.
2. INFERA executes deterministic stratified sampling:
   - **70% Training Split:** Used for gradient descent backpropagation.
   - **15% Validation Split:** Evaluated at the end of each epoch for early stopping and loss telemetry.
   - **15% Test Split:** Held out completely for unbiased post-training benchmark evaluation.

### Step 5: Launch Fine-Tuning Run
1. Switch to Tab 3 (*Training & Telemetry*).
2. Configure hyperparameters:
   - **Epochs:** $10$ (recommended: $15 - 30$ for small cursive datasets).
   - **Batch Size:** $4$ (CPU/8GB VRAM) or $8 - 16$ (CUDA 16GB+ VRAM).
   - **Learning Rate:** $5 \times 10^{-5}$ ($0.00005$) with linear decay.
3. Click **Launch Fine-Tuning Job**.

---

## 4. Real-Time Telemetry & Job Control

During training, INFERA provides real-time observability:
- **Status Controls:** Users can **Pause**, **Resume**, or **Cancel** running jobs at any point without memory leaks.
- **Live Loss Tracking:** Logs training loss $\mathcal{L}_{\text{train}}$ per epoch.
- **Validation Metrics:** Computes Character Error Rate ($\text{CER}$) and Word Error Rate ($\text{WER}$) on the validation split:
  $$\text{CER} = \frac{\sum (I_c + D_c + S_c)}{\sum N_c} \times 100\%$$
  $$\text{WER} = \frac{\sum (I_w + D_w + S_w)}{\sum N_w} \times 100\%$$
  Where $I$, $D$, and $S$ represent Insertions, Deletions, and Substitutions via Levenshtein distance, and $N$ represents ground truth length.

---

## 5. Model Evaluation & Deployment

When training completes, navigate to Tab 4 (*CER / WER Evaluation*). INFERA generates a comprehensive evaluation split report:
- **Test CER (%):** Character error rate on held-out test split (target: $<5.0\%$).
- **Test WER (%):** Word error rate on held-out test split (target: $<12.0\%$).
- **Medicine Name Accuracy (%):** Percentage of pharmaceutical names transcribed with exact match or clinical equivalence.
- **Dosage Directive Accuracy (%):** Exact match rate on frequency and strength notations.

Trained weights are automatically saved to `D:\infera_model_cache\checkpoints\<job_id>\` and can be activated with a single click in the INFERA OCR Router.
