# How the anomaly-recognition system works, and what it does not do

**Purpose of this file.** It is a working description of the detection and classification
system as the code actually behaves, plus a critical review of that design against published
standards and literature. It exists to be the source material for thesis documentation, so it
states which metrics are used at each decision and why, and it separates three things that are
easy to confuse: what the platform does, what it has been *measured* to do, and what it does not
do at all. Every number here carries the file, run or command it came from, and every citation
carries its resolution status, so a claim can be re-checked rather than trusted.

**Structure.** §1–§10 describe the system (detection, aggregation, the incident vector, the two
mappers, the metrics and why they were chosen, the guardrails, the measured live state, the
vocabulary). §11 lists where the manuscript currently disagrees with the code. §12–§19 are the
critical review: the frames used, verdicts element by element, what the design carries that earns
nothing, what it lacks, how the metrics must be reported, prioritised actions, and the citation
ledger including the references that must not be cited.

**Provenance.** Repository `anomaly_erkenung`, branch `feat/plant-vector-v7` (based on
`main` at `9ab3027`), measured on the live stack on 2026-12-23. The incident-vector
contract is `v7`, 43 columns, `vector_contract() = 43-03aae2777c`. The registered detector
is `agv-lstm-autoencoder` version 3, MLflow run `5668de326b644d82a4732c14ccdc70d3`.

**Thesis vocabulary used throughout.** *reconstruction score*, *warning threshold*,
*anomaly threshold*, *residual share*, *robust spreads*, *normal reference*, *abstention
rate*, *analysis window*, *two mappers*. Their code names are given once, in §10.

---

## 1. The two recognitions, and the detector and two mappers

*Vocabulary. The manuscript says "the detector and two mappers" and this file follows it.
"Three models" was this file's own shorthand, retired because the manuscript's phrase carries the
fact that matters: the mappers are not the autoencoder, and they are the only part a human label
trains.*

The system answers two different questions, with two different kinds of evidence, and the
answer to the second never changes the first.

| Question | Stage | Trained model | Evidence it reads |
|---|---|---|---|
| *Is this window abnormal?* | detection | one LSTM autoencoder | the reconstruction score against the warning and anomaly thresholds |
| *Is this a real problem, and what is it called?* | diagnosis | two mappers (relevance, fault type) | the 43-column incident vector, and a human answer that settles it |

There are therefore **three trained models in two stages**, and they are never trained
together. The detector is fitted offline by `ml-train` on historical normal operation and
is replaced only by a promotion in the MLflow registry. The two mappers are fitted inside
the review service, one example at a time, from what the operator confirmed. A confirmation
changes the mappers and has no path to the detector — `PROCESS.md` states this as the first
line of the process, and the code enforces it by having the detector read only the registry.

Calling the diagnosis stage "two mappers" is precise and is the thesis wording; both are
the same small estimator over the same vector, differing only in the value set they are
allowed to answer with. The reason they are separate is not architecture but decision
theory: a false alarm is an answer to the first question and is not a class of the second,
so the two must be scorable separately (§7).

## 2. Where the numbers come from

```text
VDA 5050 telemetry (Rust simulators) → MQTT → Telegraf → Redpanda `fleet-vda5050-state`
   → Spark Job 1  lakehouse.bronze.fleet_vda5050_state          (Iceberg on MinIO)
   → Spark Job 2  lakehouse.silver.fleet_features + `fleet-features`
   → Spark Job 3  `spark-inference`: scores one 60-second window per vehicle per second
        publishes `fleet-anomalies`  →  QuestDB `fleet_anomalies`, Grafana, Iceberg gold
                                     →  fault-review (SQLite: episodes, incidents, vectors)
                                     →  digital twin (the only operator page)
```

Three artefacts carry the state of knowledge, and only three:

| Artefact | Owner | What it fixes |
|---|---|---|
| `schema/fleet_features.yml` | schema-as-code contract | the ordered `ml: true` list = the channels the model consumes and the channels that get a residual share |
| `preprocessor/normal_reference.json`, inside the registered model version | the training run | the **normal reference**: per vehicle and channel, centre `p50` and scale `IQR/1.349`, computed over that model's own training rows |
| the MLflow registry (`agv-anomaly-detection`, `agv-fault-mapping`) | the platform | which detector version scores the fleet, and which mapper versions answered a card |

`normal_reference.json` as trained on `factory-2026-12-11`: 816,862 rows, five vehicles,
163,370–163,374 rows each, span 2026-12-11 18:29Z → 2026-12-13 19:57Z, statistic
`center = p50`, `scale = iqr/1.349`, linear percentile interpolation.

**How one channel reaches every layer, and what breaks when it does not.** A contracted
channel has to be *published* by the scoring job, *persisted* by the Gold table, *forwarded*
by the bridge and *read* by the review vector. Four steps, four different mechanisms, and
only the last three of them were guarded when `vibration_rms` was promoted: the rebuilt
detector published `plant_vibration_rms_{p50,p05,p95}`, Iceberg added the columns at run time,
and QuestDB kept them null because the physical half of the Gold field list in
`docker/telemetry-bridge/telegraf.conf` was hand-maintained and the bridge forwards only the
paths its configuration names. Both Gold blocks — the QuestDB DDL and the Telegraf field list
— are now generated from the same `PLANT_PROFILE_CHANNELS` list the detector and the vector
use, so `scripts/gen_schema.py check` fails on the omission instead of the column losing its
values. Recorded with its measurements in `docker/fault-review/FEATURES.md`.

## 3. Stage one — recognition *that* (detection)

**Input.** A window of 60 consecutive one-second samples of the nine contracted channels
(`window_size = 60`, `window_step = 1`), scaled with the scaler fitted by the training run.
`max_gap_seconds = 5.0` rejects a window whose samples are not contiguous, so a gap in the
telemetry cannot silently become part of a window.

**Model.** LSTM autoencoder, `hidden_size = 64`, `latent_size = 32`, `num_layers = 2`,
`dropout = 0.1`, 113,513 parameters. Adam, learning rate 1e-3, weight decay 1e-5, batch 64,
50 epochs with early stopping (patience 10, `min_delta = 1e-4`), ReduceLROnPlateau
(factor 0.5, patience 5), chronological 80/20 split — never a random split, so no future
sample can leak into training. Trained on 816,567 windows, validated on 203,920; best
validation loss 0.012978, validation score mean 0.012978 and standard deviation 0.026384.
One model serves the whole fleet; the per-vehicle differences are handled by the normal
reference, not by per-vehicle models (§5).

**The score.** Mean squared reconstruction error over the 60 × 9 entries of the window:
`anomaly_scores = mean((scaled - reconstruction)², axis=(1,2))`
(`spark/src/scoring/anomaly_detection.py`). It is a single non-negative number per window:
the higher it is, the less the last minute of that vehicle resembles its own normal
operation as the trained cell encodes it.

**The residual shares.** The same squared error is decomposed per channel and divided by
its total, giving one **residual share** per contracted channel, `feat_share_<channel>`,
summing to one. This is an attribution computed *after* the decision, and it is emphatically
not how the class is chosen — a point the documentation must not blur, because the shares
are the most legible numbers on the operator card.

**The two thresholds.** Both come from the training run's own validation errors, not from a
hand-set limit (`ml-module/training/trainer.py:422`):

```text
warning_threshold = mean(validation reconstruction error) + 2 · std
anomaly_threshold = max(validation reconstruction error)     (raised to it if metadata is lower)
```

so the warning line is an empirical 2-σ limit on normal operation and the anomaly line is
the worst error normal operation ever produced. The serving side reads them from the model
metadata and refuses a model whose declared feature list is not exactly the canonical nine
(`spark/src/utils/mlflow_model.py`), which is why the thresholds can be trusted to belong to
the geometry being scored.

**Three classes, and a persistence rule.**

```text
score ≤ warning            → NORMAL
warning < score ≤ anomaly  → SUSPICIOUS
score > anomaly            → ANOMALY
```

`classify_score` judges a window alone; `PersistenceRule` then promotes it only after a
streak of consecutive elevated windows: 5 to reach `SUSPICIOUS`, 3 to reach `ANOMALY`
(`DEFAULT_WARNING_PERSISTENCE_WINDOWS`, `DEFAULT_ANOMALY_PERSISTENCE_WINDOWS`). The two
numbers are measured, not chosen by taste: on the factory baseline of 1.02 M windows, every
false-positive episode sat on a regime transition (charge start, velocity flip), half of
them were at most 2 windows long and 90 % at most 7, while injected faults hold the error
up for their whole 15 s-plus duration. The anomaly tier escalates sooner because that tier
drives action. Streaks are reset on a model hot reload, so a partial streak measured under
old thresholds cannot confirm under new ones. The published event keeps the raw score and
both thresholds, so only the escalation is smoothed and nothing downstream has to trust it.

**What stage one does not do.** It does not name a fault, does not estimate remaining life,
does not say whether the vehicle was moving, and does not learn from operator answers. Its
output is a score, a tier, and where the error sat.

## 4. Aggregation — from windows to something a person can answer

- An **episode** is one stretch of elevated windows for one vehicle: the first
  `SUSPICIOUS` or `ANOMALY` window opens it, further elevated windows extend it, thirty
  consecutive `NORMAL` windows close it. Id = `agv_id` + opening timestamp. It carries two
  classes, the *peak* seen while elevated (what the review queue shows) and the class of the
  latest window (what the twin's halo shows).
- An **incident** is the physical problem an operator names. It may hold several episodes of
  one vehicle; closing an episode does not close it. Association is never automatic —
  `incident_episodes.method` only ever holds `operator`. States: `OPEN`,
  `UNDER_MAINTENANCE`, `RESOLUTION_PENDING`, `RESOLVED`, `REOPENED`. Recording maintenance
  does not resolve anything; only the operator's resolution does, and the service reports
  the disagreement if elevated episodes continued after it.
- A false alarm does not open an incident, and nothing is deleted when a review is undone:
  the withdrawn answer is recorded and stops being scored.

## 5. The measurement of one fault — the 43-column vector

One vector per episode and one per incident, identical in shape, `feature_names()` in a
fixed order. Half of it measures the **analysis window** (the fixed 60 seconds centred on
the span's worst window) and half measures the **whole interval the plant closed**. The span
chooses *which* seconds are read; the readings themselves do not change with the span.

| Block | Columns | What it is for |
|---|---|---|
| residual shares | 9 (one per contracted channel) | where the autoencoder's error landed; mean of `feat_share_*` over the windows inside the analysis window; sums to one |
| intensity | 4 | how far above the detector's own lines the window ran: `mean_score_over_warning`, `max_score_over_anomaly`, `worst_over_mean_score`, `dominant_share`; every one dimensionless and capped at 5 |
| shape | 3 | how steadily the window failed: `anomaly_fraction`, `share_std`, `score_cv`; ratios only, nothing that counts windows |
| physical | 21 | median, p05 and p95 of each of the seven plant channels (`motor_current`, `motor_temperature`, `motor_power_w`, `battery_voltage`, `battery_current`, `battery_temperature`, `vibration_rms`), each expressed as a deviation from that vehicle's own **normal reference**, in **robust spreads**, capped at 10 |
| envelope | 6 | what the fault did over its whole interval: elevated minutes (log), rise and fall fractions, peak over p50, p95 over p50, area over the warning line (log) |
| *context (not in the distance)* | 2 | `vehicle_id`, span samples — stored with the vector, never scaled into it |

Four design rules explain the shape, and each is a measured result rather than a preference
(the full tables are `docker/fault-review/FEATURES.md`):

1. **Duration is not allowed to be a feature in the window half.** The retired 51-column
   contract `v4` let same-label distance correlate **+0.82** with episode length and its
   leave-one-out fell to 0.132: what the mapper had learned was that an operator dismisses
   short blips and investigates long ones. Minima and maxima are the same leak through a
   different door (a maximum grows with the number of samples drawn; `motor_current_max`
   correlated 0.67 with span length), which is why p05/p95 replaced them. Duration is
   admitted exactly once, in the envelope, on a logarithm.
2. **A vehicle's identity is not allowed to be a feature.** Normalising against the pooled
   fleet normal raised leave-one-out to 0.868 and then collapsed to 0.789 when a whole
   vehicle was held out: the model had learned the vehicle. Normalising against each
   vehicle's own normal reference gives 0.816 and does not move between splits.
3. **One observation must not own a column.** `mean_score_over_warning` had median 1.47 and
   standard deviation 180 because a single stall scored 475; the plant deviations reached 341
   spreads, all of them `motor_temperature`, over a week where a barely-moving channel divides
   by a near-zero spread. Hence the caps of 5 and 10.
4. **A missing reading is a refusal, not a zero.** No window, too few samples
   (`FAULT_REVIEW_WINDOW_MIN_SAMPLES`, default 15), no reference, or a plant channel the
   event never carried gives no vector at all. A vector with a hole would sit in the middle
   of a fit made without one.

`vx` and `omega` are in the contract and carry residual shares, but stay out of the physical
block: the controller stops at every node and spot-turns above a 0.35 rad heading error, so
their spread records the route rather than the machine. Their shares keep the detector's
opinion about them.

`vibration_rms` joined the physical block at `v7`; it had been promoted into the contracted
list (and so had a share) after the block was first defined, which left the one channel a
worn bearing or gearbox moves with a share and no reading of its own. A parity check in
`scripts/gen_schema.py check` now compares the three copies of that channel list, so the
omission cannot recur quietly.

## 6. Stage two — recognition *what* (the two mappers)

Both mappers are the same estimator (`docker/fault-review/app/model.py`):

- `RobustScaler` fitted on the training examples only, so a temperature cannot drown a
  share; a column the fit cannot spread keeps scale 1.
- Named classes are centroids (`NearestCentroid`); distance is Euclidean in that scaled
  space (`DISTANCE_METRIC = "scaled_euclidean"`, recorded with every fit).
- Each class owns an **acceptance ball**: the distance of its farthest member, floored at
  one scaled spread so a class taught once is a ball and not a point.
- A vector is named only when **exactly one** ball covers it. Otherwise the mapper abstains:
  `UNKNOWN` for relevance, `UNKNOWN_FAULT` for the fault mapper. Confirmed-unknown examples
  are a veto set, not a class: a vector close to one stays unknown.

| Mapper | Registry name | Question | Answers |
|---|---|---|---|
| relevance | `agv-relevance-mapper` | is this a real problem? | `RELEVANT`, `FALSE_POSITIVE`, or nothing |
| fault type | `agv-fault-mapper` | what is it called? | a reviewed fault name, or `UNKNOWN_FAULT` |

A fit is triggered by the write, not by a schedule: every confirmation, withdrawal,
transition or correction refits both. Each mapper fits only on examples scored by the
detector that scores the fleet now (`FAULT_REVIEW_DETECTOR_STRICT`), because the shares are a
property of a particular cell and one centre computed from two cells describes neither.

**What each operator answer trains.**

| Answer | relevance mapper | fault mapper |
|---|---|---|
| real problem, with a name | `RELEVANT` | the name is a class |
| real problem, `UNKNOWN_FAULT` | `RELEVANT` | a veto, not a class |
| false alarm | `FALSE_POSITIVE` | not an example |
| not sure | stored, not an example | not an example |

While an incident is open its example is *provisional*; at resolution it is superseded by one
*consolidated* vector built from the linked episodes, excluding episodes that begin after
maintenance finished. An incident contributes a single active example, so overlapping
windows and sibling episodes are never counted as independent cases.

**Honest scoring of a suggestion.** Every suggestion is logged before the answer exists
(`prediction_log` for incidents, `review_log` for episodes), so accuracy is measured on the
comparison the platform actually made. The fault mapper is scored with the incident held out
of the fit that produced its prediction. A review answered before any suggestion was computed
is excluded and counted as `answered_without_suggestion`, and a withdrawn review is counted
in `withdrawn`, because neither has a proposal to be right or wrong about.

## 7. Which metrics classify, and why those

### 7.1 Metrics of the detector

| Metric | Where | Why this one |
|---|---|---|
| validation reconstruction loss (MSE) | `val/loss_best` = 0.012978 | the detector is unsupervised: its only available ground truth is how well it rebuilds normal operation |
| reconstruction score distribution of normals (mean, std, max) | `val/score_mean`, `val/score_std`, plus the max | it *is* the decision boundary: warning = mean + 2σ, anomaly = max. Reporting it is the only way a reader can tell how wide the margin between normal and fault is |
| per-channel residual shares | `feat_share_*` | attribution, not decision; the shares sum to one so a card cannot show a "top three" that hides who carried the error |
| tier and persistence counts | `classification`, 5/3 windows | the measured false-positive signature of the platform is short transition spikes; a tier that needs a streak is the cheapest honest filter |

### 7.2 Metrics of the mappers (the classification metrics)

The reject option dictates the metric set, and the platform's wording follows it exactly:

| Metric | Computed over | Why |
|---|---|---|
| **coverage** | labelled answers | the share of answers the mapper actually made. It is not a score and does not wait for the two-answer gate; it is the number to watch, because precision, recall and F1 are conditional on it |
| **abstention rate** | labelled answers | `1 − coverage`, reported under its own name so a refusal is never silently a wrong answer |
| precision, recall, F1 per class | the non-abstained, labelled predictions only | a refusal to name something is a different failure from naming it wrongly, and the reject option exists precisely so it can be used. The three always travel with `coverage`, because the same figure means something different at 5 % coverage and at 95 % |
| macro-F1 across named classes | the same rows | with one class holding most of the corpus, a weighted mean would hide a class the mapper cannot name at all |
| leave-one-out accuracy, `accuracy_kind` | MLflow run of the fit | logged **only** when it can be computed. While every name has one example, holding it out leaves nothing to predict against, and the only available number would be the fit asked about the vectors that defined it — 1.0 by construction. The run then carries `accuracy_kind` and no accuracy |
| distance and radius, per class | the card and `prediction_log` | the operator is entitled to see why a name was offered: the card shows the nearest named class *and* the false-alarm class each with its distance and acceptance radius, and marks the closer one |

Two rules that keep these numbers from flattering the system, and that the thesis should
state explicitly:

- **A constant baseline is reported next to every accuracy.** On the corpus of 38 stored
  vectors, always answering *false alarm* scores 0.789, and the best vector reached 0.868
  leave-one-out / 0.658 leave-one-vehicle-out; on the two-class decision the relevance
  mapper actually makes, no vector measured so far beats that constant. `FEATURES.md` states
  this in the same table as the good figures.
- **The ball is sized by its farthest member, with the cost measured.** On synthetic classes
  2.5 scaled spreads apart, naming fell from 48 % at eight examples per class to 19 % at
  thirty, while a 90th-percentile ball held 50 % at both. This is accepted as *initial
  calibration* for a corpus this size — a class of a handful of examples holds no
  distribution to take a quantile from — and re-tuning it is documented as future work that
  must re-measure coverage on the same examples.

## 8. The guardrails that make the numbers mean something

These are the mechanisms a reviewer asks about, and each one is code, not intention.

| Mechanism | What it prevents |
|---|---|
| schema-as-code (`schema/fleet_features.yml` + `scripts/gen_schema.py check/write`) | Spark, QuestDB, Telegraf, Grafana, ML and the review service disagreeing about what a channel is called; a channel promoted with a share and no reading (the check now compares the three physical-block copies) |
| the serving promotion gate | scoring with a model whose declared features are not the canonical nine, i.e. thresholds belonging to another geometry |
| per-detector fitting (`FAULT_REVIEW_DETECTOR_STRICT`) | one scaler centred across two cells |
| the vector-contract stamp (`vector_contract()`, width + hash of the ordered names) | mixing two geometries in one nearest-centroid distance, which reads as a working model and describes neither |
| `remeasure_stale_vectors()` at start-up, with two distinct refusal reasons | losing confirmed answers to a geometry change; and pretending an unmeasurable channel is a retention problem |
| refuse-don't-impute everywhere (`_frozen_vector`, `_plant_profile`, `_measured_window`) | a zero, a borrowed neighbour, or a rescaled percentile posing as a measurement |
| provenance stored with every vector (window, reference, detector name and version, `vector_source` = `window_log` / `carried_forward` / `unavailable`) | a label whose origin nobody can reconstruct, and an aggregate silently measured against a different baseline |
| the two-answer gate and the refused accuracy | publishing 1.0 from a corpus of one |
| no account, no identity on a review | a name on a label being treated as evidence; what is stored is the answer, the instant, and the suggestion it was given against |

Retention: `window_log` keeps seven days (`FAULT_REVIEW_WINDOW_LOG_DAYS`). While it holds an
episode's seconds, a vector can be measured again identically; after that the frozen vector
of the episode that owns the peak carries the incident, labelled `carried_forward`. The
durable copy of the samples is `lakehouse.silver.fleet_features`, which no review path reads
— a backfill from it would change what the column means, and is deliberately not done.

## 9. Measured state as of this writing (2026-12-23)

Read from a copy of the live store (`/tmp/opencode/v7-check/episodes.db`, volume
`anomaly_erkenung_fault-review-data`, read-only copy; nothing on the live stack was
modified):

| Reading | Value | How |
|---|---|---|
| stored episode examples | 25, all stamped `40-775183e5fe` | `SELECT vector_contract, COUNT(*) FROM examples GROUP BY 1` |
| incident examples | 3 active, 0 superseded | same on `incident_learning_examples` |
| consolidated incidents | 3; one named fault | `report["incidents_per_fault"]` |
| relevance mapper | available, 24 scored pairs, **coverage 0.167**, abstention 0.833 | `GET`-equivalent `learning_report()` on the copy |
| fault mapper | **refused: `insufficient_labels`**, 6 labelled pairs, 1 class, coverage 0.0 | same |
| window log | 144,343 rows, 2026-12-22T17:13Z → 2026-12-23T12:54Z | direct SQL |
| plant channels present in the log | six; **`vibration_rms` in 0 of 144,343 rows** | JSON scan of `window_log.plant.channels` |
| cost of the `v7` geometry change | `measured 0, aged_out 0, not_measurable 28`; report: episodes `matching 0 / other 25`, incidents `matching 0 / other 3` | `remeasure_stale_vectors()` and `learning_report()` run against the copy under the v7 build |

The honest reading of that table, and the sentence the documentation should carry: the
classification stage is **implemented and instrumented but not yet demonstrated**. Its
corpus is three incidents and one fault name, its fault mapper is refused by its own label
gate, and its relevance coverage is 0.167. Nothing in this repository yet shows that the
vector classifies better than a constant answer. What has been demonstrated is that the
geometry no longer encodes episode length or vehicle identity, and that the platform refuses,
reports, and logs rather than guessing — which is the property the fault campaign needs.

The same measurement gives a platform rule worth putting in the thesis: **a channel is cheap
to publish and expensive to add later.** A vector can only ever hold percentiles the detector
published at the time the fault happened, so every channel the review might one day classify
must reach the event *before* the campaign, not after it.

### 9.1 The same contract, deployed (2026-12-23, 13:17Z)

`main` at `602095a` was applied to the runtime by the self-hosted runner in 55 s with the
health gate green; the affected images rebuilt (`spark-inference:0.1.0` `e569e36b6d32` →
`10c1e8e064a9`, `fault-review:latest` `d962668bd107` → `a82d02dd63ba`). Two things are worth
recording, because one confirms the prediction above and one corrects it.

**The prediction was exact.** The live learning report reads `feature_schema: v7`, live vector
contract `43-03aae2777c`, episodes `matching 0 / other 25`, incidents `matching 0 / other 3` —
the same numbers the read-only copy had given. Each of the 28 examples logs that its own rows
are still in the window log and that the column they never carried is `vibration_rms`. The
scoring job added the three columns to the Iceberg Gold table on start-up, and QuestDB's
`fleet_anomalies` went from 42 to 45 columns. No metric moved: the relevance mapper still
reports coverage 0.167, the fault mapper is still refused as `insufficient_labels`. A contract
change costs data and changes no measurement, which is the honest order of things.

**The gap the review had not seen** is the one in §2. The Gold rows QuestDB holds from that
restart carried `plant_vibration_rms_*` as null, because the bridge's physical field list was
hand-maintained. The review service was unaffected — it consumes `fleet-anomalies` directly,
and 1,080 windows logged after 13:18Z all carry the vibration block, seven channels per row,
the newest reading `vibration_rms {p50 0.3845, p05 0.0, p95 1.53105}` mm/s. Those figures are
consistent with the Silver channel itself over the same ten minutes (0 to 1.57 mm/s, mean
0.67–0.75 per vehicle), so the block measures the intended quantity and no unit conversion is
involved. Generating the bridge block from `PLANT_PROFILE_CHANNELS` closed it (`ebb4b48`,
applied 13:23Z): from that restart every Gold row carries the block — 205 of 205 rows written
after 13:24Z — and the null values left in the earlier ten minutes stay null, because nothing
re-writes a Gold row that the bridge already passed over.

**What the corpus is now.** 28 refused examples from the previous geometry, kept unreadable by
choice, and a fleet that measures every window at v7 from this restart on. Every episode the
campaign answers from here yields a 43-column vector, and none of them will ever need
re-measuring.

### 9.2 What the two lines have actually done, measured on the live store

Read from `GET /api/learning/report`'s own backing store (`/data/episodes.db` inside the running
container, read-only) over the 157,283 windows the service still logs, which is every window from
2026-12-22T17:13Z onwards — the service keeps seven days, so this is the whole observable period, not
a sample of it. These numbers matter more than any other measurement in this file, because they are
the only place where the detector's decision lines meet a human label.

| Reading | Value | Meaning |
|---|---|---|
| frozen lines in the running detector | `warning = 0.0657`, `anomaly = 0.9697` | the two constants every classification below is made against |
| classifications published | 155,326 `NORMAL`, 1,957 `SUSPICIOUS`, **0 `ANOMALY`** | 1.24 % of windows were elevated; the tier that "drives action" has not fired in any window this store can see |
| windows whose score exceeded the anomaly line | 2 (t15, 08:42:16.6Z at 1.1649 and 08:42:17.7Z at 1.2565) | consecutive, on one vehicle, and suppressed: the escalation rule asks for three |
| the episode those two windows belong to | 54 windows, peak 1.2565, answered **`FALSE_POSITIVE`** | the only two above-line moments the platform has ever seen were reviewed as noise |
| the three human-named faults | peaks 0.3414, 0.4189, 0.5571; `anomaly_window_count = 0` on all three | every confirmed fault sat between the two lines: above warning, below anomaly |
| mapper answers on those 25 cards (`review_log`) | abstained 20 (17 of them later confirmed false alarms, **3 of them the named faults**), answered `FALSE_POSITIVE` 4 — and all four were confirmed false alarms; answered `RELEVANT` **0**; one card scored with no mapper available | coverage is 4 of 24 scored cards, and every answer it volunteered was the majority class |
| mapper answers on the three consolidated incidents (`prediction_log`, 6 predictions) | `UNKNOWN_FAULT` on all six, at both the provisional and the consolidated stage | the fault mapper has never produced a name; all three were later called `GearboxDegradation` |
| episodes | 29 over two days (12 on 22-Dec, 17 on 23-Dec); all 29 peaked at `SUSPICIOUS` | the whole review corpus is warning-tier |
| answers | 22 `FALSE_POSITIVE`, 3 `RELEVANT`, 4 unanswered | the warning line's precision as seen by a human: 3 of the 25 answered |

Four things follow from the table, and the last two are the ones to say out loud at a defence.

**The anomaly line has never been validated against a label, and it currently sits in the wrong
place.** Not "the line is wrong" — with 2 exceedances and 3 named faults, nothing about its
placement can be *shown* yet, and §16 asks for the score distributions of normals and of injected
faults in the same units precisely so that this sentence can be written with a figure in it. But
the observed arrangement is the bad one: the line is above every confirmed fault and below one
false alarm. Nothing in the current pipeline would notice that, because nothing compares the
score against a label; the campaign must.

**The cost of a streak constant is now measured once.** Two consecutive windows above the anomaly
line were suppressed by the rule that asks for three, on an episode a human then called noise.
That single case is the whole argument for reporting the trade-off rather than the constant: the
same rule that bought "zero false anomalies published" also has, once already, withheld the tier
from the platform's highest-scoring moment — and whether that was the right outcome is currently
answered by one operator's click, not by a measurement.

**The queue's problem is not its load.** At 12 and 17 cards a day for one reviewer on a five-vehicle
fleet, roughly 1.4 an hour, the review queue is nowhere near the alarm-rate envelope published for
operator consoles (IEC 62682:2022 ed. 2.0, cl. 16.3 and its metric table: about six annunciated
alarms per console-hour is "very likely acceptable", about twelve the maximum manageable, plus
targets for peak rate, floods, chattering and stale items). Transferring that standard's *numbers*
to an AGV review queue would be a category error — it is written for a control room in the process
industries, and this queue is not an alarm system in that sense. What transfers is the structure it
requires, and the platform has none of it: an alarm philosophy that says what an alarm means here
and what a card on this queue asks the reviewer to do, a priority rule, a stale rule (nothing times
how long a card waits, although the window log's seven-day retention silently bounds how long one
*can* wait before its vector can no longer be measured), and the practice of monitoring performance
against targets, which cl. 16.2 states as a requirement in the imperative. The queue is small, so
this is cheap to add, and it is the difference between "a human reviews the anomalies" and "the
review step is measured".

**The reject option has so far bought nothing, because it has never been asked to earn anything.**
The two tables that exist precisely to answer this — `review_log` for the episode stage,
`prediction_log` for the incident stage — record what the mappers did when they were asked. The
relevance mapper was scored on 24 of the 25 cards and answered four of them: four times
`FALSE_POSITIVE`, four times correctly, and **never once `RELEVANT`**; on the three cards a human
went on to name, it abstained. The fault mapper abstained on all six incident predictions it was
asked for, at both the provisional and the consolidated stage, and all three incidents were then
named `GearboxDegradation` by a person. The consequence for reporting is exact: on this corpus the
mapper's four confident answers are a subset of what the rule *"always say false alarm"* gets right
22 times out of 25, so no number available today can distinguish a learned reject rule from a
constant answer, and no claim about classification can be made until the campaign supplies positives
the mapper has not already refused. That is not evidence the design is wrong — refusing is the
designed behaviour, and this is a corpus of three named faults. It is why the next thing that has to
happen is the campaign, not another change to the mapper.

## 10. Vocabulary: thesis term → code artefact

| Thesis term | Code / artefact |
|---|---|
| reconstruction score | `anomaly_scores` in `spark/src/scoring/anomaly_detection.py`; field `score` in `fleet-anomalies` |
| warning / anomaly threshold | `warning_threshold`, `anomaly_threshold`, from `trainer.py` metadata |
| residual share | `feat_share_<channel>`, `compute_feature_shares()`; `share_<channel>` in the review store |
| normal reference | `preprocessor/normal_reference.json` (per vehicle: `p50`, `IQR/1.349`) |
| robust spreads | the deviation unit of the physical block, `app/features._physical_deviation` |
| analysis window | the fixed 60 s window, `FAULT_REVIEW_WINDOW_SECONDS`; `telemetry.load_context` |
| vector contract | `app.features.vector_contract()` (now `43-03aae2777c`), `FEATURE_SCHEMA = "v7"` |
| the two mappers | `agv-relevance-mapper`, `agv-fault-mapper`, experiment `agv-fault-mapping` |
| acceptance ball / reject option | `class_radius()`, `SCALED_RADIUS_FLOOR`, `UNKNOWN` / `UNKNOWN_FAULT` |
| abstention rate / coverage | `abstention_rate`, `coverage` in `GET /api/learning/report` |
| detector isolation ("*the examples of the detector currently in use*") | `FAULT_REVIEW_DETECTOR_STRICT` → `detector_isolation_enabled()`; the example's `detector_model_name`/`_version` must equal the live one |
| the geometry gate ("*it stays out of every fit until it is measured again*") | `vector_contract` column, `_frozen_vector()` refusal, `remeasure_stale_vectors()`, census in `GET /api/learning/report` under `vectors` |

## 11. Where the thesis text no longer matches this code

`/mnt/c/Users/rs97881/Desktop/TFG` is read-only for this agent as a rule; on 2026-12-23 the author
explicitly authorised the appendices, and items 1 to 3 below were therefore *fixed* rather than
flagged, in the commit that carries this file's appendix update. Items 4 and 5 remain for the
author, together with everything outside the appendices.

1. ~~`appendices/faultReview.tex`, "What a stored vector measures": *"Under the label `v5` the
   vector holds thirty-four numbers in four blocks … percentile of the six physical channels."*~~
   Rewritten to the running contract: five blocks, 43 numbers, **seven** physical channels, the
   envelope named as the fifth block with the reason it exists and the coupling it carries. The
   `examples` table no longer states a number of columns at all; it names the contract stamp beside
   the vector, which is what the row actually stores.
2. ~~Same appendix, after the table: *"a contracted channel appears as a column of the episode, as
   a share, and as a dimension of the vector without an edit."*~~ Narrowed to what is true: the
   share blocks need no edit, the physical block is a named profile whose widening is an edit, and
   the generator compares the copies so the edit cannot be forgotten quietly. The sentence the
   missing `vibration_rms` edit made false is now the sentence that describes the guard.
3. ~~Neither `faultReview.tex` nor `systemArchitecture` mentions the **vector-contract stamp**,
   `remeasure_stale_vectors`, or the aged-out/never-measurable distinction.~~ `faultReview.tex` now
   describes the stamp as derived from the ordered column names, the refusal of a vector whose stamp
   is not the live one, the two named reasons a re-measure fails, the count of each outcome, and the
   census `GET /api/learning/report` publishes under `vectors`. `systemArchitecture` still does not
   mention them; that chapter is outside the authorised scope.
4. ~~The manuscript says "detector and two mappers", never "three models".~~ Closed the other way
   round: the *file* adopted the manuscript's wording, because the manuscript was already right and
   more precise — `systemArchitecture.tex` states that the mappers "are not the autoencoder", that
   they are "fitted again on the examples of the detector currently in use", and that "a review does
   not retrain the autoencoder". The flag had been written against this file's own shorthand. What the
   chapter did not say, and now does in one sentence, is the *price* of that isolation: two stamps
   decide what an example can teach, the detector that scored it and the vector contract its numbers
   were written under, and an example whose stamps are no longer live keeps its answer and stays out
   of every fit until it is measured again. The live store measured that price during the `v7`
   deploy — 28 of 28 examples matched the live detector, 0 of 28 could be measured into the new
   geometry, and the service logged per example *"it stays out of every fit until it is measured
   again"*.
5. `FEATURES.md` records an unresolved simulator-calibration problem the thesis should not inherit
   silently: `battery_temperature` reaches 101.75 °C at p99 with a median of 27.1 °C and averages
   79.6 °C while charging, because the pack has no thermal clamp (`battery_thermal_resistance_k_w =
   8.0`, `ambient_c = 22.0`). As simulated, that channel reports charge state rather than cell
   health, which weakens any claim that the physical block measures health.

The three generated listings the appendices include were refreshed against the deployed artefacts
rather than hand-edited: `appendices/schema/fleet_anomalies.sql` and
`appendices/config/telegraf.conf` are byte-identical to the generated QuestDB Gold DDL and the live
bridge configuration, so both now carry the `plant_vibration_rms_{p50,p05,p95}` columns, and
`appendices/schema/fleet_anomalies_message.json` is a Gold record taken from the running store
after the v7 deploy (`t13`, 2026-12-23T13:42:55:452Z, score 0.0470 against the warning line of
0.0657, nine shares summing to exactly one, seven physical triples). Before it was used, the QuestDB
row was compared field by field with a record consumed from `fleet-anomalies` itself: 44 fields, no
mismatch, `vehicle_key` the one column the warehouse adds. The appendix prose says where the listing
came from rather than implying it was logged off the topic. The prose around it gained the plant
profile, its two documented exclusions, and one sentence reading the record's own percentiles — a
fifth percentile of zero on a channel that idles at zero, a ninety-fifth percentile of the vibration
at the cruise baseline — because a listing of a window that contains a standstill should say so. Two consequences are worth stating, because they are the kind of
drift a thesis accumulates silently: an appendix that copies a generated file is a third copy of the
contract, and the two copies `gen_schema.py check` compares do not include it, so the thesis listing
is only as current as the last time someone looked — which is why it is recorded here as identical
and dated rather than merely present. And a listing of a live store is a measurement with a
timestamp: the quoted record is the record the store held on that date, and quoting it after the next
contract change without re-reading it repeats the mistake the listing was refreshed to correct.
## 12. How this section was judged, and against what

The design is judged against four frames, chosen because each governs a different part of
the system. All citations were resolved on 2026-12-23; the ledger in §18 records which were
verified against Crossref, arXiv, the publisher or a published standard preview and which are **not
safe to cite** as they reached this file. Two of the review inputs arrived with wrong author
attributions and a third with two factual claims about this codebase that the code refutes, which is
why the ledger is explicit rather than merely long: the point-adjust paper is **Kim, Choi, Choi, Lee
& Yoon (2022)**, not "Kim, Atik & Thiele", and the paper at arXiv:2308.13068 is **Sehili & Zhang**,
not Wagner. A thesis that cites either in the received form is citing a paper that does not exist.
Every standard sentence quoted below is quoted from a published preview, with its clause number, so
that it can be checked against the purchased text rather than taken on trust.

| Frame | Governs | Used here for |
|---|---|---|
| The current evaluation critique of time-series anomaly detection (Kim 2022; Sehili & Zhang 2023; Wu & Keogh 2022; Liu & Paparrizos 2024; Sørbø & Ruocco 2023; TSB-UAD) | stage 1, and any number quoted from it | which metrics may be reported at all, and what a detector must be compared against |
| Machinery condition monitoring and diagnostics (ISO 17359 series, ISO 13372 vocabulary, ISO 13373/13374 series, ISO 20816-1) | what the platform is entitled to claim as a function | scope: acquisition, state monitoring, health assessment, diagnosis — and the absence of prognostics |
| AI quality and lifecycle (ISO/IEC 25010:2023 nine-characteristic product quality model; ISO/IEC 5259-4:2024 data-quality process framework; NIST AI RMF 1.0 MEASURE 2.11; EU AI Act Art. 14 human oversight) | process and trustworthiness claims | what a documented data-quality and human-oversight story must contain |
| Small-sample learning practice (Grinsztajn 2022; Geirhos 2020; feature screening: Peng 2005, Dormann 2012, Altmann 2010; comparators: catch22, ROCKET; PHM evaluation: Saxena 2010) | stage 2 | whether the model class, the feature screening and the reported figures are defensible at n = 28 |

**No claim below rests on a citation.** The citations locate the design inside a literature;
every quantitative statement is measured from this repository, and each verdict that depends
on a measurement says where.

## 13. Verdicts, element by element

### 13.1 The detector

| Element | Verdict | Reasoning |
|---|---|---|
| Reconstruction-MSE scoring from normal-only data | **Sound, mainstream** | The lineage is explicit (Malhotra et al. 2016 for LSTM encoder–decoder scoring by reconstruction error); nothing here is exotic, which for a thesis is a virtue. |
| A single LSTM autoencoder, 113 k parameters | **Questionable as a claim, fine as a choice** | The TSAD literature's central finding is that deep TSAD models frequently fail to beat a trivial comparator — a PCA baseline beats many published deep methods on popular benchmarks (Sehili & Zhang 2023), and an untrained model can match trained ones under the usual protocol (Kim 2022). This repository has run no comparator at all. The architecture is not wrong; presenting it without a baseline is. |
| Per-channel residual shares | **Sound** | Per-feature error for localisation is the established mechanism, and shares are attribution, not decision — the documentation says so. |
| The score as the only decision quantity | **Sound** | Pooling to a scalar is what makes thresholding possible; the per-channel decomposition is retained beside it. |
| Stage-1 evaluation as it stands | **The weakest part of the system, and the most likely examination question** | There is no threshold-free metric, no episode/range-wise scoring, no false-positive-rate-at-a-given-latency figure, and no baseline. The current literature disqualifies the obvious default (point-adjusted F1) outright, showing a random or untrained score can reach state-of-the-art F1 under it (Kim 2022; Liu & Paparrizos 2024). |

### 13.2 Thresholds and escalation

| Element | Verdict | Reasoning |
|---|---|---|
| Two thresholds frozen from the validation error distribution | **Defensible in kind, and the weakest numbers in the system as reported** | Thresholds from normal-data error statistics are the published default. Three honest weaknesses. `mean + 2σ` assumes a tail a squared-error score does not have, and the Gaussian assumption on reconstruction error is the specific thing an EVT-based detection-rule paper exists to refute (Davis, Raina & Jagannathan 2019). `anomaly = max` of the validation set is a single order statistic of 203,920 second-by-second windows: read as a quantile it *is* a false-alarm specification of about one in 203,921 windows, but only under exchangeability with the validation data, and consecutive one-second windows are strongly dependent, so the achieved rate is unknown — and it is not measured or reported anywhere. The published form of this step estimates a tail and then sets the line *from a stated target rate* (Siffer et al. 2017; Vignotto & Engelke 2020), which is what lets the same number be quoted back as a false-alarm rate per vehicle-day. Reporting the line without that is a threshold nobody can audit. |
| Frozen at training time, versioned with the model | **Sound** | Reproducibility, and a sliding baseline would absorb the very fault it is meant to reveal. The consequence is that a new route, a new duty cycle or battery ageing moves the score distribution while the line does not move — so the decision needs the drift monitor of §15.6, not a different threshold rule. |
| One line for the whole fleet | **Questionable** | Stage 2 measured that per-vehicle normalisation is the only variant whose held-out-vehicle number survives (0.816 invariant, against 0.868 collapsing to 0.789 when pooled). The same argument applies to the stage-1 score, and it is not applied there. Per-vehicle score distributions should at least be shown. |
| Escalation after 5 / 3 consecutive windows | **Sound in kind, and better evidenced than most of the design** | Streak confirmation is ordinary alarm-chatter suppression, and here the numbers are measured, not chosen: `DEFAULT_WARNING_PERSISTENCE_WINDOWS = 5` and `DEFAULT_ANOMALY_PERSISTENCE_WINDOWS = 3` carry a code comment recording the measurement — on the 1,02 M-window `factory-2026-12-11` baseline every false-positive episode sat on a regime transition, half of them were at most two windows long and 90 % at most seven, while injected faults held the error elevated for their whole duration. *A review that says these constants have no run-length analysis behind them is wrong.* What is missing is the trade-off curve: state the false-alarm rate the streak buys and the detection latency it costs, instead of asserting two constants. |

### 13.3 The 43-column vector

| Block | Verdict | Reasoning |
|---|---|---|
| 9 residual shares | **Sound as combination and explanation; worthless alone** | Measured 0.632 leave-one-out against a 0.789 constant-answer baseline, i.e. below doing nothing. Kept because a card without attribution is unreadable — which is a usability reason, and should be given as one. |
| 4 capped intensity ratios | **Sound** | Dimensionless against the detector's own lines, capped because one stall scored 475 and would otherwise own the column and the scaler. Collinearity among ratios derived from the same score is not currently checked (no VIF/correlation evidence exists). |
| 3 shape ratios | **Sound, unproven** | Legitimate canonical time-series features in the catch22 sense; carried nothing measurable at the current corpus. |
| 21 physical deviations | **The only block with a demonstrated gain** | 0.763 pooled raw → 0.816 per-vehicle deviation, and the pooled variant's apparent 0.868 collapses to the constant baseline under a held-out vehicle — a textbook shortcut-leakage case (Geirhos 2020), found and fixed by this project's own experiment. This is the strongest methodological result in the system. |
| `*_p05` of `motor_current` and `motor_power_w` | **Known weak, kept on purpose, removal is a campaign decision** | `METRICS.md` measures that 1.00 of their variance is a between-vehicle difference and records why they stay: they are the only columns that report a window spent at the floor. That is the correct way to carry a weak column. They are nonetheless the first candidates for a screening test (variance after per-vehicle centring, column-against-vehicle ANOVA R²) rather than for a hand decision. |
| 6 envelope columns | **Measured, at the smallest honest corpus** | 0.880 → 0.920 leave-one-out on the relevance answer, with the confirmed faults holding the plant over the line 4.3 / 7.2 / 13.2 minutes against ≤ 1.2 minutes for all 22 false positives, and the distance-against-duration correlation moving from −0.42 to −0.02, so duration re-entered without making the metric a clock. One example out of twenty-five, one fault kind. *Any claim that the envelope is unmeasured is wrong; any claim that it is validated is also wrong.* |
| `vibration_rms` as the vibration quantity | **Right for this machine model, indefensible as bearing diagnostics** | The channel responds to the drive-train faults this simulator injects, which is the justification measured in `FEATURES.md`. It is one 1 Hz broadband RMS: the bearing-diagnostics literature exists precisely because broadband RMS lags localised faults, which is why envelope, kurtosis and fault-frequency mapping are standard (Randall & Antoni 2011). At 1 Hz the fault frequencies are unobservable, so the honest statement is a detectability boundary (§15.2), not a claim of bearing diagnosis. |
| Keeping `vx`/`omega` out of the physical block | **Sound, and the written exclusion is the right artefact** | 56.4 % and 64.8 % zeros from a stop-and-turn controller: the spread is the route. The standard remedy for a confound is to condition on it, which is what the missing route/mission context variable (§15.4) would do. |
| The contract signature and the parity guard | **Sound hygiene** | Engineering, not research; both are the kind of thing that quietly stops working when a column is renamed, and both now fail loudly. |

### 13.4 The two mappers

| Element | Verdict | Reasoning |
|---|---|---|
| Nearest-centroid prototypes on a robust-scaled hand-built vector | **Defensible at n = tens, and the literature prefers it** | Simple prototypes are the few-shot workhorse and deep tabular models lose at this scale (Grinsztajn 2022). What is missing is any comparator: one 1-NN on the same space, or ROCKET with a linear head as an upper bound, would make the choice evidenced rather than asserted. |
| Acceptance ball sized by the class's farthest member | **Honest, and known to be the wrong estimator long-term** | Its cost is measured in the code's own comment (naming fell from 48 % to 19 % as a synthetic class grew from 8 to 30 examples at 2·5 scaled spreads of separation, while a ball at the class's own 90th percentile held 50 % at both sizes) and the better rule is named in the same comment (a quantile with a margin against the second-nearest name). Two further properties must be reported with it. The radius is `max(SCALED_RADIUS_FLOOR, farthest)` with the floor at 1·0 robust-scaled spreads, so a class whose reviewed examples all lie within one spread is given a ball **wider than its own data** — the floor loosens the reject rule precisely where the class is best known. And the model card publishes `scaled_radius_calibrated: false`, which is the honest half: the defect to state is that this is *not a calibrated reject rule*, since a threshold set by the farthest training point does not converge as the class grows, whereas a conformal or risk-target threshold does (Geifman & El-Yaniv 2017). |
| Reporting abstention as coverage rather than as error | **Sound, and better than most published AD work** | A refusal and a wrong name are different failures; the scores travel with coverage. This is the vocabulary of selective classification — the trade of coverage for accuracy is its defining quantity (El-Yaniv & Wiener 2010; a survey of the field with its metric variants is Hendrickx et al. 2021). What must be added is the curve itself: risk *at* coverage on held-out examples, an interval on it, the area under it as one summary (Zhou et al. 2024), and a comparator (the constant answer, and the same mapper with the ball removed) to prove the reject rule earns its cost. Publishing coverage 0·167 without a risk at that coverage reports the axis and not the result. The raw material for the risk exists — every answer and its later confirmation is in `review_log` — but no aggregate risk, no interval and no comparator is computed anywhere, so §9.2 has to read the table out by hand. |
| Two separate mappers | **Sound** | Correct label hygiene: a false alarm is an answer to the first question and not a class of the second, which is why the relevance mapper is scored over `review_log` and the fault mapper over the incident hold-out. |
| Refitting on every operator answer, scoring by leave-one-out | **Questionable as currently reported** | The decision rule is online and incremental, so the honest performance figure is the logged sequence of predictions made before each answer, stratified by model version. Leave-one-out on a refitted mapper must be labelled an upper bound, not expected online accuracy. |
| No class-imbalance handling in the fault mapper | **Missing, and it will bite first** | One class holds almost every example; macro-F1 across one class is that class's own F1, and abstention dominates elsewhere. Report per class with support counts. |

### 13.5 The human-in-the-loop review

**Sound, and the strongest part of the platform as engineering**: provenance on every label
and every vector, refuse-don't-impute, suggestion logged before the answer, the prediction
made by a mapper that excludes the incident it names, no automatic association of an episode
to an incident, and the refusal to publish an accuracy from one example per class. Against
the AI-quality frames the same loop has four documented gaps, none of them expensive: the
annotation provenance is deliberately absent (no annotator, no tool, no modality, no
timestamp semantics), which ISO/IEC 5259-4-style data-quality practice and any
label-quality analysis want; there is no dual annotation or adjudication path, so a single
operator's habit *is* the ground truth; the loop has no defence against its own suggestions
(confirmation feedback into the training set, which is the benign case of the
human-label-poisoning literature) — the natural guard is to record and count the share of
confirmations that agreed with the suggestion; and the operational KPIs that make a
human-on-the-loop system assessable at all — false-alarm rate per vehicle-day, time-to-answer,
detection latency, mean time to resolve — are not computed anywhere.

The abstention-heavy design also interacts with the human side of the literature rather than
the ML side: at 0.167 relevance coverage the operator supplies essentially all of the
judgement, which is exactly the configuration in which automation complacency and
automation bias are documented to appear. EU AI Act Art. 14 asks that a human-oversight
measure not induce over-reliance on the output. No usability study, workload measure or
complacency probe exists, and a small pilot (dual annotation, time-to-answer, disagreement
rate between two reviewers) is what a tribunal would consider evidence.

Two concrete artefacts would close most of the above at almost no cost, and both are named in the
literature rather than invented here. For the single-reviewer problem, the missing quantity is an
*estimate of label error*, not a second opinion: confident learning uses the model's own
class probabilities against the labels to produce a per-class count of likely-mislabelled examples
and a clean subset to train on (Northcutt, Jiang & Chuang 2021) — which this platform can compute
today from `review_log`, and which is the honest answer to "how good is your ground truth". For the
queue, the missing artefact is the alarm-philosophy-plus-metrics package described in §9.2, whose
cheapest part is a timestamp: when a card entered the queue and when it left it.

### 13.6 Scope against the condition-monitoring standards

Using the vocabulary of the condition-monitoring standards (ISO 17359 general guidelines,
ISO 13372 vocabulary, ISO 13373 vibration condition monitoring, ISO 13374-1 data acquisition
and state monitoring, ISO 20816-1 vibration severity zones), the platform implements data
acquisition, state monitoring and health assessment in full, diagnosis partially (a name, or
an explicit refusal, with attribution), and **no prognostics**: there is no remaining-useful-life
estimate and no failure-time prediction anywhere. That is a scope decision and should be
stated as one, in those words, rather than left for the reader to discover. The ISO 20816-style
zone boundaries (A/B/C/D) are not used and cannot be, because the platform has no
high-frequency vibration channel to evaluate them on: what it has is `vibration_rms`, one
broadband RMS figure reported at 1 Hz, and the zones are defined on a severity quantity measured
in a specified frequency band, which a single broadband value at that rate cannot supply.

**One shall-clause that does apply, and is not met.** ISO 13374-2:2007 §4.2 states, of the Data
Acquisition blocks of an open condition-monitoring architecture, that the output *shall* contain
the digitized data, the time-referenced data normally given in UTC, and a **data quality indicator
("bad", "good", "unknown", "under review")**, and §4.1 makes the acquisition, manipulation and
state-detection blocks responsible for assessing data quality, their output to be identified good,
bad or undetermined. The platform carries the first two requirements exactly — every record is
UTC-stamped and flows through one contract — and does not carry the third anywhere: no column of
`fleet_features`, no field of the scored window and no vector records whether its inputs were
trustworthy at the moment they were read. The pieces of the idea exist in scattered form —
`ANALYSIS_MIN_SAMPLES = 15` refuses a window too thin to have percentiles, `data_freshness_seconds`
measures staleness, and the review path refuses rather than imputes — but a refusal that happens in
one consumer is not the indicator the producer was required to publish, and a downstream reader
cannot tell "the machine was healthy" from "the reading was bad and someone filtered it". Adding
one enumerated column at the point of ingestion is a day's work and closes the only
requirements-level gap in the pipeline that is not a scope decision.

**Cite the current editions.** The prognosis standard this file's scope argument rests on was
revised while the prototype was being built: ISO 13381-1:2015 was withdrawn on 2025-09-02 and
replaced by **ISO 13381-1:2025**, third edition, 23 pages, retitled *Condition monitoring and
diagnostics of machine systems — Prognostics — Part 1: General guidelines **and requirements***,
with revised data requirements and modelling types. The scope statement in §13.6 is unchanged by
this — the platform implements no prognostics either way — but a bibliography that cites the 2015
edition is citing a withdrawn document, and the added word "requirements" strengthens rather than
weakens the argument that prognosis is a defined deliverable the prototype does not attempt.

Two standards are worth citing for what the platform already does well, because a thesis
tends to under-claim it: the schema-as-code contract with a parity check, the frozen scaler
and normal reference shipped as part of the model version, and the per-vector provenance
are exactly the artefacts a data-quality process framework for machine learning
(ISO/IEC 5259-4:2024) asks an organisation to establish; and a review queue in which a
suggestion is recorded before the answer, and the answer is what trains, is a working
instance of human oversight with operator override (NIST AI RMF 1.0 MEASURE 2.11; EU AI Act
Art. 14). The product-quality frame (ISO/IEC 25010:2023, nine characteristics) is the right
place to record the trustworthiness discussion, with the AI-specific properties taken from
the AI standards rather than invented.

## 14. Data and mechanisms that currently earn nothing

Stated with the measurement that shows it, because "useless" without evidence is just
opinion. Nothing here says *delete*: several are kept on purpose, with the cost recorded,
which is the correct handling.

1. **The residual shares as a classifier input on their own** — 0.632 against a 0.789
   constant answer. Kept for attribution; must not be presented as classification signal.
2. **`motor_current_p05` and `motor_power_w_p05`** — 1.00 of their variance is a between-vehicle
   difference; after per-vehicle centring they are nearly constant, so they widen the distance
   without moving within a vehicle. Kept deliberately as the only "window spent at the floor"
   reading; the first columns a screening test would challenge.
3. **The two envelope peakiness columns, and the two envelope shape columns read alone** — the
   published ablation removes peakiness from the six and stays at 0.920, and each pair on its own
   reaches only 0.880, the window-half figure. What the six-column gain turns on is the *area*
   over the warning line: removing it returns the vector to 0.880. Kept, with `FEATURES.md` saying
   in terms that three positives are not evidence they are useless.
4. **`vx` and `omega` in any physical reading** — already excluded, and now with written
   reasons in `PLANT_PROFILE_EXCLUDED`. Their shares remain, which is where the detector's
   opinion about them properly lives.
5. **`vibration_rms` as a bearing-diagnosis claim** — the channel earns its place as a
   drive-train state signal and does not earn it as envelope/kurtosis diagnostics at 1 Hz.
6. **p05 and p95 computed over a 60-sample window** — third-order statistics on 60 draws are
   noisy; the design is defensible (they are far more stable under varying episode length than
   min and max, which was the reason for them) but their stability has never been measured. A
   bootstrap interval per column settles it.
7. **Anything that counts windows** — already removed, and the reason is archived: the retired
   51-column contract's distance correlated +0.82 with episode length, which is a proxy for how
   long a person took to answer. That is the single most instructive dead-end in the project and
   belongs in the thesis as one.

## 15. Data and mechanisms that are missing

Ordered by what they would change.

1. **A comparator and a threshold-free metric for stage 1.** A rolling mean, PCA or
   Mahalanobis baseline beside the autoencoder, plus episode-level precision/recall or VUS-PR,
   with point-adjust renounced in the text. This is the single most likely attack on the
   evaluation chapter, and the cheapest to close.
2. **A stated detectability boundary for vibration.** At 1 Hz, bearing fault frequencies are
   unobservable; say so, and say what sensor would change it (a 512 Hz-plus burst window, or at
   least kurtosis and crest factor per channel). Cite the bearing-diagnostics tutorial for the
   claim that broadband RMS is not envelope analysis.
3. **Commanded-versus-actual control residuals.** The protocol carries commanded velocity, so
   a tracking-error residual is the cheapest diagnostic signal available and is unused, while
   raw `vx` is used. A residual is invariant to the route in a way raw speed is not.
4. **Context variables that explain the physical block:** route or mission identity, ambient
   temperature, duty cycle, battery state of health and cycle count. The first of these is the
   standard treatment of the `vx`/`omega` route confound — condition on it rather than delete it.
5. **A maintenance/work-order join.** The operator's answer is currently the only ground truth;
   timestamps of physical work would let accuracy be validated against something other than the
   review queue.
6. **A drift monitor tied to the model version:** live score distribution against the frozen
   validation distribution, with a named re-baselining procedure. Without it the frozen-threshold
   decision is an assumption; with it, it is a policy.
7. **Reproducible feature screening for stage 2** as an artefact rather than a narrative:
   mutual information or ANOVA against the label, a collinearity check (VIF) among the ratios,
   the share of each column's variance explained by vehicle identity, and permutation importance
   per block on the held-out-vehicle split. The project already does these ablations by hand;
   making them a script is what turns them into evidence.
8. **One stage-2 comparator** (1-NN on the same scaled space; optionally ROCKET with a linear
   head) and **confidence intervals** on every reported figure — a Wilson interval on 23 of 25
   is wide enough that the thesis should not have to defend a 0.92 against a 0.88.
9. **Operational KPIs and label provenance**: false-alarm rate per vehicle-day, detection
   latency to first `ANOMALY`, time-to-answer, mean time to resolve; and for labels, who or what
   annotated, with what tool, and whether two reviewers ever saw the same episode.
10. **A self-reinforcement check on the feedback loop:** record, per confirmation, whether the
    operator agreed with the mapper's suggestion, and report the share. A learning loop that is
    fed by answers given next to its own suggestions needs that number on the report.

## 16. How the metrics must be reported for this to survive a review

| Claim to be made | Report this | Not this |
|---|---|---|
| "The detector finds faults" | episode-level recall against a detection latency, with the false-alarm rate per vehicle-day at that latency, against a trivial baseline; VUS-PR as the threshold-free summary | point-adjusted F1; a validation loss on its own |
| "The thresholds are right" | the score distributions of normals and of injected faults in the same units, the chosen lines, and the area where they overlap | a 2-σ formula without the distribution it was applied to |
| "The mapper classifies faults" | per class: precision / recall / F1 **with support**, coverage and abstention, a risk-coverage curve on held-out data, the constant-answer baseline, and a Wilson interval | a single macro-F1 or accuracy without coverage and baseline |
| "The vector is good" | block ablations on a leave-one-vehicle-out and a chronological split, plus the distance-against-duration correlation that shows the geometry is not a clock | a leave-one-out number that a held-out vehicle collapses |
| "The system is usable" | time-to-answer, share of confirmations that agreed with the suggestion, disagreement between two reviewers | the absence of complaints |

## 17. What to do about it, in order

1. **P0 — evaluate stage 1 properly** (baseline + episode-level metric + alarm-rate-versus-latency
   curve). Until it exists, the detector chapter may describe the mechanism but cannot claim
   performance.
2. **P0 — check the operating point of the two lines against labels before the campaign starts.**
   §9.2 has the reason: zero `ANOMALY` classifications in 157,283 windows, three named faults all
   peaking below the anomaly line, and the line's only two exceedances belonging to a reviewed
   false alarm. Re-deriving both lines as tail quantiles with a stated target false-alarm rate, and
   reporting the score distributions of normals and named faults together, is cheaper now than
   after a campaign has been collected against lines nobody calibrated.
3. **P0 — put the constant baseline beside every stage-2 number, with intervals.** 0.789 is the
   floor of the current corpus and 0.920 of 25 examples is one example of evidence.
4. **P1 — run the screening suite and the two comparators as a script** and archive the output as
   a generated appendix; the contract signature makes any resulting column removal cheap while the
   campaign has not started.
5. **P1 — state the detectability boundary** for vibration, and the scope statement for
   prognostics, in the vocabulary of the condition-monitoring standards, citing ISO 13381-1:2025
   rather than the withdrawn 2015 edition, and carry the one unmet requirement-level gap (§13.6:
   no published data-quality indicator).
6. **P1 — add the drift monitor** and the four KPIs; both are small, both are what makes the
   frozen thresholds and the human loop defensible claims rather than design opinions. To the four
   KPIs add the queue's own two — time a card spends in the queue, and the share of confirmations
   that agreed with the suggestion — plus the alarm-philosophy sentences §9.2 names, which are the
   structure IEC 62682 requires and none of which costs more than a paragraph and a timestamp.
7. **P2 — commanded-velocity residuals and route context** as channels, and a quantile-sized
   acceptance ball with a second-nearest margin — the floor of 1·0 spreads removed — evaluated by
   the change in the coverage-risk curve on stored examples, reported as an area against the
   constant-answer comparator so the reject rule has a number beside it.
8. **P2 — a small human-factors pilot**: two reviewers over one campaign week, measuring
   disagreement and time-to-answer, with a confident-learning label-error count computed from the
   answers as they accumulate. It is the only evidence available for the human-oversight chapter.

## 18. Citation ledger

Verified against Crossref, arXiv or the publisher on 2026-12-23 unless marked. Where a review
input gave a different author list, the corrected one is printed.

**Verified**

- Kim, S., Choi, K., Choi, H.-S., Lee, B., Yoon, S. (2022). *Towards a Rigorous Evaluation of
  Time-Series Anomaly Detection*. AAAI 36(7):7194–7201. doi:10.1609/aaai.v36i7.20680.
- Sehili, M. El A., Zhang, Z. (2023). *Multivariate Time Series Anomaly Detection: Fancy
  Algorithms and Flawed Evaluation Methodology*. arXiv:2308.13068; Springer LNCS (TPCTC 2023),
  doi:10.1007/978-3-031-68031-1_1. *(Received as "Wagner et al."; that attribution is wrong.)*
- Liu, Q., Paparrizos, J. (2024). *The Elephant in the Room: Towards A Reliable Time-Series
  Anomaly Detection Benchmark*. NeurIPS 37 (D&B). doi:10.52202/079017-3437.
- Wu, R., Keogh, E. (2022). *Current Time Series Anomaly Detection Benchmarks are Flawed and are
  Creating the Illusion of Progress*. ICDE 2022, doi:10.1109/icde53745.2022.00116 (extended
  abstract; the TKDE version carries the full study).
- Paparrizos, J., Kang, Y., Boniol, P., Tsay, R.-S., Palpanas, T., Franklin, M. (2022). *TSB-UAD*.
  PVLDB 15. doi:10.14778/3529337.3529354.
- Paparrizos, J., Boniol, P., Palpanas, T., Tsay, R.-S., Elmore, A. J., Franklin, M. (2022).
  *Volume Under the Surface - New Accuracy Evaluation Measure for Time-Series Anomaly Detection*.
  PVLDB 15(12). doi:10.14778/3551793.3551830. This is the source of the VUS and VUS-PR metrics
  recommended above. *(The adjacent DOI 10.14778/3547305.3547313 resolves to an unrelated paper —
  a trap worth knowing when the DOI is typed from memory.)*
- Sørbø, S., Ruocco, M. (2023). *Navigating the metric maze: a taxonomy of evaluation metrics for
  anomaly detection in time series*. Data Mining and Knowledge Discovery.
  doi:10.1007/s10618-023-00988-8.
- Randall, R. B., Antoni, J. (2011). *Rolling element bearing diagnostics — A tutorial*.
  Mechanical Systems and Signal Processing 25(2):485–520. doi:10.1016/j.ymssp.2010.07.017.
- Geirhos, R., Jacobsen, J.-H., Michaelis, C., Zemel, R., Brendel, W., Bethge, M., Wichmann, F. A.
  (2020). *Shortcut learning in deep neural networks*. Nature Machine Intelligence 2.
  doi:10.1038/s42256-020-00257-z.
- Grinsztajn, L., Oyallon, E., Varoquaux, G. (2022). *Why Do Tree-Based Models Still Outperform
  Deep Learning on Typical Tabular Data?* NeurIPS 35. doi:10.52202/068431-0037.
- Ren, H., Xu, B., Wang, Y., Yi, C., Huang, C., Kou, X., Xing, T., Yang, M. (2019). *Time-Series
  Anomaly Detection Service at Microsoft*. KDD 2019. doi:10.1145/3292500.3330680. *(Received as
  "Chen et al."; and note its method is spectral-residual plus CNN, not an autoencoder.)*
- Malhotra, P., Ramakrishnan, A., Anand, G., Vig, L., Agarwal, P., Shroff, G. (2016). *LSTM-based
  Encoder-Decoder for Multi-sensor Anomaly Detection*. ICML 2016 Anomaly Detection Workshop.
  arXiv:1607.00148.
- Lubba, C. H., Sethi, S. S., Knaute, P., Schultz, S. R., Fulcher, B. D., Jones, N. S. (2019).
  *catch22: CAnonical Time-series CHaracteristics*. DMKD. doi:10.1007/s10618-019-00647-x.
- Dempster, A., Petitjean, F., Webb, G. I. (2020). *ROCKET*. DMKD. doi:10.1007/s10618-020-00701-z.
- Peng, H., Long, F., Ding, C. (2005). *Feature selection based on mutual information criteria of
  max-dependency, max-relevance, and min-redundancy*. IEEE TPAMI. doi:10.1109/TPAMI.2005.159.
- Dormann, C. F., Elith, J., Bacher, S., et al. (2012). *Collinearity: a review of methods to deal
  with it and a simulation study evaluating their performance*. Ecography.
  doi:10.1111/j.1600-0587.2012.07348.x.
- Altmann, A., Toloşi, L., Sander, O., Lengauer, T. (2010). *Permutation importance: a corrected
  feature importance measure*. Bioinformatics. doi:10.1093/bioinformatics/btq134.
- Li, C., Zhang, S., Qin, Y., Estupinan, E. (2020). *A systematic review of deep transfer learning
  for machinery fault diagnosis*. Neurocomputing. doi:10.1016/j.neucom.2020.04.045.
- Saxena, A., Celaya, J., Saha, B., Saha, S., Goebel, K. (2010). *Metrics for Offline Evaluation of
  Prognostic Performance*. IJPHM 1(1). doi:10.36001/ijphm.2010.v1i1.1336.
- Siffer, A., Fouque, P.-A., Termier, A., Largouet, C. (2017). *Anomaly Detection in Streams with
  Extreme Value Theory*. KDD 2017. doi:10.1145/3097983.3098144. The basis of the threshold verdict
  in §13.2: a tail is estimated and the line is set from a target false-alarm rate.
- Davis, N., Raina, G., Jagannathan, K. (2019). *LSTM-Based Anomaly Detection: Detection Rules from
  Extreme Value Theory*. EPIA 2019, LNCS. doi:10.1007/978-3-030-30241-2_48. The closest published
  counterpart to this platform's scoring rule, and the source of the objection to assuming a
  Gaussian reconstruction-score tail.
- Vignotto, E., Engelke, S. (2020). *Extreme value theory for anomaly detection — the GPD
  classifier*. Extremes. doi:10.1007/s10687-020-00393-0.
- El-Yaniv, R., Wiener, Y. (2010). *On the Foundations of Noise-free Selective Classification*.
  JMLR 11(53):1605–1641. The defining statement of the risk-coverage trade the mappers sit inside.
- Geifman, Y., El-Yaniv, R. (2017). *Selective Classification for Deep Neural Networks*. NeurIPS
  2017. arXiv:1705.08500.
- Hendrickx, K., Perini, L., Van der Plas, D., Meert, W. et al. (2021). *Machine Learning with a
  Reject Option: A survey*. arXiv:2107.11277.
- Zhou, H., Van Landeghem, J., Popordanoska, T., Blaschko, M. B. (2024). *A Novel Characterization
  of the Population Area Under the Risk Coverage Curve (AURC) and Rates of Finite Sample
  Estimators*. arXiv:2410.15361. The one-number summary recommended for a reject-option mapper.
- Northcutt, C. G., Jiang, L., Chuang, I. S. (2021). *Confident Learning: Estimating Uncertainty in
  Dataset Labels*. JAIR 70:1373–1411. doi:10.1613/jair.1.12125.
- Plank, B. (2022). *The "Problem" of Human Label Variation: On Ground Truth in Data, Modeling and
  Evaluation*. EMNLP 2022:10671–10682. doi:10.18653/v1/2022.emnlp-main.731. The argument that a
  single annotator's answer is not a neutral ground truth, which §13.5 applies to this queue.
- ISO/IEC 25010:2023, *Systems and software Quality Requirements and Evaluation (SQuaRE) — Product
  quality model* (nine characteristics). iso.org/standard/78176.html.
- ISO/IEC 5259-4:2024, *Artificial intelligence — Data quality for analytics and machine learning
  (ML) — Part 4: Data quality process framework*. *(The series title is not "AI quality — Data
  quality", as one input rendered it.)*
- Condition-monitoring series, verified at catalogue level (BSI/ISO records, part numbers to be
  confirmed against the purchased text): ISO 17359 *Condition monitoring and diagnostics of
  machines — General guidelines*; ISO 13372 *… — Vocabulary*; ISO 13373 *… — Vibration condition
  monitoring*; ISO 13374-1 *… — Data acquisition, state monitoring …*; ISO 20816-1 *Mechanical
  vibration — Evaluation of machine vibration by measurements on non-rotating parts*.
- ISO 13374-2:2007, *Condition monitoring and diagnostics of machines — Data processing,
  communication and presentation — Part 2: Data processing* (corrected version 2008-01; confirmed
  current at the 2021 review, still under periodic review). **Text read from the published preview,
  not paraphrased**: §4.1 "The DA, DM and SD blocks are responsible for assessing data quality.
  Output should be identified as good, bad or undetermined"; §4.2, Figure 3, "The output of all DA
  blocks shall contain the following: digitized data; time-order/time-reference data, normally
  referenced with UTC and local time zone; data quality indicator (e.g. 'bad', 'good', 'unknown',
  'under review', etc.)". This is the shall-clause quoted in §13.6.
- ISO 13381-1:2025, *Condition monitoring and diagnostics of machine systems — Prognostics — Part 1:
  General guidelines and requirements*, 3rd edition, September 2025, 23 pp; cancels and replaces
  ISO 13381-1:2015, withdrawn 2025-09-02 (main changes recorded in the foreword: updated
  definitions, revised data requirements, revised modelling types, revised failure-modelling
  techniques). Verified on the ISO catalogue record and the published preview.
- IEC 62682:2022, *Management of alarm systems for the process industries*, edition 2.0,
  December 2022 (IEC/TC 65/SC 65A). Clause structure and the metric list verified from the
  published preview: cl. 16.2 requires that the alarm system be monitored and its performance
  assessed against the targets in the alarm philosophy; cl. 16.3.2–16.3.10 name the metrics —
  average and peak alarm rate per operator console, floods, frequently occurring alarms, chattering
  and fleeting alarms, stale alarms, annunciated and rationalised priority distribution,
  unauthorised suppression — and the summary table gives the targets quoted in §9.2 (about six per
  console-hour very likely acceptable, about twelve the maximum manageable, at least 30 days of data
  to compute them). The transfer to an AGV review queue is by analogy and §9.2 says so.

**Claims from review inputs that this repository's own code refutes** — neither is a citation, both
are the kind of sentence that reaches a draft and survives there:

- *"The 5/3 streak constants have no run-length or false-alarm analysis behind them."* They do:
  `scoring/anomaly_detection.py` records the measurement on the 1,02 M-window baseline (every
  false-positive episode on a regime transition, half at most two windows, 90 % at most seven,
  injected faults elevated for their whole duration). See §13.2.
- *"`area_over_warning_log` sits in the relevance vector."* It is one of the six envelope columns,
  and the envelope is measured over an episode's whole interval and therefore belongs to the
  **incident** vector; the relevance vector is measured over one fixed 60-second window and cannot
  contain a duration at all. The legitimate version of the objection is narrower but sharper than
  the one received: *all six* envelope columns are parameterised by the detector's warning line —
  the minutes are minutes with an elevated window, the area is line-minutes above the warning line,
  the rise and fall are measured between crossings of it, and both score ratios take their
  denominators from the median of the elevated scores. A change to the warning line therefore
  redefines the entire block, and `METRICS.md` measures that one of the six (`area_over_warning_log`)
  carries its whole gain: 22 of 25 without the envelope, 23 of 25 with it, back to 22 with that one
  column removed. That is the same coupling §13.2 objects to, and one more reason the line needs a
  published rate rather than a maximum.

**Not safe to cite as received** (searched arXiv, Crossref and the web; not found, or found under
different authorship — this is the list to strike from any draft)

- "Bläsius et al. 2023, *A Critical Evaluation of the Model Evaluation Problem*". The claims
  attributed to it are carried by Kim 2022 and Liu & Paparrizos 2024 above.
- "Chen & Thill, *TSAD with Deep Learning: Standard Benchmarks…* (IDEAL 2021)".
- "*To DSP or not to DSP*" (Neurocomputing 2023).
- "Dmitrevska & Gilletrieb (2019), simple models on small datasets".
- "Wagner et al. (2024)" for arXiv:2308.13068 → Sehili & Zhang, above.
- "Chen et al., KDD 2019" → Ren et al., above.
- Malhotra et al. (2015, IJCNN) as distinct from the verified 2016 workshop paper.
- L2X as an interpretability anchor here (tree-ensemble attribution is marginal for this model).
- NIST AI RMF 1.0 MEASURE 2.11, EU AI Act (Regulation (EU) 2024/1689) Art. 14, and the ISO/TR 15066
  ergonomics standard: the substance is right, but quote the sentence from the official text
  before it enters the manuscript. One review input also gave ISO/TR 15066 as 2025; the correct
  edition is 2024.

- "El-Yaniv & Wiener (2010), arXiv:1005.3570". The identifier is not that paper: arXiv:1005.3570 is
  an astronomy paper on Saturn's stratosphere. Cite the JMLR record given above, and note the page
  range is 1605–**1641**, not 1605–1631 as one input had it.
- "Einbinder-Keidar & Feder (2023), *Active Learning Meets Validation Sets with Noisy Labels*,
  doi:10.36227/jami.24567.20283" and "Kescrig, Bonet et al., *Noise-aware human-in-the-loop …*".
  Neither resolves at Crossref under that DOI or that title, and neither is needed: the point they
  were cited for — that acquisition and validation must both account for label noise, and that a
  single reviewer cannot authenticate its own labels — is carried by Plank (2022) and Northcutt et
  al. (2021) above.
- The backdooring-evaluation paper by Gu, Liu, Dolan-Gavitt & Garg as "IEEE S&P 2019". The venue does
  not exist on the record: the published version is *BadNets: Evaluating Backdooring Attacks on Deep
  Neural Networks*, IEEE Access 7:47230–47244 (2019), doi:10.1109/access.2019.2909068, and the
  arXiv preprint (1708.06733) carries no venue in its own metadata. Cite the venue that exists. The
  same trap applies to the concept-drift review of Lu, Liu, Dong, Gu, Gama & Zhang, which is IEEE
  TKDE 2018 (doi:10.1109/TKDE.2018.2876857, *Learning under Concept Drift: A Review*), not a 2010
  paper — the adjacent DOI 10.1109/TKDE.2010.19 is an inside front cover.
- "ISO/IEC 25012 is withdrawn". It is not: the ISO catalogue shows ISO/IEC 25012:2008, *Software
  engineering — SQuaRE — Data quality model*, as Published, last reviewed and **confirmed on
  3 January 2025** (stage 90.93), 13 pages, defining fifteen data-quality characteristics under the
  inherent and system-dependent points of view. If a data-quality model is wanted beside the
  process framework of ISO/IEC 5259-4, this is a legitimate citation; if a *measurement* standard is
  wanted, the series partner is ISO/IEC 25024:2015.

**How to re-check any line above**: `curl -s https://api.crossref.org/works/<doi>` for a DOI,
`https://arxiv.org/abs/<id>` for an arXiv number, and the ISO or IEC webstore page for a standard
designation. A citation that resolves to a different title or author list than the one printed is a
citation to delete, not to re-word.

---

## 19. One-paragraph answer, if the thesis needs one

Recognition is done twice, by a detector and two mappers that never train together: an LSTM autoencoder
turns sixty seconds of nine contracted channels into a reconstruction score, and two lines taken
from the validation errors of normal operation — mean plus two spreads, and the worst error
normals ever produced — turn the score into `NORMAL`, `SUSPICIOUS` or `ANOMALY`, with promotion
only after a streak long enough to survive the platform's measured false-positive signature. What
reaches a person is an incident described by 43 measured columns — where the error fell, how far
past the machine's own lines it ran, how steadily, what the plant did in that minute against that
vehicle's own normal, and what the fault did over the whole interval until the plant said it was
back. Two nearest-centroid mappers with acceptance balls and an explicit refusal then answer
whether it is a real problem and what to call it, and the operator's answer, not the suggestion,
is what the mappers learn from next time. The metrics follow from the refusal: coverage and
abstention rate first, precision, recall and F1 over the answers actually given, a baseline
always beside them, and an accuracy refused outright when every name has one example. The design
is conservative in the ways the literature asks to be conservative and thin in two of the ways it
asks to be evaluated: there is no simple baseline and no threshold-free metric behind the
detector, and the classifier has not yet been shown to beat a constant answer on a corpus of
twenty-eight answers, one named fault and a relevance coverage of 0.17. Above all, the operating
point has never been checked against a label: across 157,283 logged windows the upper line has
never fired, every fault a human has named peaked below it, and the only two windows that passed it
belonged to an episode that was then reviewed as noise — which is not proof that the line is wrong,
and is exactly the reason to stop deriving it from a sample maximum and start reporting the
false-alarm rate it stands for.
