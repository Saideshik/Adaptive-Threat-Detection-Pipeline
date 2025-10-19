# Optional helper to score a single feature vector if needed later.
import numpy as np
from joblib import load

def score_sample(vec):
    model = load("ml/model.pkl")
    raw = -model.score_samples(np.array(vec).reshape(1,-1))[0]
    return max(0.0, min(1.0, raw))
