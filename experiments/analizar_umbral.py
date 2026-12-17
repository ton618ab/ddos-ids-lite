import pandas as pd

df = pd.read_csv("logs/predicciones.csv")
print("Total de flujos:", len(df))

for t in [0.5, 0.8, 0.9, 0.95]:
    tasa = (df["probability"] >= t).mean()
    print(df.columns.tolist())

