# from fastapi import APIRouter, UploadFile, File,Form, HTTPException
# from fastapi.responses import StreamingResponse, FileResponse
# import io
# import logging
# import os

# os.environ['XDG_CACHE_HOME'] = '/tmp/'

# import pandas as pd
# import xgboost as xgb
# import language_tool_python
# from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# from utils.ai.AIFeatureExtractor import AIFeatureExtractor
# from utils.schema.request import AnalysisRequest 


# logger = logging.getLogger(__name__)

# router = APIRouter(prefix="/ai", tags=["AI Tools"])

# ROUTER_DIR = os.path.dirname(os.path.abspath(__file__))
# BASE_DIR = os.path.dirname(ROUTER_DIR)

# MODEL_PATH = os.path.join(BASE_DIR, "utils", "ai", "sentic_xgboost_v5.json")

# # ── Global tool initialization ────────────────────────────────────────────────
# tool = language_tool_python.LanguageTool('en-US')
# analyzer = SentimentIntensityAnalyzer()

# # ── Load XGBoost model ────────────────────────────────────────────────────────
# model = xgb.XGBClassifier()
# model.load_model(MODEL_PATH)


# @router.get("/ai-detector", response_class=FileResponse)
# async def serve_detector():
#     """Serves the AI text detector tool page."""
#     html_path = os.path.join(BASE_DIR, "templates/ai", "ai-detector.html")
#     return FileResponse(html_path)





# # ── AI detection endpoint ─────────────────────────────────────────────────────
# @router.post("/predict")
# async def predict(request: AnalysisRequest):
#     if len(request.text) < 50:
#         return {"error": "Text is too short for a reliable statistical analysis."}

#     extractor = AIFeatureExtractor(request.text)
#     features = extractor.extract_features(tool, analyzer)

#     df_input = pd.DataFrame([features])
#     prob = model.predict_proba(df_input)[0][1]
#     label = "AI" if prob > 0.5 else "Human"

#     return {
#         "label": label,
#         "confidence": float(prob) if label == "AI" else 1 - float(prob),
#         "statistical_breakdown": features,
#     }
