-- Canonical QuestDB Table Schema for fleet_anomalies
-- Ingests real-time inference results from fleet-anomalies Kafka topic

CREATE TABLE IF NOT EXISTS fleet_anomalies (
  timestamp             TIMESTAMP,
  manufacturer          SYMBOL,
  agv_id                SYMBOL,
  key                   SYMBOL,
  window_start          STRING,
  window_end            STRING,
  model_name            SYMBOL,
  model_version         SYMBOL,
  anomaly_score         DOUBLE,
  warning_threshold     DOUBLE,
  anomaly_threshold     DOUBLE,
  classification        SYMBOL,
  feat_share_vx                  DOUBLE,
  feat_share_omega               DOUBLE,
  feat_share_battery_voltage     DOUBLE,
  feat_share_battery_current     DOUBLE,
  feat_share_battery_temperature DOUBLE,
  feat_share_motor_current       DOUBLE,
  feat_share_motor_temperature   DOUBLE,
  feat_share_motor_power_w       DOUBLE,
  feat_share_vibration_rms       DOUBLE,
  plant_battery_voltage_p50     DOUBLE,
  plant_battery_voltage_p05     DOUBLE,
  plant_battery_voltage_p95     DOUBLE,
  plant_battery_current_p50     DOUBLE,
  plant_battery_current_p05     DOUBLE,
  plant_battery_current_p95     DOUBLE,
  plant_battery_temperature_p50 DOUBLE,
  plant_battery_temperature_p05 DOUBLE,
  plant_battery_temperature_p95 DOUBLE,
  plant_motor_current_p50       DOUBLE,
  plant_motor_current_p05       DOUBLE,
  plant_motor_current_p95       DOUBLE,
  plant_motor_temperature_p50   DOUBLE,
  plant_motor_temperature_p05   DOUBLE,
  plant_motor_temperature_p95   DOUBLE,
  plant_motor_power_w_p50       DOUBLE,
  plant_motor_power_w_p05       DOUBLE,
  plant_motor_power_w_p95       DOUBLE,
  plant_samples                 DOUBLE,
  plant_span_seconds            DOUBLE
) TIMESTAMP(timestamp) PARTITION BY DAY TTL 7 DAYS WAL;

-- CREATE IF NOT EXISTS does not add columns to a table that already exists.
-- A repeat apply is ignored when the column is already there (see init.sh).
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_vx DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_omega DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_battery_voltage DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_battery_current DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_battery_temperature DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_motor_current DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_motor_temperature DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_motor_power_w DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN feat_share_vibration_rms DOUBLE;

ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_voltage_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_voltage_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_voltage_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_current_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_current_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_current_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_temperature_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_temperature_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_battery_temperature_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_current_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_current_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_current_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_temperature_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_temperature_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_temperature_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_power_w_p50 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_power_w_p05 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_motor_power_w_p95 DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_samples DOUBLE;
ALTER TABLE fleet_anomalies ADD COLUMN plant_span_seconds DOUBLE;

ALTER TABLE fleet_anomalies DROP COLUMN top_features_summary;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_1;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_1_contrib;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_2;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_2_contrib;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_3;
ALTER TABLE fleet_anomalies DROP COLUMN top_feature_3_contrib;

ALTER TABLE fleet_anomalies SET TTL 7 DAYS;
