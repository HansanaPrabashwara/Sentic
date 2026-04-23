import nltk
import numpy as np
import textstat
from collections import Counter
from nltk.tokenize import sent_tokenize, word_tokenize
from scipy.stats import variation
import string
import language_tool_python
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Download necessary NLTK data
# nltk.download('punkt')
# nltk.download('punkt_tab')  # Add this line
# nltk.download('averaged_perceptron_tagger')
# nltk.download('averaged_perceptron_tagger_eng')

_worker_tool = None
_worker_analyzer = None

def get_resources():
    global _worker_tool, _worker_analyzer
    if _worker_tool is None:
        _worker_tool = language_tool_python.LanguageTool('en-US')
    if _worker_analyzer is None:
        _worker_analyzer = SentimentIntensityAnalyzer()
    return _worker_tool, _worker_analyzer

class AIFeatureExtractor:
    def __init__(self, text):
        self.text = text
        self.sentences = sent_tokenize(text)
        self.words = word_tokenize(text.lower())
        self.word_count = len(self.words)
        
    def extract_features(self, tool, analyzer):

        # 1. Basic Counts
        char_count = len(self.text)
        sentence_count = len(self.sentences)
        
        # 2. Lexical Diversity (Type-Token Ratio)
        lexical_div = len(set(self.words)) / self.word_count if self.word_count > 0 else 0
        
        # 3. Averages
        avg_sentence_len = self.word_count / sentence_count if sentence_count > 0 else 0
        avg_word_len = char_count / self.word_count if self.word_count > 0 else 0
        
        # 4. Burstiness (SD of sentence lengths)
        sent_lengths = [len(word_tokenize(s)) for s in self.sentences]
        burstiness = np.std(sent_lengths) if len(sent_lengths) > 1 else 0
        
        # 5. Readability Scores
        flesch_rea = textstat.flesch_reading_ease(self.text)
        gunning_fog = textstat.gunning_fog(self.text)
        
        # 6. Grammar & Passive Voice (Simplified Logic)
        # For a full implementation, use spaCy dependency parsing
        pos_tags = nltk.pos_tag(self.words)
        passive_count = self._count_passive_voice(pos_tags)

        punctuation_ratio = self._calculate_punctuation_ratio()

        grammer_errors = self._count_grammar_errors(tool)
        sentiment = self._calculate_sentiment(analyzer)
        
        return {
            # "word_count": self.word_count,
            # "character_count": char_count,
            # "sentence_count": sentence_count,
            # "lexical_div": round(lexical_div, 4),
            "avg_sentence_len": round(avg_sentence_len, 2),
            "avg_word_len": round(avg_word_len, 2),
            "flesch_rea": flesch_rea,
            "gunning_fog": gunning_fog,
            "burstiness": round(burstiness, 2),
            "passive_voice_count": passive_count,
            "punctuation_ratio": round(punctuation_ratio, 4),
            "grammar_errors": grammer_errors/self.word_count if self.word_count > 0 else 0,
            "sentiment_score": sentiment
        }
    

    def _count_passive_voice(self, tags):
        # A simple heuristic: form of 'to be' + past participle
        be_verbs = ['am', 'is', 'are', 'was', 'were', 'be', 'been', 'being']
        count = 0
        for i in range(len(tags) - 1):
            if tags[i][0] in be_verbs and tags[i+1][1] == 'VBN':
                count += 1
        return count
    
    def _calculate_punctuation_ratio(self):
        if not self.text:
            return 0.0
        
        # Count all characters that are in the string.punctuation set
        # !"#$%&'()*+,-./:;<=>?@[\]^_`{|}~
        punc_count = sum(1 for char in self.text if char in string.punctuation)
        
        # Ratio relative to total character count
        return punc_count / len(self.text)
    
    def _count_grammar_errors(self, tool):
        if not self.text:
            return 0
        
        # This returns a list of 'Match' objects
        matches = tool.check(self.text)

        target_categories = {'GRAMMAR', 'MISC', 'TYPOS', 'PUNCTUATION', 'CASING'}
        
        # We can filter these to ignore simple spelling and focus on 'Grammar'
        # Categories like 'TYPOS', 'CASING', 'PUNCTUATION' are available
        
        grammar_errors = [m for m in matches if m.category in target_categories]

        return len(grammar_errors)
    

    def _calculate_sentiment(self, analyzer):
        if not self.text:
            return 0.0
        
        # This returns a dictionary: {'neg', 'neu', 'pos', 'compound'}
        scores = analyzer.polarity_scores(self.text)
        
        # 'compound' is a normalized score between -1 (extreme negative) 
        # and +1 (extreme positive). 0 is neutral.
        return scores['compound']

# Example Usage
# raw_text = "Your AI or Human text goes here..."
# raw_text = input("Plase enter the text to analyze: ")
# extractor = AIFeatureExtractor(raw_text)
# features = extractor.extract_features()
# print(features)