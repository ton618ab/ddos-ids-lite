# Changelog

## v2 (detector) / modelo ddos_rf_v2_con_mi_trafico
- Se agregaron 225 flujos de tráfico doméstico real (benigno) al
  entrenamiento para reducir falsas alarmas fuera del laboratorio de origen.
- Falsas alarmas en tráfico real: 3.1% -> 0.4% (mismo umbral, misma red).
- Costo: recall en test 2019 bajó de 0.926 a 0.890 (principalmente en NTP).

## v8 (detector) / v5 (entrenador) — reescritura completa
- Se unificó la definición de variables (`common/features.py`) entre
  entrenador y detector. En v4/v7 estaban duplicadas y desincronizadas:
  el detector en vivo calculaba 7 variables distintas a las 20 que
  esperaba el modelo, y varias con nombres o fórmulas incorrectas.
- Se cambió de un dataset balanceado de una sola fuente a CIC-DDoS2019,
  con 11 familias de ataque y split por día.
- Se reemplazó la selección de variables por correlación/importancia
  dentro de un solo split (que premiaba atajos de captura) por selección
  con validación "dejar un archivo fuera".
- Se corrigió un bug donde `evaluar_prediccion` podía devolver `False`
  suelto en vez de una tupla, rompiendo la GUI con un `TypeError`.
- Se separaron captura, agrupación de flujos e inferencia en hilos
  independientes con colas, para que la GUI nunca bloquee la captura.
- Se agregó registro en CSV de cada predicción con variables, tiempo de
  inferencia, CPU y RAM.
- Umbral de decisión ajustado de 0.5 (por defecto) a 0.90, basado en
  medir falsas alarmas sobre tráfico real de una red doméstica.

## v4/v7 (legacy)
- Primera versión funcional: entrenamiento con un dataset balanceado de
  DDoS, detección en vivo con GUI en tkinter. Detectó ataques reales
  lanzados en un laboratorio aislado (VMware + Kali), pero sin
  validación rigurosa del desajuste entre entrenamiento y producción.