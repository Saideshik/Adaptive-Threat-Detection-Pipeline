import os, json, glob
import numpy as np
from joblib import dump
from sklearn.ensemble import IsolationForest

# For a simple demo, we synthesize training data around benign ranges
# and include a few "anomalous" samples.
def synthesize():
    benign = []
    for _ in range(1000):
        has22 = 0.0
        iam = 0.0
        okta = 0.2
        uri = 0.1
        abuse = np.random.beta(2,8)*100  # mostly low
        vt = np.random.normal(5, 2)      # small
        benign.append([has22, iam, okta, uri, abuse, vt])
    anomalies = []
    for _ in range(60):
        has22 = 1.0
        iam = 1.0
        okta = 0.0
        uri = 0.8
        abuse = np.random.uniform(70, 100)
        vt = np.random.uniform(20, 50)
        anomalies.append([has22, iam, okta, uri, abuse, vt])
    X = np.vstack([benign, anomalies])
    return X

def main():
    X = synthesize()
    clf = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
    clf.fit(X)
    os.makedirs("ml", exist_ok=True)
    dump(clf, "ml/model.pkl")
    print("[ML] Trained IsolationForest and saved to ml/model.pkl")

if __name__ == "__main__":
    main()
