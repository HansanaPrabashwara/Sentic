from fastapi import FastAPI
from pydantic import BaseModel
import xgboost as xgb
import pandas as pd
import language_tool_python
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from AIFeatureExtractor import AIFeatureExtractor
import os
from fastapi.responses import FileResponse
import uvicorn

# Import the PDF router from the dedicated pdf_tools module
from pdf_tools import router as pdf_router

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "sentic_xgboost_v5.json")

app = FastAPI(title="Sentic AI Detector")

# ── Register Routers ──────────────────────────────────────────────────────────
# All PDF routes are handled by pdf_tools.py and mounted under /pdf
# e.g.  POST /pdf/merge  |  POST /pdf/info
app.include_router(pdf_router)

# ── Global tool initialization ────────────────────────────────────────────────
tool = language_tool_python.LanguageTool('en-US')
analyzer = SentimentIntensityAnalyzer()

# ── Load XGBoost model ────────────────────────────────────────────────────────
model = xgb.XGBClassifier()
model.load_model(MODEL_PATH)


# ── Request schemas ───────────────────────────────────────────────────────────
class AnalysisRequest(BaseModel):
    text: str


# ── Page routes ───────────────────────────────────────────────────────────────
@app.get("/", response_class=FileResponse)
async def serve_home():
    """Serves the home / landing page."""
    html_path = os.path.join(BASE_DIR, "templates", "home.html")
    return FileResponse(html_path)


@app.get("/ai-detector", response_class=FileResponse)
async def serve_detector():
    """Serves the AI text detector tool page."""
    html_path = os.path.join(BASE_DIR, "templates", "index.html")
    return FileResponse(html_path)


@app.get("/merge-pdf", response_class=FileResponse)
async def serve_merge():
    """Serves the PDF merge tool page."""
    html_path = os.path.join(BASE_DIR, "templates", "merge.html")
    return FileResponse(html_path)

@app.get("/remove-pages", response_class=FileResponse)
async def serve_remove_pages():
    """Serves the PDF page remover tool page."""
    html_path = os.path.join(BASE_DIR, "templates", "remove-pages.html")
    return FileResponse(html_path)

@app.get("/pdf-edit", response_class=FileResponse)
async def serve_pdf_edit():
    """Serves the PDF edit tool page."""
    html_path = os.path.join(BASE_DIR, "templates", "pdf-edit.html")
    return FileResponse(html_path)


# ── AI detection endpoint ─────────────────────────────────────────────────────
@app.post("/predict")
async def predict(request: AnalysisRequest):
    if len(request.text) < 50:
        return {"error": "Text is too short for a reliable statistical analysis."}

    extractor = AIFeatureExtractor(request.text)
    features = extractor.extract_features(tool, analyzer)

    df_input = pd.DataFrame([features])
    prob = model.predict_proba(df_input)[0][1]
    label = "AI" if prob > 0.5 else "Human"

    return {
        "label": label,
        "confidence": float(prob) if label == "AI" else 1 - float(prob),
        "statistical_breakdown": features,
    }

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000)