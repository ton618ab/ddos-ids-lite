python -c "
import pandas as pd
df = pd.read_csv('logs/predicciones.csv')
print('Total de flujos registrados:', len(df))
print()
print('--- Distribución de probabilidades (todo es tráfico normal, asumiendo que no atacaste) ---')
print(df['probability'].describe())
print()
for t in [0.3, 0.5, 0.7, 0.8, 0.9, 0.95]:
    falsas = (df['probability'] >= t).mean()
    print(f'Umbral {t:.2f}: {falsas:.1%} de tu tráfico normal marcado como ATAQUE')
"