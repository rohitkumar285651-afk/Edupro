# EduPro Deployment & Production Operations Guide

This guide details deployment procedures for **EduPro: Instructor Performance & Course Quality Evaluation** across Streamlit Community Cloud, Google Cloud Run, and Render.

---

## 1. Environment Variables Reference

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `EDUPRO_RAW_FILE` | `EduPro Online Platform.xlsx` | Filename of the raw Excel workbook inside `data/raw/` |
| `EDUPRO_RANDOM_SEED` | `42` | Random seed for bootstrap resamples and permutation tests |
| `EDUPRO_BOOTSTRAP_RESAMPLES`| `2000` | Number of bootstrap draws for correlation confidence intervals |
| `EDUPRO_LOG_LEVEL` | `INFO` | Application log verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `PORT` | `8501` | Server binding port for web traffic |

---

## 2. Option A: Streamlit Community Cloud (Zero-Ops)

1. **Repository Setup**: Push repository to GitHub (`main` branch).
2. **Dashboard Configuration**:
   - Log in to [share.streamlit.io](https://share.streamlit.io).
   - Select the repository `Edupro`.
   - Set **Main file path**: `app/streamlit_app.py`.
   - Set **Python version**: `3.11`.
3. **Secrets / Environment Variables**:
   - In App Settings &rarr; Secrets, add any production overrides:
     ```toml
     EDUPRO_RANDOM_SEED = 42
     EDUPRO_LOG_LEVEL = "INFO"
     ```
4. **Deploy**: Click Deploy. Dependencies in `requirements.txt` will automatically install and launch on port 8501.

---

## 3. Option B: Google Cloud Run (Containerized Serverless)

Google Cloud Run provides auto-scaling container execution with managed HTTPS.

### Build and Deploy with Google Cloud CLI:
```bash
# 1. Build container using Google Cloud Build
gcloud builds submit --tag gcr.io/PROJECT_ID/edupro-dashboard:latest .

# 2. Deploy to Cloud Run
gcloud run deploy edupro-dashboard \
    --image gcr.io/PROJECT_ID/edupro-dashboard:latest \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --port 8501 \
    --memory 1Gi \
    --cpu 1 \
    --set-env-vars EDUPRO_RANDOM_SEED=42,EDUPRO_LOG_LEVEL=INFO
```

---

## 4. Option C: Render / Railway Deployment

1. Create a new **Web Service** on Render.
2. Link your Git repository.
3. Select **Docker** environment.
4. Set Health Check path to `/_stcore/health`.
5. Set environment variable `PORT=8501`.
6. Deploy.

---

## 5. Local Docker Execution

Using Docker Compose:
```bash
# Build and run
docker compose up --build -d

# Check logs
docker compose logs -f

# Stop
docker compose down
```
Access the application at `http://localhost:8501`.
