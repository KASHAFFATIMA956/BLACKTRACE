"""BLACKTRACE runtime: real SVM and KNN trained on scheme-stripped URL n-grams."""
from functools import lru_cache
from urllib.parse import urlsplit
from pathlib import Path
import joblib
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / 'classifiers.joblib'

@lru_cache(maxsize=1)
def load_models():
    return joblib.load(MODEL_PATH)

def model_input_url(url: str) -> str:
    parts=urlsplit(url)
    if parts.scheme.lower() not in ('http','https') or not parts.netloc:
        raise ValueError('Expected normalized HTTP(S) URL')
    return (parts.netloc + (parts.path or '/') + (('?' + parts.query) if parts.query else '')).lower()

def ensemble_predict(url: str) -> dict:
    p=load_models()
    x=p['vectorizer'].transform([model_input_url(url)])
    svm_prob=float(p['calibrator'].predict_proba(p['svm'].decision_function(x).reshape(-1,1))[0,1])
    knn_features=p['normalizer'].transform(p['svd'].transform(x))
    knn_prob=float(p['knn'].predict_proba(knn_features)[0,1])
    weight=float(p['svm_weight']); threshold=float(p['threshold'])
    risk=weight*svm_prob+(1-weight)*knn_prob
    verdict='Phishing' if risk>=threshold else 'Safe'
    # Probabilities are model scores and are not safety guarantees.
    confidence=risk if verdict=='Phishing' else 1-risk
    return {'verdict':verdict,'confidence':float(confidence),
            'svm_prob':svm_prob,'knn_prob':knn_prob,'ensemble_prob':risk,
            'decision_threshold':threshold,'model_names':['SVM','KNN'],
            'model_outputs':{'svm':svm_prob,'knn':knn_prob},
            'model_input_format':'scheme-stripped host/path/query'}
