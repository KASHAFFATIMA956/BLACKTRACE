"""Top character n-gram contributions to the linear SVM decision score.
These are local linear contributions, not explanations of KNN or the ensemble.
"""
import numpy as np
from models.ensemble import load_models, model_input_url

def generate_feature_signals(url: str) -> list:
    bundle=load_models()
    x=bundle['vectorizer'].transform([model_input_url(url)])
    coef=bundle['svm'].coef_[0]
    indices=x.indices
    values=x.data
    if not len(indices): return []
    scores=values*coef[indices]
    order=np.argsort(np.abs(scores))[::-1][:10]
    names=bundle['vectorizer'].get_feature_names_out()
    return [{'feature':f'gram: {names[indices[i]]}', 'value':float(values[i]),
             'signal_score':float(scores[i])} for i in order]
