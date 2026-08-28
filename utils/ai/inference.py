from xgboost import XGBClassifier
import pandas as pd
from utils.ai.AIFeatureExtractor import AIFeatureExtractor
import language_tool_python
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


_worker_tool = None
_worker_analyzer = None

def get_resources():
    global _worker_tool, _worker_analyzer
    if _worker_tool is None:
        _worker_tool = language_tool_python.LanguageTool('en-US')
    if _worker_analyzer is None:
        _worker_analyzer = SentimentIntensityAnalyzer()
    return _worker_tool, _worker_analyzer

get_resources()

text = input("Enter text to analyze: ")

extractor = AIFeatureExtractor(text)




# 1. Initialize a new model object
loaded_model = XGBClassifier()

# 2. Load the saved weights
loaded_model.load_model("sentic_xgboost_v5.json")

# 3. Use your AIFeatureExtractor to get features from a new text
new_features_dict = extractor.extract_features(_worker_tool, _worker_analyzer)
new_data = pd.DataFrame([new_features_dict])

# 4. Predict
prediction = loaded_model.predict(new_data)
probabilities = loaded_model.predict_proba(new_data)

print(new_features_dict)
print(prediction)
print(probabilities)