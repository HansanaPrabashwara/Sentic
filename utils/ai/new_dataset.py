import pandas as pd
from multiprocessing import Pool, cpu_count
from tqdm import tqdm
from utils.ai.AIFeatureExtractor import AIFeatureExtractor
import language_tool_python
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import nltk
import os

# --- WORKER INITIALIZATION ---
_worker_tool = None
_worker_analyzer = None

def init_worker():
    """Initializes the heavy tools once per CPU core."""
    global _worker_tool, _worker_analyzer
    # Suppress NLTK download messages in workers to keep tqdm clean
    if _worker_tool is None:
        _worker_tool = language_tool_python.LanguageTool('en-US')
    if _worker_analyzer is None:
        _worker_analyzer = SentimentIntensityAnalyzer()

def process_row(row_data):
    """The function that runs on each CPU core."""
    text, label = row_data
    try:
        # Pass the pre-initialized tools to the extractor
        extractor = AIFeatureExtractor(text)
        features = extractor.extract_features(_worker_tool, _worker_analyzer)
        
        features['text'] = text
        features['label'] = label
        return features
    except Exception as e:
        # Return None so we can filter out failed rows later
        return None

if __name__ == "__main__":
    # 1. Configuration
    INPUT_PATH = "G:\\PROJECTS\\Sentic\\train_v2_drcat_02.csv" 
    OUTPUT_PATH = "G:\\PROJECTS\\Sentic\\sentic_features_dataset.csv"
    
    # Load the full dataset
    print(f"Reading dataset from {INPUT_PATH}...")
    df = pd.read_csv(INPUT_PATH)
    
    # Uncomment to test with a small batch first
    # df = df.head(100) 
    
    data_to_process = list(zip(df['text'], df['label']))
    total_rows = len(data_to_process)

    # 2. Parallel Execution with tqdm
    num_cores = max(1, cpu_count() - 1)
    print(f"🚀 Sentic Engine: Starting parallel pipeline on {num_cores} cores.")
    
    all_features = []
    
    with Pool(processes=num_cores, initializer=init_worker) as pool:
        # wrap pool.imap with tqdm to get a live progress bar
        # chunksize=10 helps keep the workers fed efficiently
        pbar = tqdm(pool.imap(process_row, data_to_process, chunksize=10), 
                    total=total_rows, 
                    desc="Processing Essays")
        
        for result in pbar:
            if result is not None:
                all_features.append(result)

    # 3. Save the resulting feature-rich dataset
    if all_features:
        print("\nFinalizing dataset...")
        new_df = pd.DataFrame(all_features)
        
        # Ensure text and label are the last columns for readability
        cols = [c for c in new_df.columns if c not in ['text', 'label']] + ['text', 'label']
        new_df = new_df[cols]
        
        new_df.to_csv(OUTPUT_PATH, index=False)
        print(f"✅ Success! Sentic features saved to: {OUTPUT_PATH}")
    else:
        print("❌ Error: No features were extracted.")