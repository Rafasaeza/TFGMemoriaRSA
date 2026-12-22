# Plan de Mejora y Edición del TFG (`PLAN_MEJORA_TFG.md`)

> **Alcance de esta revisión:** Documento completo (`main.tex`, preliminares, Capítulos 1–8, Apéndices A, C y D, `references.bib` y ficheros de soporte en `appendices/compose/`, `config/`, `schema/` y `prompt/`).
> **Exclusión aplicada:** Se deja fuera el **Apéndice B (*User Manual*)** según lo indicado, por encontrarse aún en elaboración.
> **Restricción respetada:** No se ha modificado ningún archivo `.tex`, `.bib` ni de configuración del proyecto.

---

## 1. Marco de Referencia y Diagnóstico Global

Se han tomado como referencia comparativa las dos memorias de la ETSI Informática (UMA) indicadas —ambas tutorizadas también por Cristian Martín Fernández, y la segunda con la misma plantilla en inglés y colaboración industrial con EDAG—:
- **`TFG_DEFINITIVO_PAC.pdf` (Alarcón Carrión, 2026):** destaca por su **ritmo visual equilibrado** (rara vez supera 1–1,5 páginas de prosa continua sin una tabla resumen, esquema de capas, diagrama de actividad o listado conciso), su **agrupación temática de tecnologías** (Capítulo 2), sus **matrices de verificación de requisitos y estado de funcionalidades** (Tablas 9.1 y 9.2) y la inclusión de conclusiones bilingües (inglés/español).
- **`memoria_yerayruiz.pdf` (Ruiz Suárez, 2022):** destaca por acompañar de forma sistemática cada experimento de ML con **tabla comparativa homogénea + gráfica de entrenamiento/error + visualización temporal sobre la señal**.

### Fortalezas actuales de tu memoria (lo que debes conservar)
Tu TFG tiene una **complejidad de ingeniería y una historia técnica muy superiores a la media**: un simulador físico en Rust compatible con VDA 5050, un pipeline streaming real (Mosquitto → Telegraf → Redpanda → Spark → Iceberg/MinIO + QuestDB/Grafana), un experimento *soak test* de 62,35 h donde descubres y resuelves un problema real $O(N^2)$ de metadatos en Iceberg, un gemelo digital 3D con orquestación de planta en Node-RED y un bucle *human-in-the-loop* (`fault-review`). La **Introducción** y el **Estado del Arte** tienen muy buen hilo argumental.

### Los 4 problemas transversales que más penalizan hoy el documento
1. **Desincronización entre iteraciones del proyecto (Coherencia):** Varias secciones conservan texto de etapas anteriores del desarrollo que contradice lo implementado después (p. ej., en Cap. 1 se dice que faltan por escribir la evaluación del detector y las conclusiones; en Cap. 1 y 3 se dice que Spark ingiere MQTT antes de Redpanda; en Cap. 8.2.4 se afirma como trabajo futuro que las etiquetas de fallos solo viven en el navegador porque no dio tiempo a crear una base de datos compartida, contradiciendo todo el servicio `fault-review` + SQLite de los Caps. 4, 5 y 6; y los YAML de `appendices/compose/` son copias antiguas sin `fault-review` ni la dependencia de `iceberg-rest`).
2. **Choque entre dos registros artificiales opuestos (Naturalidad / Anti-IA):** Conviven en la memoria **dos estilos de IA muy marcados y opuestos entre sí**:
   - *Registro IA Tipo A (grandilocuente/corporativo)* en `7.2 Data pipeline evaluation` y partes de Caps. 5–6: abuso de *«Crucially»*, *«definitively proving»*, *«insidious failure modes»*, *«hard real-time stream parity»*, *«mission-critical»*, *«first-class»*, *«seamlessly»*.
   - *Registro IA Tipo B (telegráfico, elíptico y críptico — hipercorrección «anti-slop»)* en `4.4.3`, `5.9 Fault Review`, partes de `6.4` y `7.3–7.5`: frases laberínticas o casi aforísticas, personificaciones extrañas (*«what a dashboard wants»*, *«the measurement the close owes to an answer»*, *«what only this tab knows»*, *«the server's sentence»*, *«teaching a mapper from zeros»*) que obligan a releer tres veces cada párrafo para entender qué hace el software.
3. **Desequilibrio de densidad visual:** Mientras `7.2` tiene tablas y gráficas excelentes, secciones muy complejas como `Technologies` (22 secciones planas sin tabla), `5.6.1` (un único `\item` de más de 2 páginas con 25 viñetas seguidas), `5.9 Fault Review` (bloques densísimos + pies de figura de 12 y 16 líneas que además se vuelcan íntegros al *List of Figures*) y `7.3–7.5` (cero gráficas de pérdida, reconstrucción o atribución por canal) resultan visualmente áridas.
4. **Inconsistencia ortográfica UK vs. US y 5 warnings de Biber:** Pese a definir inglés británico como norma del documento, se mezclan constantemente formas americanas y británicas (`catalog`/`catalogue`, `flavor`/`flavour` en la misma página, `normalization`/`standardisation`, `paralyze`, `centered`, `traveled`, `totaled`, `artifact`/`artefact`), y `references.bib` tiene errores sintácticos y bibliográficos.

---

## 2. Hoja de Ruta Priorizada (Impacto Alto → Medio → Pulido)

### Prioridad P0 — Críticos (errores visibles ante el tribunal y contradicciones directas)
1. **Eliminar notas de borrador olvidadas en `1.5 Document structure`** (`introduction/introduction.tex:119, 134–138`): quitar *"The evaluation of the detector itself remains to be written"* y *"The synthesis of the results is left to be written"*, e incluir el **Apéndice C** en el recuento (son 4 apéndices, no 3).
2. **Corregir portada (`main.tex:83–109` y `122–125`):** añadir tilde al apellido del tutor (**`Cristian Martín Fernández`**), actualizar `defenseDate = {septiembre de 2025}`, quitar el punto final en `titleES`, completar o retirar `umaacknowledgments` (`(TO DO)`) y descomentar `\SetAcknowledgmentsName{Acknowledgments}` si se deja.
3. **Resolver la contradicción de `8.2.4 A shared store for the known-fault label`** (`conclusions/conclusions.tex:60–65`): eliminar la afirmación falsa de que las etiquetas se guardan solo en el almacenamiento local del navegador, y reorientar esa línea futura a **integrar las etiquetas confirmadas en SQLite (`fault-review`) de vuelta en la capa Gold de Apache Iceberg** para reentrenamiento y analítica histórica multi-año.
4. **Alinear el flujo de ingesta en Cap. 1 (Objetivo 2) y Cap. 3 (`3.2.3`) con la arquitectura real:** Mosquitto → **Telegraf** → Redpanda (`fleet-vda5050-state`) → **Apache Spark** (Bronze/Silver), no Spark leyendo MQTT antes de Redpanda.
5. **Sincronizar `appendices/compose/` y `Table A.1` con la arquitectura descrita en Caps. 5–6:** añadir el Compose de `fault-review`, actualizar `spark.yml` (`iceberg-rest`, alias `production`), `digital-twin.yml` (`redpanda-net`), `ml-module.yml` (`MLFLOW_REGISTERED_MODEL_NAME`) y documentar el puerto `8080` de `platform-portal` (o cerrar su publicación si solo va por proxy).
6. **Unificar criterio de evaluación ML en Cap. 7 (`8 canales` vs. `9 canales`, `GRU` vs. `LSTM`, `Mamba` y métricas de `NFR-07`):**
   - Retirar o mover a trabajo futuro la promesa de evaluar **Mamba** en `stateOfTheArt.tex:114–116`.
   - Evitar comparar en la misma tabla (`Table 7.5`) el MSE de un `LSTM` de 9 canales contra `GRU`/`RNN` de 8 canales sin reportar el `LSTM` de 8 canales (o reentrenar `GRU` y `RNN` con los 9 canales —42 min de CPU— para una comparativa 100 % limpia y homogénea).
   - Alinear `NFR-07` (*Detection Rate, False Positive Rate, Detection Lead Time*) con lo que realmente mide la Sección `7.5` (o calcular esas tres métricas sobre las inyecciones, o ajustar la redacción de `NFR-07`).

### Prioridad P1 — Mejoras importantes de legibilidad, estructura y naturalidad (anti-IA)
7. **Reescribir la prosa críptica de `4.4.3` y `5.9 Fault Review`** y añadir argumentos cortos `\caption[Título corto]{...}` en las Figuras `5.7`, `5.8` y `5.9` para no inundar el *List of Figures*.
8. **Suavizar el tono hiperbólico/IA de `7.2 Data pipeline evaluation`** (sustituir *«Hard real-time»* por *«near-real-time / zero-lag micro-batching»*, eliminar *«Crucially»*, *«definitively proving»*, *«insidious»*, etc.).
9. **Añadir elementos visuales clave donde hoy hay muros de texto:**
   - Tabla resumen del stack y agrupación temática en **Capítulo 2 (`Technologies`)**.
   - Tabla del esquema Silver (en lugar de 25 viñetas seguidas) y tabla resumen de decisiones/alternativas en **Capítulo 5**.
   - Matriz de segmentación de redes Docker, tabla de parámetros físicos del simulador y tabla de endpoints/tablas SQLite de `fault-review` en **Capítulo 6**.
   - Gráficas de curvas de entrenamiento / *score* temporal ante fallo + **Matriz de Verificación de Requisitos (`FR`/`NFR`)** en **Capítulo 7** (al estilo de `TFG_DEFINITIVO_PAC.pdf`, Cap. 9).
   - Síntesis de cumplimiento de los **5 Objetivos** en **Capítulo 8** (y verificar si necesitas incluir subsección de *Conclusiones en español* por normativa UMA).
10. **Reformatear la especificación física del Apéndice D (`complete_sensor_adaptation.md`):** hoy se imprime como código plano Markdown con `$$ \frac{...} $$` sin renderizar y con encabezado de prompt (`"You are an expert Systems & Robotics Engineer..."`).

### Prioridad P2 — Pulido formal, bibliografía y consistencia fina
11. **Corregir los 5 warnings y erratas de `references.bib`** (`//Posiblemente quitar`, `month=July`, `and authors`, autor faltante en `esrel2025fault`, confusión `MAD-TCN` vs. `DTAAD` en `Yu2024`, citas a Wikipedia).
12. **Renumerar `NFR-01..09`** (falta `NFR-05`) y ordenar secuencialmente las tablas **`UC-01` a `UC-11`** en Capítulo 4.
13. **Pasada global de ortografía British English** y limpieza de nomenclatura (`ILP`, `SOH`, `TTL`, `WAL`) y archivos huérfanos (`simulatorPhysicsValidation.tex`, `aEncajar/`).

---

## 3. Plan Detallado por Secciones del Documento

---

### 3.0. Portadas, Preliminares y Nomenclatura (`main.tex`, `abstract/`, `nomenclature/`)

#### Coherencia y rigor
- **`main.tex:88, 105` — Nombre del tutor sin tilde:** aparece `Cristian Martin Fernández`. Debe ser **`Cristian Martín Fernández`**.
- **`main.tex:109` — Fecha de defensa obsoleta:** `defenseDate = {septiembre de 2025}` quedó de la plantilla original.
- **`main.tex:83–86, 100–103` — Puntuación en títulos de portada:** `titleES` acaba en `. }` (con punto final y espacio extra) y `titleEN` acaba en espacio extra. Ninguno de los dos títulos debe llevar punto final en portada.
- **`main.tex:122–125` — Agradecimientos:** contiene `\textit{(TO DO)}` y tiene comentado `% \SetAcknowledgmentsName{Acknowledgments}` (lo que genera título en español en una memoria en inglés).
- **`main.tex:18, 20` — Paquetes de plantilla innecesarios:** `\usepackage{blindtext}` y `\usepackage{mwe}` (este último solo lo usa el fichero no incluido `simulatorPhysicsValidation.tex`).
- **`abstract/resumen.tex:5, 7` y `abstract/abstract.tex:5, 7, 9`:** se usan saltos forzados `\\` al final de párrafo además de línea en blanco, provocando doble salto irregular. En LaTeX basta dejar una línea en blanco entre párrafos.
- **`nomenclature/nomenclature.tex`:**
  - **Añadir siglas usadas en el cuerpo sin entrada o sin definir en primera aparición:** `ILP` (*InfluxDB Line Protocol*, aparece directamente en `Fig. 5.2` y `Fig. 5.6` sin haberse definido antes en el texto), `SOH` (*State of Health*, mientras `SOC` sí está), `TTL` (*Time To Live*), `WAL` (*Write-Ahead Log*).
  - **Revisar siglas apenas usadas o huérfanas:** `HDFS`, `SGD`, `SIMD` aparecen una sola vez de pasada; mantenerlas no rompe nada, pero conviene que todas las siglas propias del pipeline sí estén.

#### Naturalidad del texto (anti-IA)
- En `abstract/abstract.tex:5`: *"This is where the idea for this project came from, developed in collaboration with EDAG..."* y línea 9: *"The system is rounded off by a visual monitoring and alerting tool..."* suenan algo coloquiales frente al resto del abstract.
  - **Antes (`abstract/abstract.tex:4–5`):**
    > `Only through appropriate processing and analysis is it possible to transform this data into useful knowledge for strategic decision-making. This is where the idea for this project came from, developed in collaboration with EDAG, a leading organisation in the industrial sector.\\`
  - **Propuesta:**
    > `Operational value emerges only when these streams are systematically processed and analysed to support maintenance decisions. Motivated by this need, this project was developed in collaboration with EDAG Engineering Group within an industrial smart-manufacturing initiative.`

---

### 3.1. Capítulo 1 — Introduction (`introduction/introduction.tex` y `methodology/methodology.tex`)

*(Nota: la estructura general y el hilo argumental de Motivación → Objetivos → Alcance/Limitaciones → Metodología → Estructura funcionan muy bien; las propuestas aquí son de coherencia factual y pulido).*

#### Coherencia y rigor
1. **Notas de borrador sin borrar en `1.5 Document structure` (`introduction.tex:134–136`):**
   - Línea 134: *"Reports a sustained run of the data pipeline. **The evaluation of the detector itself remains to be written.**"* → Actualizar para reflejar la evaluación del escenario de producción, comparativa `GRU`/`LSTM`/`RNN` e inyección de fallos ya redactadas en el Capítulo 7.
   - Línea 136: *"The synthesis of the results **is left to be written with the final evaluation.**"* → Actualizar para resumir las conclusiones y reflexión personal ya redactadas en el Capítulo 8.
2. **Omisión del Apéndice C en `1.5 Document structure` (`introduction.tex:119, 138`):**
   - Dice *"three supplementary appendices"* y cita solo A, B y D (`app:installation_manual`, `app:user_manual`, `app:deployment`), omitiendo el **Apéndice C (`app:training_run_record`, *Training Run Record*)**.
3. **Contradicción arquitectónica en `1.2 Objectives`, Objetivo 2 (`introduction.tex:72–73`):**
   - Dice: *"Apache Spark is used to ingest raw streams, cleanse null fields, append ingestion timestamps, and standardise data structures. Cleaned events are to be published to a Redpanda event broker."*
   - En la plataforma real: **Telegraf** puentéa los mensajes crudos de Mosquitto (MQTT) a **Redpanda** (`fleet-vda5050-state`), y **Apache Spark** consume desde Redpanda para persistir Bronze sin modificar y extraer/publicar *features* limpias en Silver (`fleet-features`). Conviene ajustar esas 4 líneas para que el Objetivo 2 coincida exactamente con los Capítulos 5 y 6.
4. **Omisión del Gemelo Digital 3D, Orquestador Node-RED y `fault-review` en `1.2 Objectives`:**
   - El Objetivo 4 (`84`) promete *"map detected anomalies to clear, non-ambiguous diagnostic labels for human interpretability"*, y en el Capítulo 8 (`conclusions.tex:12`) destacas el aprendizaje *human-in-the-loop* como **uno de los aportes más significativos del TFG**, pero en los Objetivos 4 y 5 de la Introducción no se menciona ni el mecanismo *human-in-the-loop* ni el gemelo digital 3D / orquestador de fábrica. Añadir media frase en los Objetivos 1, 4 y 5 prepara mucho mejor al lector.
5. **Cambio de nombre de proyecto sin explicar: `Metys` vs. `ILTIS`:**
   - `introduction.tex:97` dice que el trabajo contribuye al proyecto **Metys** (`\cite{edagMetys}`), pero en `methodology/methodology.tex:16` (incluido dentro del mismo Capítulo 1) dice que las especificaciones iniciales provienen del proyecto **ILTIS**. Si `ILTIS` es un subproyecto interno dentro de `Metys` (o el nombre anterior), conviene aclararlo en una frase; si es una errata o nombre confidencial antiguo, unificarlo.
6. **Erratas puntuales:**
   - `methodology/methodology.tex:17`: `echnologies` → `technologies`.
   - `introduction/introduction.tex:40`: `paralyze` (US) → `paralyse` (UK).
   - `introduction/introduction.tex:48`: *"...is extensive, however, a significant gap..."* (*comma splice* en inglés académico) → *"...is extensive; however, a significant gap..."*.
   - `introduction/introduction.tex:59`: quitar `\\` final.
   - `introduction/introduction.tex:96`: revisar/limpiar comentario `%Review: Dazu würde ich noch mehr schreiben...` si ya está resuelto.

#### Legibilidad y densidad visual
- **Sección `1.4 Methodology` (`methodology.tex:41–53`):** la lista numerada de los 7 sprints de dos semanas (`1.4.3.2 Sprint Planning`) ganaría mucha presencia visual —siguiendo el estilo de `TFG_DEFINITIVO_PAC.pdf` (Cap. 3)— convirtiéndola en una **tabla compacta de roadmap de sprints** (`Sprint | Duration | Core Deliverable | Related Chapters`) o un pequeño diagrama de fases/hitos en TikZ.
- **Sección `1.1 Motivation` (`introduction.tex:10–29`):** las dos listas consecutivas de tareas de AGV y AMR pueden condensarse opcionalmente en una **tabla comparativa breve AGV vs. AMR** (*Guidance*, *Flexibility*, *Environment*, *Typical Tasks*), más visual y académica que dos listas de viñetas casi paralelas.

---

### 3.2. Capítulo 2 — Technologies (`technologies/technologies.tex`)

#### Estructura y densidad visual (Impacto ALTO)
- **Problema actual:** El capítulo tiene **22 `\section{...}` planas consecutivas** (`2.1 Git` hasta `2.22 Web Services: FastAPI`) sin ningún criterio de ordenación evidente (salta de `Rust` a `VS Code`, luego `Mosquitto`, luego `Draw.io`, luego `Redpanda`...) y llena dos páginas del Índice General (*Table of Contents*) con entradas de primer nivel de 3 líneas cada una.
- **Comparación con referencias:** En `TFG_DEFINITIVO_PAC.pdf`, el Capítulo 2 agrupa las herramientas por **subsistema o función** en 5–6 secciones con subsecciones concisas.
- **Propuesta estructural y visual:**
  1. Abrir el capítulo con una **Tabla Resumen del Stack Tecnológico** (`Layer / Subsystem | Technology | Role in the Platform`), que sirve de mapa mental antes de entrar al Estado del Arte y la Arquitectura.
  2. Agrupar las 22 entradas en **6 `\section` temáticas** con `\subsection`s:
     - `2.1 Programming Languages and Development Tooling` (Python, Rust, Visual Studio Code, Git, Bitbucket, Jira, Draw.io).
     - `2.2 Containerisation and Edge Orchestration` (Docker & Docker Compose, Node-RED).
     - `2.3 Industrial Messaging and Event Streaming` (Eclipse Mosquitto / MQTT, Telegraf, Redpanda & Redpanda Console).
     - `2.4 Stream Processing and Data Lakehouse` (Apache Spark Structured Streaming, Apache Iceberg, MinIO, PostgreSQL — *actualmente omitido pese a sostener el catálogo JDBC de Iceberg*).
     - `2.5 Operational Storage and Observability` (QuestDB, Grafana).
     - `2.6 Machine Learning, MLOps and Interactive Review` (PyTorch, scikit-learn, MLflow, FastAPI, SQLite — *omitido pese a sostener `fault-review`* —, React & Three.js).

#### Naturalidad del texto (anti-IA / tono de folleto comercial)
Las primeras secciones (`Git`, `Bitbucket`, `Jira`, `Docker`, `Apache Iceberg`) tienen frases calcadas de páginas promocionales (*"confident deployment in a single place"*, *"helps teams of any size plan, track and deliver work... keeping everyone aligned around a single source of truth"*), mientras las últimas (`React and Three.js`, `FastAPI`) están escritas en un registro técnico mucho más sobrio. Conviene homogeneizar las primeras al tono técnico del resto:
- **Antes (`technologies.tex:10` — Bitbucket):**
  > `Bitbucket is a Git-based code hosting and collaboration platform built for development teams. It brings together code review, automated testing and confident deployment in a single place, and it integrates natively with Jira and Trello so that the whole software team can coordinate around a shared project.`
- **Propuesta:**
  > `Bitbucket is a Git-based source-code hosting platform developed by Atlassian that supports repository management, pull-request reviews, and CI/CD pipeline integration. Because EDAG uses Bitbucket internally alongside Jira for issue tracking, adopting both tools ensured direct alignment with the company's engineering workflow.`

---

### 3.3. Capítulo 3 — State of the Art (`stateOfTheArt/stateOfTheArt.tex`)

*(Nota: este capítulo es sólido, bien estructurado en torno a los tres ejes de diseño y con buena progresión hacia GRU-AE y Data Lakehouse. Solo requiere cuatro ajustes puntuales de coherencia y rigor).*

#### Coherencia y rigor
1. **Promesa incumplida sobre Mamba / SSMs (`stateOfTheArt.tex:114–116`):**
   - El texto afirma en presente: *"While the GRU-AE constitutes the core operational detector, the framework also contemplates the integration of modern State-Space Models (in particular Mamba-style architectures) as a complementary benchmark... **Their evaluation alongside the GRU-AE allows a controlled comparison** between a mature, production-ready baseline and a state-of-the-art sequential alternative."*
   - En el Capítulo 7 **no se evalúa Mamba** (se comparan `GRU-AE`, `LSTM-AE` y `RNN-AE`).
   - **Propuesta:** reformular esas tres frases para presentar **LSTM-AE y RNN-AE** como los *benchmarks* recurrentes evaluados empíricamente junto a GRU-AE en este trabajo, y mencionar los modelos de espacio de estados (**Mamba / MambaAD**) explícitamente como línea futura prometedora para secuencias más largas.
2. **Cita errónea en Tabla 3.1 (`stateOfTheArt.tex:94` vs. `references.bib:419`):**
   - En la fila *Temporal Convolutional Networks (TCN)* escribes `MAD-TCN \cite{Yu2024}`, pero la entrada `Yu2024` en tu `.bib` es el artículo **`DTAAD: Dual Tcn-attention networks for anomaly detection in multivariate time series data`** (Yu, Lu & Xue, *Knowledge-Based Systems*, 2024). Cambia `MAD-TCN` por `DTAAD` (o cita el artículo real de `MAD-TCN` si querías referirte a otro trabajo).
3. **Flujo Spark vs. Broker en `3.2.3` (`stateOfTheArt.tex:221–222`):**
   - Igual que en el Objetivo 2 de la Introducción, describe a Spark ingiriendo payloads MQTT crudos y publicando después en Redpanda/Kafka. Conviene describir el patrón general (puente de protocolo ligero desde MQTT hacia un *event log* tipo Kafka/Redpanda consumido por motores *stream processing* como Spark) para no contradecir tu propio diseño del Capítulo 5.
4. **Conectar `3.1.6 Root-Cause Analysis` con el enfoque *Human-in-the-Loop* (`stateOfTheArt.tex:181–186`):**
   - En las líneas 182–183 dices que mapear las firmas de residuos a reglas de dominio convierte la salida continua en etiquetas diagnósticas, pero en tu sistema real (`UC-04`, `5.9`) no usas reglas fijas escritas a mano, sino **clasificación supervisada incremental (*human-in-the-loop*) confirmada por el operario** (`agv-relevance-mapper` y `agv-fault-mapper`). Añadir 3–4 líneas al final de `3.1.6` introduciendo el concepto de *human-in-the-loop fault attribution* dará respaldo teórico directo a los Capítulos 4, 5 y 8.

---

### 3.4. Capítulo 4 — Requirements Analysis and Specification (`requirementsAnalysis/requirementsAnalysis.tex`)

#### Coherencia y rigor
1. **Salto en la numeración de Requisitos No Funcionales (`requirementsAnalysis.tex:81–83`):**
   - Se pasa de `NFR-04` (*Data Persistence*) directamente a `NFR-06` (*Extensibility*). Falta **`NFR-05`**. Renumerar `NFR-06..09` a `NFR-05..08` (o reincorporar el `NFR-05` eliminado, por ejemplo latencia de *streaming* / tiempo de respuesta, que además se evalúa en el Cap. 7).
2. **Desajuste entre `NFR-07` (`requirementsAnalysis.tex:85`) y el Capítulo 7:**
   - `NFR-07` exige textualmente: *"The system shall support the evaluation of anomaly detection models using **Detection Rate, False Positive Rate, and Detection Lead Time**."*
   - En el Capítulo 7 (`Section 7.5`) no aparece ninguna de esas tres métricas. Debes decidir si: (a) añades esas tres métricas en la tabla de inyección de fallos del Cap. 7, o (b) ajustas `NFR-07` a las métricas realmente soportadas y registradas (error de reconstrucción MSE por ventana/canal, umbrales estadísticos de validación y clasificación por episodio/escenario).
3. **`FR-02` menciona *cobots* (`requirementsAnalysis.tex:48`):**
   - *"autonomous mobile robots (AMRs), automated guided vehicles (AGVs), and collaborative robots (cobots)."* — En ningún otro punto del TFG vuelve a mencionarse un *cobot*, y `FR-12` restringe la conexión exclusivamente a flotas que hablen **VDA 5050** (estándar específico de AGV/AMR, no de brazos colaborativos fijos). Conviene quitar *cobots* de `FR-02` o matizar *"any mobile robotic asset compliant with VDA 5050"*.
4. **Diagrama de secuencia `4.4.4 Inspect historical data` (`fig:sd-history`, líneas 637–655):**
   - Muestra al actor `Operator` enviando mensajes directamente a `Iceberg`, cuando Iceberg es un formato de tabla/catálogo REST sin interfaz de usuario para operarios (las consultas históricas requieren un motor como Spark SQL / PyIceberg). Conviene etiquetar el participante intermedio como `Query Engine (Spark / PyIceberg)` → `Iceberg Catalog & MinIO`.

#### Estructura y legibilidad visual
1. **Orden no secuencial de las tablas de Casos de Uso (`requirementsAnalysis.tex:141–509`):**
   - Actualmente aparecen en el orden: `UC-01`, `UC-02`, **`UC-09`, `UC-10`, `UC-11`**, `UC-03`, `UC-05`, `UC-04`, `UC-06`, `UC-07`, `UC-08`. Cuando alguien busca `UC-04` o `UC-03` hojeando el PDF, cree que faltan.
   - **Propuesta:** ordenar las fichas numéricamente de `UC-01` a `UC-11` (o renumerar los IDs para que coincidan con el orden del flujo), y añadir al principio de `4.1` o `4.3` una **tabla índice compacta** o agrupación visual por subsistema, evitando 15 páginas seguidas de cajas idénticas (que además están provocando 7 advertencias `Infinite glue shrinkage found in box being split` en `build.log`).
2. **Muro de texto ilegible en `4.4.3 Classify anomaly` (`requirementsAnalysis.tex:595`):**
   - Mientras las demás subsecciones de diagramas de secuencia (`4.4.1`, `4.4.2`, `4.4.4`, `4.4.5`) tienen **3 a 10 líneas claras**, `4.4.3` es un **bloque único de 270 palabras** lleno de detalles internos de implementación y frases crípticas.

#### Naturalidad del texto (anti-IA Tipo B — prosa críptica)
- **Antes (`requirementsAnalysis.tex:595`, fragmento):**
  > `When a label arrives, fault review measures the analysis window, which is the scored window whose own span is centred on the worst window of the episode, writes each plant channel as a deviation from the normal the scoring model was taught as normal, an artefact it reads once per model version from MLflow, and freezes the resulting vector with its provenance before the relevance and fault mappers are fitted again. ... That one is measured when the episode closes, without the operator being asked again, and it is why the incident answers with the seconds still to come rather than with a dead end. What that does refuse is the incident, which measures those same seconds again and answers with the reason rather than teaching a mapper from zeros.`
- **Propuesta (clara, académica y acorde al nivel de detalle de un diagrama de secuencia en Cap. 4, dejando las reglas finas de ventana para Cap. 5.9):**
  > `UC-04 begins once UC-03 has published an anomalous window to fleet-anomalies. The fault-review service consumes and buffers these windows locally, grouping consecutive elevated readings of the same vehicle into an episode without querying QuestDB. Through the digital twin interface, the operator inspects the episode percentiles and either marks the episode as a false positive or confirms a fault label. Upon confirmation, the service extracts the peak-centred analysis window, normalises its channel percentiles against the baseline reference artifact stored in MLflow for the active model version, persists the frozen feature vector, and retrains both the relevance and fault classifiers. If the operator submits a label while the episode is still ongoing, the label is recorded immediately, whereas feature-vector extraction and incident creation are deferred until the episode closes and the full post-peak window becomes available.`

---

### 3.5. Capítulo 5 — System Architecture Design (`systemArchitecture/systemArchitecture.tex`)

#### Legibilidad y densidad visual (Impacto MUY ALTO)
1. **Tabla resumen de Decisiones Arquitectónicas y Alternativas (nueva, al final de `5.2` o inicio del capítulo):**
   - A lo largo de `5.4–5.8` justificas muy bien por qué eliges Mosquitto, Redpanda, Telegraf (frente a Kafka Connect), Spark, MinIO (frente a HDFS/AWS S3), Iceberg (frente a Delta Lake y Hudi) y QuestDB. Reunir esas decisiones en una **tabla comparativa de media página** (`Tier | Selected Tool | Alternatives Evaluated | Key Architectural Drivers`) multiplica la claridad del capítulo.
2. **Convertir el `\item` gigante de `5.6.1 Job 2: Bronze to Silver` (`systemArchitecture.tex:290`) en subsecciones + tabla:**
   - Hoy el punto `2.` de una lista `\enumerate` ocupa más de dos páginas e incrusta dos `\paragraph` y una lista vertical de **25 viñetas** con las columnas de `fleet_features`.
   - **Propuesta:** sacar `Job 1`, `Job 2` y `Job 3` a `\subsubsection`s limpias y sustituir las 25 viñetas por una **Tabla del Esquema Silver** agrupada por dominio (`Identity & Metadata [6]`, `Kinematics [5]`, `Battery [6]`, `Motor & Vibration [8]`, `Diagnostic Flag [1]`), marcando con una columna `ML Input` los **9 canales** que entran al autoencoder.
3. **Pies de figura gigantescos en `5.9 Fault Review` (`fig:fault-review-lifecycle`, `fig:review-card-lifecycle` y `fig:review-worked-example`, líneas `664–667`, `753–765`, `819–835`):**
   - `fig:review-card-lifecycle` tiene un `\caption{...}` de **12 líneas** y `fig:review-worked-example` otro de **16 líneas** llenas de explicación narrativa y horas concretas (`17:48:23`, `17:49:10`, `17:19:29`).
   - **Efecto colateral grave en LaTeX:** al no usar el argumento opcional `\caption[Título corto para el índice]{Pie breve}`, LaTeX copia esas 12 y 16 líneas enteras dentro del **`\listoffigures`** al inicio del TFG, rompiendo la estética del índice de figuras.
   - **Propuesta:** dejar pies de figura de **1–2 líneas descriptivas** con `\caption[Título corto]{...}` y pasar la explicación del flujo (resumida y limpia) al cuerpo del texto o al Capítulo 6.
4. **Etiquetas informales dentro de `fig:review-card-lifecycle` (`systemArchitecture.tex:689–710`):**
   - Cambiar títulos de banda como *"what the store knows, so a reload puts it back"* y *"what only this tab knows, so a reload erases it"* por etiquetas técnicas estándar: **`Server-persisted states (SQLite)`** y **`Ephemeral client UI states (browser tab)`**; y en los nodos cambiar *"the operator's own words"* / *"the server's sentence, in an alert line"* por *`Label selected / entered`* y *`Request rejected (HTTP error displayed)`*.

#### Coherencia y rigor
1. **Lista de canales ML incompleta en `5.8.1` (`systemArchitecture.tex:447`):**
   - Enumera solo **8 canales** (*"forward linear velocity, yaw rate, battery voltage, current and temperature, and motor current, temperature and power"*), olvidando **`housing vibration RMS`**, pese a que en la línea `582` del mismo capítulo sí dice *"the nine error shares the detector published"* y en `6.8.1` (`systemImplementation.tex:424–434`) lista los 9 canales.
2. **Tabla `5.1` (`tab:kafka-topic-design`, línea 201) incompleta:**
   - En `fleet-anomalies`, la columna `Consumed by` indica solo *"Telegraf, which writes QuestDB"*, olvidando al servicio **`Fault review`**, que aparece consumiendo ese mismo tópico justo debajo en la Figura `5.2` (`línea 238`) y en la Sección `5.9`.
3. **Comentario `TODO` pendiente (`systemArchitecture.tex:156`):** revisar si quieres añadir la política de retención en `Table 5.1` o retirar el comentario.
4. **Spoiler numérico del Capítulo 7 en `5.7.3` (`systemArchitecture.tex:377`):**
   - Adelanta todos los números exactos del *soak test* (`128 GiB`, `321 MB`, `61,000 files`, `180 ms`). En Arquitectura basta motivar conceptualmente el *small-files & metadata bloat problem* y referenciar la Sección `7.2` para la evidencia empírica, evitando repetir dos veces la misma historia con las mismas cifras.
5. **Solapamiento entre `5.9 Fault Review` y `6.11 Fault Review Implementation`:**
   - `5.9` baja a detalles puramente de implementación frontend/HTTP (polling cada 1 s de dos endpoints separados, reintentos de dos llamadas HTTP en un botón `Accept` y trazas con timestamps reales de una mañana de pruebas), mientras que `6.11` en el capítulo de Implementación ocupa solo 12 líneas. Mover la mecánica HTTP/UI y el ejemplo temporal al Capítulo `6.11` equilibrará ambos capítulos.

#### Naturalidad del texto (anti-IA Tipo B — prosa elíptica y personificaciones)
`5.9 Fault Review` (`líneas 554–847`) es la sección que más necesita una pasada de claridad en todo el TFG. Ejemplo concreto:
- **Antes (`systemArchitecture.tex:670`):**
  > `Three things the drawing leaves out, because none of them is a state. The measurement the close owes to an answer that arrived early is one: it changes no state, since the episode was already confirmed and closed, and an answer that only waited for its seconds teaches the same mapper as one given later. A service start makes the same measurement for the episodes that closed while it was stopped, because the close is not a promise that survives a restart, and a false alarm is the case that needs it most: being irrelevant, it opens no incident and so has no later step that could notice.`
- **Propuesta (misma precisión técnica, inglés académico natural y directo):**
  > `Figure 5.6 omits three background operations because they do not introduce additional lifecycle states: (i) deferred vector extraction when an episode closes after an early operator confirmation; (ii) startup recovery, which computes pending vectors for episodes that closed while the service was offline (particularly relevant for false positives, which do not open an incident that would trigger a later measurement); and (iii) leave-one-out logging upon incident creation together with sample deduplication upon resolution, ensuring each confirmed fault updates the classifier once rather than twice.`

Otro ejemplo de personificación innecesaria:
- **Antes (`systemArchitecture.tex:119`):** `The platform keeps two copies of the telemetry, because a dashboard and a training scan do not want the same store.`
- **Propuesta:** `The platform maintains two separate representations of telemetry because live operational dashboards and offline training scans impose fundamentally different query patterns.`

---

### 3.6. Capítulo 6 — System Implementation (`systemImplementation/systemImplementation.tex`)

#### Coherencia y rigor (frente a los manifiestos reales del repositorio)
1. **Desincronización con `appendices/compose/` (Impacto ALTO):**
   - `systemImplementation.tex:47, 50, 528–534` describe el contenedor **`fault-review`** en `redpanda-net` y `ml-net`, y afirma que **`digital-twin`** se une también a `redpanda-net` para hacerle de proxy. Sin embargo:
     - En `appendices/compose/root.yml` **no se incluye ningún `fault-review`** (ni existe `appendices/compose/fault-review.yml`).
     - En `appendices/compose/digital-twin.yml:28–30`, `digital-twin` **solo se conecta a `mqtt-net`**.
     - En `appendices/compose/platform-portal.yml:14–15`, `platform-portal` expone `"8080:8080"` al host, pero `systemImplementation.tex:512` da a entender que solo se consulta internamente vía proxy desde `digital-twin` (`:8090/services`) y `Table A.1` no lista el puerto `8080`.
     - En `appendices/compose/spark.yml`, los servicios de Spark **no tienen `iceberg-rest` en `depends_on`** (contradiciendo `systemImplementation.tex:270`), y `spark-anomaly-detector` sigue teniendo variables heredadas `ML_MODEL_CONTRACT_PATH` (`línea 136`, contradiciendo `systemImplementation.tex:435`) y `MLFLOW_MODEL_STAGE=Production` (`línea 150`, contradiciendo el uso del alias `production` en `líneas 452, 465`).
     - En `appendices/compose/ml-module.yml:70`, `MLFLOW_REGISTERED_MODEL_NAME` vale por defecto `agv-anomaly-detector` en lugar de `agv-gru-autoencoder`.
2. **Encabezado duplicado en `6.7.3 Bronze Ingestion Job` (`systemImplementation.tex:298` y `303`):**
   - Aparece `\paragraph{Ingestion and Storage Configuration}` **dos veces seguidas** con el mismo título exacto. Renombrar el segundo a `\paragraph{Micro-batch Trigger Cadence.}`.
3. **Versión de Grafana (`systemImplementation.tex:471` y `grafana.yml:6`):**
   - Dice *"a Grafana 13.1 image"* (`spark-lakehouse-grafana:13.1.0-questdb-0.1.8`). Conviene aclarar si `13.1.0` es el tag interno de tu imagen personalizada o verificar la versión base oficial de Grafana usada en el `Dockerfile`, ya que un miembro del tribunal familiarizado con Grafana puede extrañarse si piensa en la numeración upstream.
4. **Regla de persistencia de alertas (3 / 5 ventanas consecutivas):**
   - En `appendices/deployment.tex:65` explicas una regla muy importante del detector: *"`SUSPICIOUS` requires five consecutive elevated windows of the vehicle and `ANOMALY` three."* Sin embargo, en `6.8.3 Real-time scoring` (`systemImplementation.tex:456–465`) y en `5.8.4` (`Table 5.3`) **no se menciona esta regla de histéresis/persistencia**, dando a entender que basta una única ventana para disparar `SUSPICIOUS` o `ANOMALY`. Conviene mencionarla explícitamente en `5.8.4` o `6.8.3`.
5. **Mezcla `flavor` / `flavour` en la misma sección (`systemImplementation.tex:450` vs. `465`):** unificar a `flavour` (UK).

#### Legibilidad y densidad visual
1. **En `6.3.2 Network Segmentation` (`líneas 42–54`):** añadir una **Tabla Matriz Servicios × Redes Bridge** (`mqtt-net`, `redpanda-net`, `lakehouse-net`, `questdb-net`, `ml-net`). Permite comprobar el aislamiento de red de un vistazo en vez de leer cinco párrafos densos de nombres de contenedores.
2. **En `6.4 Vehicle Simulation and Physical Modelling` (`líneas 92–154`):** añadir una **Tabla de Parámetros Físicos y de Sensores del Simulador** (masa, radio de rueda $0.10\text{ m}$, vía $0.50\text{ m}$, reductora $i_g=10$, resistencia interna $0.050\,\Omega$, tasa de carga $0.5\text{C}$, $k_{\text{dis}}=2$, ruido y deriva de transductores) y referenciar explícitamente las ecuaciones tipografiadas.
3. **En `6.11 Fault Review Implementation` (`líneas 528–534`):** hoy son solo dos párrafos cortos. Añadir una **tabla compacta con las tablas de SQLite y los endpoints REST principales** de `fault-review` (`GET /api/episodes`, `GET /readings`, `POST /confirm`, `POST /incidents`, `GET /api/learning/report`) al estilo del Capítulo 7 de `TFG_DEFINITIVO_PAC.pdf`.

---

### 3.7. Capítulo 7 — Testing and Evaluation (`testingEvaluation/*.tex`)

#### Coherencia y rigor (Impacto MUY ALTO)
1. **Comparativa heterogénea 8 canales vs. 9 canales en `Table 7.5` y `Table 7.6` (`productionTrainingCapture.tex:68–119`):**
   - En `Table 7.5` comparas un **LSTM de 9 canales** (`Validation MSE = 0.0130`, incluye `vibration_rms`) contra un **GRU y un RNN de 8 canales** (`0.0451` y `0.312`, sin `vibration_rms`). Aunque adviertes honestamente en texto que promediar 9 canales no es la misma magnitud que promediar 8, ponerlos juntos en la tabla principal de resultados invita a una pregunta incómoda del tribunal, más aún cuando:
     - En toda la memoria (Caps. 3, 5, 6 y Apéndice A) se defiende **`GRU-AE`** como modelo principal de la plataforma, pero el único modelo entrenado con el contrato final de 9 canales es `LSTM`, y en `Listing D.20` (`fleet_anomalies_message.json`) el modelo en `production` es `agv-lstm-autoencoder` v1 (de 8 canales).
     - En `Table 7.6` (*Evaluation of the injected faults*) evalúas los tres modelos de **8 canales**, incluyendo un `LSTM` de 8 canales cuyo entrenamiento (`suspicious = 0.065`, `anomaly = 0.9371` según el JSON del Apéndice D) **ni siquiera figura en `Table 7.5`**.
     - Además, sin el noveno canal (`vibration_rms`), tanto `GRU` como `LSTM` tienen dificultades para detectar `Bearing wear` (`GRU` lo clasifica como `Normal`), precisamente el fallo cuya firma física principal en tu simulador (`Table 6.1`) es que **la vibración de carcasa se duplica** (`vibration_rms` $\times 2$).
   - **Propuesta recomendada:**
     - *Opción ideal (si puedes lanzar 2 entrenamientos de ~40 min):* entrenar también `GRU` y `RNN` sobre los 9 canales de `factory-2026-12-11` y pasar las 5 inyecciones sobre los tres modelos de 9 canales. La historia científica quedará redonda (y `vibration_rms` demostrará su utilidad en `Bearing wear`).
     - *Opción sólo documental (sin reentrenar):* incluir en `Table 7.5` la fila del **`LSTM (8 channels)`** junto a `GRU (8 channels)` y `RNN (8 channels)` para que la comparativa con `Table 7.6` sea 100 % consistente, presentando el `LSTM (9 channels)` aparte como validación de la extensión del contrato con vibración, y explicar con claridad por qué en 8 canales `Bearing wear`, `Wheel wear` y `Battery ageing` quedan cerca o dentro de la banda normal a severidad 0.5.
2. **Ausencia de verificación formal de requisitos (`FR` / `NFR`) y de evaluación de `fault-review`:**
   - Siguiendo la referencia de `TFG_DEFINITIVO_PAC.pdf` (Cap. 9, Tablas 9.1 y 9.2), falta una **sección/tabla de Verificación de Requisitos** que cierre trazabilidad sobre `FR-01..12` y `NFR-01..09`.
   - Asimismo, `fault-review` (`UC-04`) ocupa gran protagonismo en Caps. 4, 5 y 8, pero en el Capítulo 7 no tiene ni una subsección breve ni una captura/tabla verificando su funcionamiento extremo a extremo (agrupación de episodio → confirmación de etiqueta → reajuste de mappers en MLflow).
3. **Decidir qué hacer con los dos archivos `.tex` huérfanos del repositorio:**
   - `testingEvaluation/simulatorPhysicsValidation.tex` (94 líneas + 6 figuras PNG ya generadas en `figures/`) **no está incluido** en `testingEvaluation.tex`. Si quieres aprovechar ese trabajo, puedes integrarlo resumido (p. ej. una tabla con los 6 cierres de ecuaciones físicas y 1–2 figuras representativas, corrigiendo antes sus referencias antiguas a `Kafka Connect`, `vda5050_state`, `stator short-circuit` y `\eqref` rotos). Si decidiste descartarlo definitivamente, conviene moverlo fuera o eliminarlo junto con `aEncajar/simulateFaultScenarios.tex` y `\usepackage{mwe}`.
4. **Orden narrativo y contexto en `7.1` y `7.2`:**
   - En `7.1` presentas `Figure 7.1 (The simulated production cell)` diciendo que los 5 AGVs hacen el bucle de fábrica, y luego `7.2` evalúa el *soak test* de noviembre de 2026 donde todavía corrían `questdb-kafka-connect` y `sim-control-panel`. Conviene aclarar en dos líneas la evolución entre la campaña de estabilidad de infraestructura (`7.2`, noviembre) y la campaña del escenario productivo completo con Node-RED (`7.3–7.5`, diciembre), y cambiar el título redundante `\section{Evaluation: Data pipeline evaluation}` por `\section{Streaming Data Pipeline Soak Evaluation}`.

#### Legibilidad y densidad visual
- **Secciones `7.4` y `7.5` sin ninguna figura:** añadir al menos **2 figuras** (que MLflow y Grafana ya generan en tu plataforma):
  1. Curvas de pérdida de entrenamiento/validación o histograma de error de reconstrucción (`reconstruction_error_hist.png` / `pgfplots`).
  2. Serie temporal de `anomaly_score` frente a `warning_threshold` y `anomaly_threshold` + desglose `feat_share_*` durante una inyección de fallo (`Mechanical stall` y `Gearbox wear`). Esto hará que la evaluación de ML tenga la misma fuerza visual que las gráficas de memoria de `7.2` y que las memorias de referencia.

#### Naturalidad del texto (anti-IA Tipo A en `7.2` y Tipo B en `7.3–7.5`)
- En `dataPipelineEvaluation.tex` hay un exceso claro de adjetivación enfática de LLM y una afirmación técnicamente arriesgada (*«Hard real-time»*):
  - **Antes (`dataPipelineEvaluation.tex:74, 183, 301, 312`):**
    > `Crucially, actual persisted Parquet telemetry data totaled only 321 MB... definitively proving that storage consumption is permanently bounded. ... Hard real-time stream parity ... As demonstrated across the full three-day continuous testing campaign, the telemetry data platform is robust, leak-free, and suitable for sustained, mission-critical industrial deployments.`
  - **Propuesta (rigurosa, sobria y acorde con `academic-writing-style.mdc`):**
    > `Notably, actual persisted Parquet telemetry accounted for only 321 MB... confirming that storage consumption remains bounded over multi-day operation. ... Zero-lag micro-batch parity ... Across the three-day continuous testing campaign, the streaming platform operated without message loss or unbounded memory growth, demonstrating its suitability for sustained near-real-time telemetry processing within the evaluated workload.`
- En `productionTrainingCapture.tex:91` (Tipo B, frases cortadas de efecto dramático):
  - **Antes:** `The procedure above is the one to rerun there. The weights are not.`
  - **Propuesta:** `Deploying the detector in a different facility therefore requires repeating this data-capture and training procedure rather than transferring the fitted weights and thresholds directly.`

---

### 3.8. Capítulo 8 — Conclusions and Future Work (`conclusions/conclusions.tex`)

#### Coherencia y rigor
1. **CRÍTICO — Corregir `8.2.4 A shared store for the known-fault label` (`conclusions.tex:60–65`):**
   - Ahora mismo dice que, por falta de tiempo, las etiquetas confirmadas por el operario se guardan únicamente en el almacenamiento local del navegador (`browser storage`) y se pierden al borrar datos o cambiar de equipo. Esto **contradice directamente** `UC-04`, `Section 5.9` y `Section 6.11` (`fault-review` con FastAPI + SQLite + registro en MLflow).
   - **Propuesta:** sustituir esta subsección por **`Integration of confirmed fault labels into the analytical Lakehouse (Gold layer)`** (explicando que, aunque `fault-review` ya persiste episodios, etiquetas e incidentes en su base de datos operacional SQLite, dichas etiquetas confirmadas aún no se retroalimentan automáticamente hacia las tablas históricas de Apache Iceberg para auditoría multi-año o entrenamiento supervisado/semi-supervisado a escala de flota) o bien por **`Domain adaptation and validation on physical AGV/AMR fleets`** (conectando con `3.2.2` y `8.1`).
2. **Comprobar requisito de Conclusiones en español (normativa UMA para memorias en inglés):**
   - En `TFG_DEFINITIVO_PAC.pdf` (mismo tutor y misma plantilla UMA en inglés, feb. 2026), el capítulo final incluye tanto **`Conclusions and future lines` en inglés** como **`Conclusiones y líneas futuras` en español** (`Sección 10.2`), ya que la normativa de TFG en otro idioma de la ETSI Informática suele exigir Resumen y Conclusiones en castellano. Confírmalo con tu tutor; si aplica, basta añadir una sección `8.4 Conclusiones y líneas futuras (Spanish Summary)`.

#### Estructura, densidad visual y naturalidad
1. **Vincular `8.1 Conclusions` con los 5 Objetivos de la Sección `1.2`:**
   - Actualmente `8.1` dedica 2 párrafos generales a lo logrado y **8 párrafos seguidos** a hablar en abstracto de las limitaciones de los datos simulados y del ruido industrial.
   - **Propuesta:** estructurar `8.1` en dos bloques claros:
     1. **Síntesis de consecución de objetivos** (breve lista estructurada o tabla mapeando `Objective 1..5` + el módulo *human-in-the-loop* con los resultados concretos obtenidos: simulador VDA 5050 con 5 modos de fallo, pipeline con >1 millón de eventos procesados sin lag y reducción del 99,95 % en metadatos Iceberg, entrenamiento y *scoring* en vivo con atribución por canal y revisión de episodios).
     2. **Limitaciones metodológicas (brecha *sim-to-real* y representatividad de datos nominales)**, condensando los actuales párrafos `14–29` (que repiten tres veces la misma idea sobre datos reales vs. simulados) en 2–3 párrafos mucho más directos y contundentes.
2. **Pulir repeticiones en `8.3 Personal Reflection` (`conclusions.tex:70–82`):**
   - La reflexión personal tiene un contenido muy auténtico y valioso (estancia internacional en Alemania, aprendizaje de alemán e inmersión en IIoT/ML desde una base previa en Python/React). Solo conviene fusionar un par de párrafos cortos que repiten la misma estructura (`"In addition to..., I faced..."` / `"These circumstances made..."` / `"Furthermore, this experience has allowed me..."` / `"Ultimately, beyond the technical results..."`) para que suene todavía más fluida y personal.

---

### 3.9. Apéndices A, C y D (`appendices/appendices.tex`, `trainingRunRecord.tex`, `deployment.tex`)
*(Excluido Apéndice B — User Manual)*

#### Coherencia y rigor
1. **Apéndice A (`Installation Manual`):**
   - `appendices.tex:31`: al enumerar las imágenes locales que compila `docker compose up -d --build`, añadir `fault-review` si forma parte del arranque principal.
   - `appendices.tex:40–46` (`Training run`): usa como ejemplo `factory-2026-11-20` y afirma *"the registered model stays `agv-gru-autoencoder`"*, mientras que en el Capítulo 7 la captura retenida es `factory-2026-12-11` y también se registran `agv-lstm-autoencoder` y `agv-rnn-autoencoder`. Matizar *"by default (`agv-gru-autoencoder` for the default GRU configuration)"*.
   - `Table A.1` (`tab:service_ports`, líneas `61–97`): verificar y añadir si corresponde los puertos expuestos de `platform-portal` (`localhost:8080`, según `platform-portal.yml`) y `fault-review` (si expone puerto al host o documentar en la nota inferior junto a los jobs de Spark que solo es accesible en red interna a través del proxy de `digital-twin`).
2. **Apéndice C (`Training Run Record`, `trainingRunRecord.tex:5`):**
   - Lista solo **8 tokens de canal** (`vx`, `omega`, `battery_voltage`, `battery_current`, `battery_temperature`, `motor_current`, `motor_temperature`, `motor_power_w`). **Falta `vibration_rms`** para coincidir con el contrato actual de 9 canales (`6.8.1`).
3. **Apéndice D (`Deployment Manifests and Simulator Specification`, `deployment.tex`):**
   - **Sincronizar copias de ficheros en `appendices/compose/` y `appendices/schema/`:** actualizar `root.yml`, `spark.yml`, `digital-twin.yml`, `ml-module.yml` y añadir `fault-review.yml` para que coincidan exactamente con lo descrito en el Capítulo 6. Revisar también si las 20 columnas `plant_*` en `appendices/schema/fleet_anomalies.sql` siguen vigentes tras la ruta de revisión sin QuestDB o son un residuo anterior (ya que `fleet_anomalies_message.json` no las incluye).
   - **Reformatear `D.5 Specification used to extend the simulator` (`complete_sensor_adaptation.md`, `deployment.tex:71–76`):**
     - **Problema visual y académico importante:** al incluir un archivo `.md` mediante `\lstinputlisting`, aparece literalmente el prompt en segunda persona (*`# Complete Sensor Adaptation Prompt — You are an expert Systems & Robotics Engineer proficient in Rust... Your task is to extend...`*) y todas las ecuaciones aparecen sin renderizar como código ASCII crudo (`$$ J_m \frac{d\omega_m(t)}{dt} + B_m \cdot \omega_m(t) = ... $$`).
     - **Propuesta:** convertir esa sección en **LaTeX nativo tipografiado** (`appendices/simulatorSpecification.tex`) como *Formal Electromechanical & Fault-Injection Specification of the Simulator*, con ecuaciones numeradas reales (`\begin{equation} ... \end{equation}`) y tablas limpias de desviaciones implementadas, eliminando el envoltorio conversacional de prompt (`"You are an expert..."`). Además de verse infinitamente más profesional, permitirá referenciar las ecuaciones numeradas desde el Capítulo 6 (y desde `simulatorPhysicsValidation.tex` si decides incluirlo).

---

### 3.10. Bibliografía (`references.bib`) y Ortografía Transversal

#### Correcciones concretas en `references.bib`
1. **Línea 59 (`//Posiblemente quitar`):** cambiar `//` por `%` (elimina el warning `20 characters of junk seen at toplevel` de Biber; y si `pang2021deep` no se cita en el texto, comentarla como el resto al final del archivo).
2. **Línea 429 (`Yu2024`):** cambiar `month=July,` por `month = {7},` (elimina el warning `undefined macro "July"`), y corregir en `stateOfTheArt.tex:94` el nombre del modelo de `MAD-TCN` a `DTAAD`.
3. **Líneas 105, 164, 176 (`pmlr-v80-ruff18a`, `mohna2024medallion`, `icebergIncremental2026`):** sustituir `month = {10--15 Jul}` y `month = {Apr.}` por enteros (`month = {7}`, `month = {4}`) para eliminar los otros 3 warnings de Biber.
4. **Línea 156 (`mohna2024medallion`):** pasar el título de `ALL CAPS` a capitalización normal con llaves en siglas (`{AI}-Ready Data Engineering Pipelines...`) y notar que el año real de la entrada es `2022` aunque la clave diga `2024`.
5. **Línea 192 (`mccourt2024digital`):** cambiar `author = {Mc Court, Killian and authors}` por `author = {Mc Court, Killian and others}` (o listar los coautores reales del preprint `arXiv:2411.01360`).
6. **Línea 200 (`esrel2025fault`):** añadir el campo `author = {...}` que falta por completo en esta entrada `@inproceedings`.
7. **Líneas 224 (`docker`), 232 (`vscode`) y 248 (`apache_iceberg`):** sustituir las referencias a **Wikipedia** y a la página comercial `?hl=en-419` de Google Cloud por la documentación oficial (`docs.docker.com`, `code.visualstudio.com/docs` e `iceberg.apache.org`).

#### Lista rápida de unificación ortográfica (British English)
Hacer una búsqueda global para unificar a la norma británica ya adoptada en la memoria:
- `catalog` → `catalogue` (excepto cuando forme parte literal de código o URLs como `JdbcCatalog`, `spark.sql.catalog`, `iceberg-catalog-db`).
- `flavor` → `flavour` (excepto identificadores de código).
- `artifact` → `artefact` (excepto la carpeta `artifacts/` o rutas en código).
- `normalization` (`conclusions.tex:24`) → `normalisation`.
- `paralyze` (`introduction.tex:40`) → `paralyse`.
- `centered` (`systemArchitecture.tex:84`, `dataPipelineEvaluation.tex:71`) → `centred`.
- `totaling` / `totaled` / `traveled` (`dataPipelineEvaluation.tex:16, 74`) → `totalling` / `totalled` / `travelled`.
- `program` (cuando no sea código) vs. `programme` (en inglés británico informático se usa **`program`** para software —*computer program*— y `programme` para planes/estudios; revisar `technologies.tex:23, 59` y `systemArchitecture.tex:363` donde aparece `training programme` referido a un script Python).

---

## 4. Resumen de Nuevos Elementos Visuales Propuestos

| Ubicación | Problema actual de densidad | Propuesta visual concreta |
| :--- | :--- | :--- |
| **Cap. 1 (`1.4.3.2`)** | Lista plana de 7 sprints sin relación con entregables/capítulos | Tabla compacta de *Sprints* (`Sprint \| Objetivo \| Entregable \| Capítulos`) |
| **Cap. 2 (inicio)** | 22 secciones planas seguidas sin visión de conjunto | Tabla resumen del stack tecnológico por capas + agrupación en 6 secciones temáticas |
| **Cap. 4 (`4.3`)** | 11 `longtable` seguidas (~15 págs.) en orden no numérico | Reordenar `UC-01..UC-11` + tabla índice de casos de uso agrupados por ruta (*Live / Historical / Offline*) |
| **Cap. 5 (`5.2`)** | Alternativas evaluadas dispersas en prosa en `5.4–5.8` | Tabla matriz de Decisiones Arquitectónicas y Alternativas Descartadas |
| **Cap. 5 (`5.6.1`)** | Un solo `\item` de >2 páginas con 25 viñetas seguidas | Tabla de 4 columnas del Esquema Silver agrupada por subsistema y marcando las 9 variables `ml: true` |
| **Cap. 5 (`5.9`)** | Pies de figura de 12 y 16 líneas que contaminan `\listoffigures` | Añadir `[Título corto]` en `\caption`, acortar pies a 2 líneas y estandarizar etiquetas de `Fig. 5.7` |
| **Cap. 6 (`6.3.2`)** | Aislamiento de 5 redes Docker descrito solo en texto | Matriz visual Servicios $\times$ 5 Redes Bridge (`mqtt`, `redpanda`, `lakehouse`, `questdb`, `ml`) |
| **Cap. 6 (`6.4`)** | Constantes físicas y de ruido repartidas en varios párrafos | Tabla resumen de parámetros físicos y transductores del simulador |
| **Cap. 6 (`6.11`)** | Implementación de `fault-review` reducida a 12 líneas | Tabla de endpoints REST y entidades SQLite del servicio `fault-review` |
| **Cap. 7 (`7.2` nuevo)** | Sin cierre explícito de verificación frente al Cap. 4 | Matriz de Verificación de Requisitos (`FR-01..12` y `NFR-01..08`) |
| **Cap. 7 (`7.4–7.5`)** | Cero gráficas en toda la evaluación de Machine Learning | Añadir 2 figuras: (1) curvas/distribución de error de entrenamiento y (2) serie temporal de *score* + atribución `feat_share_*` bajo inyección de fallo |
| **Cap. 8 (`8.1`)** | 11 párrafos seguidos sin mapa explícito contra los 5 Objetivos | Bloque/tabla breve de cierre *Objetivo 1..5 → Resultado alcanzado* antes de las limitaciones |
| **Apéndice D (`D.5`)** | Archivo `.md` impreso en crudo con prompt y LaTeX sin compilar | Especificación matemática tipografiada en LaTeX nativo con ecuaciones numeradas |
