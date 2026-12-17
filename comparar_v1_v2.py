import pandas as pd

v1 = pd.read_csv("logs/predicciones_v1_sin_features.csv")
v2 = pd.read_csv("logs/predicciones_v2.csv")

print(f"v1 (solo 2019): {len(v1)} flujos | falsas alarmas con 0.90: {(v1['probability']>=0.90).mean():.1%}")
print(f"v2 (+mi trafico): {len(v2)} flujos | falsas alarmas con 0.90: {(v2['probability']>=0.90).mean():.1%}")