# Tareas Pendientes del TFG (`TAREAS_PENDIENTES_TFG.md`)

Este documento recoge las tareas aplazadas o que requieren revisión manual / consulta con el tutor tras aplicar el resto de mejoras de `PLAN_MEJORA_TFG.md`.

---

## 1. Preguntas al tutor y datos de entrega

- [ ] **Conclusiones en español (normativa UMA):** Preguntar al tutor (Cristian Martín Fernández) si, al presentarse la memoria en inglés en la ETSI Informática (UMA), es obligatorio incluir una sección de *Conclusiones y líneas futuras* en español en el Capítulo 8 (además del *Resumen* inicial).
- [ ] **Fecha de defensa (`main.tex`):** Actualizar `defenseDate = {septiembre de 2025}` en la portada blanca a la convocatoria/fecha real de defensa.
- [ ] **Agradecimientos (`main.tex`):** Redactar el texto definitivo de `umaacknowledgments` (sustituyendo `\textit{(TO DO)}`) o retirar el bloque si finalmente no se incluye.

---

## 2. Revisiones técnicas puntuales (decisión personal)

- [ ] **Cita errónea en Tabla 3.1 (`stateOfTheArt/stateOfTheArt.tex` vs. `references.bib`):** En la fila *Temporal Convolutional Networks (TCN)* aparece `MAD-TCN \cite{Yu2024}`, pero la entrada `Yu2024` en `references.bib` corresponde al artículo *DTAAD: Dual Tcn-attention networks for anomaly detection in multivariate time series data* (Yu, Lu & Xue, 2024). Revisar si cambiar el nombre en la tabla a `DTAAD` o sustituir la referencia por el artículo real de `MAD-TCN`.
- [ ] **Comentario `% TODO` en `systemArchitecture/systemArchitecture.tex` (alrededor de la Tabla 5.1):** Existe un comentario `% TODO` pendiente sobre si documentar o no la política de retención de tópicos de Redpanda en `Table 5.1` (`tab:kafka-topic-design`). Revisarlo para añadir la política de retención o eliminar el comentario.
- [ ] **Versión de Grafana (`systemImplementation/systemImplementation.tex`):** Verificar si `Grafana 13.1` (`spark-lakehouse-grafana:13.1.0-questdb-0.1.8`) corresponde a la versión upstream oficial de Grafana o a un tag interno de la imagen personalizada, y matizarlo si hiciera falta.
- [ ] **Revisión manual de referencias en `references.bib` (URLs y campos intactos por seguridad):**
  - `esrel2025fault`: añadir el campo `author`, que actualmente falta en la entrada `@inproceedings`.
  - `docker`, `vscode` y `apache_iceberg`: valorar sustituir las fuentes de Wikipedia / Google Cloud (`?hl=en-419`) por la documentación oficial (`docs.docker.com`, `code.visualstudio.com`, `iceberg.apache.org`).
  - `mohna2024medallion`: comprobar el año real de publicación (`2022` en el campo `year` frente a la clave `mohna2024medallion`).

---

## 3. Capítulo 7 — Testing and Evaluation (pendiente de repetir evaluación)

> Todo el Capítulo 7 (`testingEvaluation/`) se ha dejado sin modificar a la espera de repetir las pruebas y experimentos. Al actualizarlo, aplicar también estas mejoras:

- [ ] **Homogeneizar la comparativa ML a 9 canales (incluyendo `vibration_rms`):** Entrenar y evaluar `GRU-AE`, `LSTM-AE` y `RNN-AE` bajo el mismo contrato de 9 canales (`Table 7.5` y `Table 7.6`) para evitar comparar un LSTM de 9 canales contra GRU/RNN de 8 canales.
- [ ] **Alinear `NFR-06` (antes `NFR-07`) con las métricas medidas:** Comprobar que la evaluación reporte *Detection Rate, False Positive Rate* y *Detection Lead Time*, o bien ajustar la redacción de `NFR-06` en `requirementsAnalysis/requirementsAnalysis.tex` a las métricas finales evaluadas.
- [ ] **Añadir verificación de `fault-review` (`UC-04`):** Incluir una subsección breve o prueba extremo a extremo verificando agrupación de episodio → confirmación de etiqueta → reentrenamiento de mappers en MLflow.
- [ ] **Añadir Matriz de Verificación de Requisitos (`FR-01..12` y `NFR-01..08`):** Cerrar explícitamente la trazabilidad entre el Capítulo 4 y el Capítulo 7.
- [ ] **Añadir gráficas en `7.4`–`7.5`:** Incorporar al menos (1) curvas de pérdida / histograma de error de reconstrucción y (2) serie temporal de `anomaly_score` frente a `warning_threshold` / `anomaly_threshold` + atribución por canal (`feat_share_*`) durante una inyección de fallo.
- [ ] **Pulir estilo y estructura de `dataPipelineEvaluation.tex` y `productionTrainingCapture.tex`:**
  - Cambiar `\section{Evaluation: Data pipeline evaluation}` por `\section{Streaming Data Pipeline Soak Evaluation}` y contextualizar la transición entre la campaña de estabilidad de infraestructura (noviembre) y la campaña productiva completa (diciembre).
  - Suavizar expresiones enfáticas tipo IA en `dataPipelineEvaluation.tex` (*"Crucially"*, *"definitively proving"*, *"insidious"*, *"mission-critical"*, y cambiar *"Hard real-time stream parity"* por *"Zero-lag micro-batch parity"*).
  - Unificar ortografía británica en `dataPipelineEvaluation.tex` (`centred`, `totalling`, `totalled`, `travelled`) y pulir la frase telegráfica de `productionTrainingCapture.tex:91`.

---

## 4. Apéndices (`appendices/`)

> Todos los apéndices (A, B, C y D) y sus archivos adjuntos se han dejado intactos para actualizarlos cuando el sistema y la evaluación sean definitivos:

- [ ] **Apéndice A (`Installation Manual`):**
  - Añadir `fault-review` a la lista de imágenes compiladas por `docker compose up -d --build`.
  - Matizar el nombre de modelo registrado por defecto (`agv-gru-autoencoder`) y actualizar la etiqueta de captura de ejemplo (`factory-2026-12-11` o la nueva captura definitiva).
  - Revisar `Table A.1` (`tab:service_ports`) para documentar el puerto `8080` de `platform-portal` (si sigue expuesto) y aclarar en la nota inferior el acceso interno de `fault-review` vía proxy de `digital-twin`.
- [ ] **Apéndice B (`User Manual`):** Completar la redacción del manual de usuario.
- [ ] **Apéndice C (`Training Run Record`):** Añadir `vibration_rms` a la lista de canales (actualmente solo lista 8) y actualizar los registros tras repetir la evaluación.
- [ ] **Apéndice D (`Deployment Manifests and Simulator Specification`):**
  - Sincronizar `appendices/compose/` con la configuración real: añadir `fault-review.yml`, incluirlo en `root.yml`, añadir `redpanda-net` a `digital-twin.yml`, añadir `iceberg-rest` y alias `production` en `spark.yml`, y actualizar `MLFLOW_REGISTERED_MODEL_NAME` en `ml-module.yml`.
  - Revisar si las columnas `plant_*` en `appendices/schema/fleet_anomalies.sql` siguen vigentes o son un residuo anterior.
  - Reformatear `D.5` (`complete_sensor_adaptation.md`) en LaTeX nativo tipografiado (con ecuaciones numeradas reales y sin el envoltorio conversacional de prompt `"You are an expert..."`).
