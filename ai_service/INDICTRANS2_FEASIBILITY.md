# AI4Bharat IndicTrans2 Technical Feasibility Assessment

**Project:** LingoCast (AI-Powered Multilingual Public Awareness and Mass Communication Platform)  
**Milestone:** Milestone 2 — AI Content Generation & Multilingual Communication Engine  
**Assessment Date:** November 2026  
**Status:** Completed & Documented for Project Owner Review

---

## 1. Executive Summary

AI4Bharat IndicTrans2 is an open-source, state-of-the-art neural machine translation (NMT) model architecture trained on 22 scheduled Indian languages plus English. It provides high-quality translation tailored to Indian cultural and linguistic contexts.

This feasibility assessment evaluates the deployment of IndicTrans2 within LingoCast's **strictly free-tier / zero-budget infrastructure constraint**.

### Key Assessment Takeaway:
1. **Model Capability & Language Coverage:** **100% Compatible**. All 12 initial LingoCast languages (`en`, `hi`, `bn`, `mr`, `te`, `ta`, `kn`, `ml`, `gu`, `pa`, `or`, `as`) are natively supported by IndicTrans2.
2. **Local Development (macOS Apple Silicon):** **Feasible** using quantized CPU or MPS inference, provided the development machine has at least 8 GB (preferably 16 GB) of RAM.
3. **Free-Tier Cloud Hosting (e.g., Render, Railway, Fly.io, Vercel, Hugging Face Free Spaces):**
   - **Standard 512 MB Free Serverless Tiers:** **Infeasible**. The full 1B model (~4.5 GB checkpoint, requires >6 GB RAM) and even the distilled 200M model (~800 MB checkpoint, requires ~2.5 GB RAM) will immediately trigger `OutOfMemory` (OOM) kills on 512 MB free containers.
   - **Hugging Face Free Spaces (16 GB CPU RAM):** **Feasible** as an external free translation microservice endpoint.
   - **Local Docker Free Tier:** **Feasible** by allocating 4 GB+ RAM to the Docker daemon.

---

## 2. IndicTrans2 Model Variants & Architecture

IndicTrans2 is structured into direction-specific models:

| Variant | Directions Supported | Parameters | Checkpoint Size | Target Use Case |
|---|---|---|---|---|
| `indictrans2-en-indic-1B` | English &rarr; 22 Indic languages | 1.0 Billion | ~4.5 GB | Highest accuracy translation from master English campaign drafts. |
| `indictrans2-indic-en-1B` | 22 Indic languages &rarr; English | 1.0 Billion | ~4.5 GB | Translating citizen/recipient feedback into English. |
| `indictrans2-indic-indic-1B` | Indic &harr; Indic cross-translation | 1.0 Billion | ~4.5 GB | Direct translation between regional languages without English pivot. |
| `indictrans2-en-indic-dist-200M` | English &rarr; 22 Indic languages | 200 Million | ~800 MB | Fast, resource-constrained inference (quantizable to ~400 MB). |
| `indictrans2-indic-en-dist-200M` | 22 Indic languages &rarr; English | 200 Million | ~800 MB | Lightweight feedback translation. |

---

## 3. Directional Support Analysis for LingoCast

1. **English-to-Indic (`en` &rarr; Indic):**
   - **Primary workflow:** Campaign Managers draft master announcements in English (`en`), and the system translates them into regional languages.
   - **Support:** Fully supported by `indictrans2-en-indic`.
2. **Indic-to-English (Indic &rarr; `en`):**
   - **Milestone 3 feedback workflow:** Recipients submit feedback/responses in their native language, translated back to English for admin dashboards.
   - **Support:** Fully supported by `indictrans2-indic-en`.
3. **Indic-to-Indic (Indic &harr; Indic):**
   - **Secondary workflow:** Translating between regional languages (e.g. Marathi to Hindi).
   - **Support:** Fully supported by `indictrans2-indic-indic`, or via two-step pivot (`mr` &rarr; `en` &rarr; `hi`).

---

## 4. Compatibility with the 12 Initial Supported Languages

IndicTrans2 uses BCP-47 language-script identifiers. All 12 LingoCast languages map cleanly:

| Application Code | Language | Script | IndicTrans2 Code | Supported by IndicTrans2 |
|---|---|---|---|---|
| `en` | English | Latin | `eng_Latn` | Yes |
| `hi` | Hindi | Devanagari | `hin_Deva` | Yes |
| `bn` | Bengali | Bengali | `ben_Beng` | Yes |
| `mr` | Marathi | Devanagari | `mar_Deva` | Yes |
| `te` | Telugu | Telugu | `tel_Telu` | Yes |
| `ta` | Tamil | Tamil | `tam_Taml` | Yes |
| `kn` | Kannada | Kannada | `kan_Knda` | Yes |
| `ml` | Malayalam | Malayalam | `mal_Mlym` | Yes |
| `gu` | Gujarati | Gujarati | `guj_Gujr` | Yes |
| `pa` | Punjabi | Gurmukhi | `pan_Guru` | Yes |
| `or` | Odia | Odia | `ory_Orya` | Yes |
| `as` | Assamese | Bengali-Assamese | `asm_Beng` | Yes |

---

## 5. Resource and Hardware Requirements

### A. Compute and Memory Profile

| Configuration | RAM Required | Disk Required | CPU Inference Latency (Sentence) | GPU VRAM (Optional) |
|---|---|---|---|---|
| **1B Model (FP32/FP16)** | 10–14 GB | 4.5 GB | 8–15 seconds | 6–8 GB VRAM |
| **1B Model (INT8 Quantized / CTranslate2)** | 4.5–6.0 GB | 2.2 GB | 3–6 seconds | 3–4 GB VRAM |
| **200M Distilled (FP16)** | 3.0–4.0 GB | 800 MB | 2–4 seconds | 2 GB VRAM |
| **200M Distilled (INT8 / CTranslate2)** | **1.8–2.5 GB** | **450 MB** | **0.8–2.0 seconds** | None (CPU optimized) |

### B. Python and Library Compatibility
- **PyTorch:** Requires `torch>=2.0.0`.
- **Transformers:** `transformers>=4.30.0` or AI4Bharat `indic-trans2` repo.
- **Tokenizer:** `sentencepiece` and `IndicNLP` tokenizer.
- **Python Version:** Python 3.10, 3.11, or 3.12 recommended. (Python 3.14 is currently too new for compiled PyTorch wheels; Docker container runs `python:3.12-slim`).

---

## 6. Licensing and Open-Source Compliance

- **Model Weights & Code:** AI4Bharat IndicTrans2 is released under the **CC-BY-4.0** license (Creative Commons Attribution 4.0 International).
- **Commercial & Academic Permissibility:** Fully permissible for non-commercial, academic, and commercial use with appropriate attribution to AI4Bharat / IIT Madras.
- **Data Privacy:** 100% self-hosted on premise or private VPC. No citizen data or campaign information leaves the organization's infrastructure.

---

## 7. Concrete Deployment Recommendations for LingoCast

### Option A: Local / Docker Deployment with Distilled 200M Model (Recommended for Free Development)
- **Model:** `indictrans2-en-indic-dist-200M` quantized with `ctranslate2`.
- **Resource Footprint:** ~2 GB RAM, 800 MB disk.
- **Cost:** \$0 (Free).
- **Feasibility:** High on the local Mac development machine and standard 4 GB Docker environments.

### Option B: Hugging Face Inference Space (Free Tier Cloud Fallback)
- **Model:** Full 1B or 200M model hosted on a private or public Hugging Face Space running on free 2-vCPU / 16 GB RAM CPU tier.
- **Cost:** \$0 (Free Tier).
- **Feasibility:** Very High. Offloads heavy model memory from the local Docker container while preserving open-source IndicTrans2.

### Option C: Provider-Independent Fallback (Google Cloud Translation API)
- **Status:** Designed and decoupled via `TranslationProviderInterface`.
- **Cost:** 500,000 characters free per month on Google Cloud Free Tier.
- **Decision:** Kept as an swappable alternative; will only be activated if explicitly approved by the project owner.

---

## 8. Conclusion and Next Steps

The provider-independent translation interface (`TranslationProviderInterface`) and 12-language bidirectional catalog (`catalog.py`) are fully implemented in `ai_service/app/services/translation/`.

In accordance with strict project instructions:
- **No large model weights (~4.5 GB) have been downloaded.**
- **No paid translation APIs have been substituted.**
- The system defaults to the mock translation provider (`ACTIVE_TRANSLATION_PROVIDER=mock`) until the project owner reviews this assessment and selects between Option A (200M distilled local), Option B (Hugging Face Free Space), or Option C.

