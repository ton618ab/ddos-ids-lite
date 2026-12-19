# ddos-ids-lite

Detector de ataques DDoS basado en Machine Learning, diseñado para correr con pocos
recursos de hardware. Clasifica flujos de red en tiempo real usando un modelo
Random Forest entrenado sobre CIC-DDoS2019, con validación cruzada entre capturas
y ajuste de umbral usando tráfico real de una red doméstica.

## Qué hace

- Captura tráfico de red en vivo (scapy), lo agrupa por flujo (IP origen/destino,
  puerto, protocolo) y calcula 6 variables de comportamiento por flujo.
- Clasifica cada flujo como `NORMAL` o `ATAQUE` con un modelo Random Forest (3.6 MB).
- Registra cada predicción (probabilidad, variables, tiempo de inferencia, CPU, RAM)
  en un CSV, para poder auditar y reentrenar.
- Permite etiquetar manualmente cada predicción como acierto o error, para medir
  el desempeño con tráfico real, no solo con el dataset original.

## Por qué este enfoque (y qué aprendí en el camino)

La primera versión de este proyecto llegó a un F1 de 0.999 entrenando con un
dataset de DDoS balanceado. Al investigar por qué el número era tan alto,
encontré que varias de las variables más "importantes" del modelo eran en
realidad atajos de la captura (un índice de fila, el puerto de destino, el
protocolo) y no señales reales de un ataque. El modelo no detectaba DDoS:
detectaba de qué archivo venía cada fila.

Para corregir esto:
1. Cambié a **CIC-DDoS2019**, que tiene 11 familias de ataque distintas
   capturadas en dos días separados (entrenamiento y prueba), lo que permite
   medir generalización real en vez de un split aleatorio inflado.
2. Elegí las variables con **validación "dejar un archivo fuera"**
   (`experiments/seleccion_variables.py`): una variable solo se considera buena
   si sigue ayudando en archivos que el modelo no vio durante la selección.
3. Evalué siempre con el **split por día** (entrenar con el día 1, probar con
   el día 2), nunca con split aleatorio, porque este último infla
   artificialmente los resultados.
4. Probé el sistema completo con **tráfico real de mi propia red** y descubrí
   que, aunque el modelo rendía bien sobre el dataset de prueba, marcaba como
   ataque una fracción significativa de mi tráfico normal (conexiones HTTPS,
   streaming, DNS). Medí esto con precisión en vez de ignorarlo.

## Resultados

### Entrenamiento y prueba (CIC-DDoS2019, split por día)

| Variante del modelo         | F1     | Recall | Falsas alarmas (test 2019) | Recall medio por familia |
|------------------------------|--------|--------|----------------------------|---------------------------|
| v1 — solo CIC-DDoS2019       | 0.9614 | 0.9261 | 0.24%                      | 0.775                     |
| v2 — + 225 flujos de mi red  | 0.9417 | 0.8902 | 0.24%                      | 0.768                     |

Detección por familia de ataque (v1), split por día de captura:

| Familia  | Recall | Flujos en test | ¿Vista en entrenamiento? |
|----------|--------|-----------------|---------------------------|
| WebDDoS  | 0.0%   | 51              | No                        |
| UDPLag   | 32.9%  | 8,872           | Sí                        |
| Syn      | 37.0%  | 533             | Sí                        |
| NTP      | 90.1%  | 121,368         | No                        |
| DNS      | 93.3%  | 3,669           | No                        |
| NetBIOS  | 99.5%  | 598             | Sí                        |
| LDAP     | 99.7%  | 1,440           | Sí                        |
| TFTP     | 99.8%  | 98,917          | No                        |
| SNMP     | 99.9%  | 2,717           | No                        |
| MSSQL    | 99.9%  | 6,212           | Sí                        |
| UDP      | 99.9%  | 10,420          | Sí                        |

El modelo detecta muy bien ataques de reflexión/amplificación sobre UDP
(NTP, DNS, SNMP, TFTP, MSSQL, UDP, LDAP, NetBIOS), incluso en familias que
nunca vio durante el entrenamiento. Tiene desempeño pobre en Syn flood y
UDPLag, y no detecta WebDDoS (aunque esta última solo tiene 51 muestras en
todo el dataset, así que el número no es muy confiable).

### Validación con tráfico real (no en el dataset)

Corrí el detector contra el tráfico normal de mi propia red doméstica
durante varias sesiones (768 flujos) y até el umbral de decisión con esos
datos:

| Umbral | Falsas alarmas sobre tráfico doméstico real |
|--------|-----------------------------------------------|
| 0.50 (por defecto) | 10.7%–12.8%                        |
| 0.80               | 9.2%–11.3%                          |
| **0.90 (elegido)** | **3.1%**                            |
| 0.95               | 3.1% (sin mejora adicional)         |

Con el umbral por defecto (0.5), más de una de cada diez conexiones
normales de mi red se marcaba como ataque: inusable en la práctica. Con
0.90, el sistema queda funcional, aunque con una tasa de falsas alarmas
todavía no apta para producción real.

### Corrección: agregar tráfico propio al entrenamiento

Agregué 225 flujos de mi propio tráfico normal (etiquetados `Benign`) al
dataset de entrenamiento y reentrené (`ddos_rf_v2_con_mi_trafico.pkl`).
Validé de nuevo contra una nueva captura de mi red (745 flujos, sesión
distinta):

| Modelo | Falsas alarmas en mi red (umbral 0.90) |
|--------|-------------------------------------------|
| v1 — solo CIC-DDoS2019 | 3.1% |
| v2 — + mi tráfico      | **0.4%** |

Esto costó algo de recall en el día de prueba de 2019 (de 0.926 a 0.890,
sobre todo en NTP), un trade-off esperable: el modelo ya no asume que
"todo lo que no es ataque se ve como el Benign del laboratorio de 2019".

**Limitación de esta comparación:** la segunda captura (745 flujos) se
hizo en la misma red y con parcialmente las mismas aplicaciones que la
primera (225 flujos usados para entrenar). No se validó todavía con una
red distinta a la mía, así que la mejora real en una red completamente
nueva podría ser menor a la reportada aquí.

## Costo computacional

| Característica | Valor |
|------------------|-------|
| Tamaño del modelo | 3.42–3.58 MB |
| Tiempo de inferencia por flujo | ~27–50 ms (incluye extracción de variables) |
| Variables usadas | 6 (de 78 disponibles en el dataset original) |

El modelo usa solo 6 de las 78 variables que trae CIC-DDoS2019, elegidas
por validación cruzada entre archivos, no por importancia dentro de un
solo split. Esto reduce el cálculo necesario en vivo sin perder
desempeño significativo frente a usar todas las variables.

## Qué NO hace (alcance y limitaciones honestas)

- **No fue evaluado contra floods de capa de aplicación** (HTTP floods como
  GoldenEye, Slowloris). El dataset de entrenamiento (CIC-DDoS2019) es
  mayormente reflexión/amplificación UDP; un SYN flood puro o un ataque HTTP
  pueden comportarse de forma muy distinta a lo que el modelo aprendió.
- **Recall bajo en SYN flood (37%) y UDPLag (33%)** dentro del propio dataset
  de prueba.
- **No detecta WebDDoS**, aunque esto se basa en solo 51 muestras de prueba.
- La reducción de falsas alarmas al agregar tráfico propio se validó en la
  misma red; no se probó en redes de terceros.
- El detector agrupa flujos con un timeout fijo de 10 segundos de
  inactividad; ataques muy breves pueden tardar unos segundos en generar
  una alerta.

## Arquitectura

```
ddos-ids-lite/
├── configs/          # parámetros (dataset, modelo, umbral) separados del código
├── src/ids/
│   ├── common/        # variables, guardado/carga del modelo, config — compartido
│   │                     entre entrenador y detector para que nunca se desincronicen
│   ├── training/       # entrenamiento y evaluación
│   └── detector/       # captura, agrupación en flujos, inferencia, GUI
├── experiments/        # selección de variables, validación cruzada, umbral
├── tests/
└── reports/
```

La decisión de diseño más importante es `common/features.py`: una única
definición de las variables del modelo, importada tanto por el entrenador
como por el detector en vivo. La primera versión de este proyecto (en
`legacy/`) tenía esta lógica duplicada en dos archivos separados, lo que
causó que el detector en producción calculara variables distintas a las
que el modelo esperaba, sin que nada avisara del error.

## Cómo correrlo

```bash
pip install -e .
pip install scapy psutil pyyaml scikit-learn pandas numpy

# Entrenar
python -m ids.training.train --config configs/train.yaml

# Detectar en vivo (requiere permisos de administrador y Npcap en Windows)
python -m ids.detector.run --config configs/detector.yaml
```

## Qué sigue (trabajo futuro)

- Capturar y evaluar contra un ataque de capa de aplicación propio (GoldenEye).
- Tests automatizados de la extracción de variables (`tests/test_features.py`).
- Comparar costo/calidad con menos variables o un modelo más pequeño
  (`experiments/cost_vs_quality.py`).
- Validar la mejora de falsas alarmas en una red distinta a la de desarrollo.

## Historial de versiones

Ver [CHANGELOG.md](CHANGELOG.md).



## Caso real: falsos positivos durante una descarga grande

Mientras descargaba un juego (~20+ GB) por Steam, con el detector corriendo
en segundo plano sobre tráfico normal, se registraron estos resultados:

| Conexión | Probabilidad | Contexto |
|----------|---------------|----------|
| Steam (puerto 27025) | 100.0% | Descarga del juego en curso |
| CDN/Azure (puerto 443) | 99.3% | Probable parte de la misma descarga |
| Chromecast local (puerto 8009) | 96.1% | Dispositivo en la misma red, tráfico simultáneo |

**Por qué pasa:** una descarga legítima de alto volumen genera ráfagas
sostenidas de paquetes grandes hacia un mismo destino, el mismo patrón
estadístico que un flood de volumen malicioso. Con solo las 6 variables de
comportamiento usadas por este modelo (sin contexto de aplicación, como si
la conexión fue iniciada por el propio usuario hacia un servicio conocido),
no hay forma de distinguir ambos casos.

También se observó que el tiempo de inferencia subió de ~30ms a 400-1200ms
durante la descarga, debido a la saturación de CPU por el volumen de
tráfico, no por un cambio en el costo del modelo en sí. Esto señala un
límite práctico del enfoque "bajo consumo" bajo carga de red pesada.

**Por qué no se corrigió en esta versión:** la forma robusta de resolver
esto implicaría distinguir tráfico saliente iniciado por el usuario de
tráfico entrante no solicitado, lo cual requiere una capa adicional fuera
del alcance de un clasificador de flujo. Una lista blanca de IPs o dominios
sería más simple de implementar, pero es una práctica de seguridad débil
(fácil de evadir) y se descartó a propósito.