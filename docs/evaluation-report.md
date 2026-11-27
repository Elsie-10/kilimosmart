# Kilimo-Stream Empirical Evaluation Report (RQ1–RQ3)

Generated: `2026-11-27T09:48:19.862282+00:00`

## RQ1: Real-Time Event Streaming vs. Batch Ingestion

| Metric | Single-Event Streaming | Batch Ingestion |
| :--- | ---: | ---: |
| Events Processed | 40 | 40 |
| Throughput (events/sec) | 72.75 | 437.13 |
| Mean / Total Latency (ms) | 13.745 | 91.506 |
| p50 / p95 / p99 Latency (ms) | 13.243 / 17.241 / 22.138 | — |
| Rolling Aggregation Latency (ms) | 11.74 | — |

## RQ2: Eco-Credit Score Sensitivity Under Micro-Climate Stress

| Scenario | Score (300-850) | Risk Grade | Credit Limit (KES) | Drought Risk | Advisory Triggered |
| :--- | ---: | :--- | ---: | :--- | :--- |
| NORMAL | 815 | LOW | 4,026,100 | LOW | False |
| HEATWAVE | 545 | HIGH | 2,075,600 | MODERATE | True |
| DROUGHT | 466 | SEVERE | 1,504,900 | CRITICAL | True |
| FLOOD | 717 | MODERATE | 3,318,100 | LOW | True |

- **Score Drop (NORMAL vs. DROUGHT)**: `349` points
- **Credit Limit Adjustment (KES)**: `2,521,200.00` KES
- **Stress Differentiation Verified**: `True`

## RQ3: AI / Vector RAG Retrieval Accuracy

- **Top-1 Accuracy**: `100.0%`
- **Hit@2**: `100.0%`
- **Mean Reciprocal Rank (MRR)**: `1.0`

| Benchmark Scenario | Expected Document | Top Returned IDs | Rank |
| :--- | :--- | :--- | ---: |
| Maize Drought (Nakuru) | `kalro_maize_drought_01` | `kalro_maize_drought_01, kalro_excess_rain_06, kalro_maize_heat_02` | 1 |
| Maize Heatwave (Kisumu) | `kalro_maize_heat_02` | `kalro_maize_heat_02, kalro_maize_drought_01, kalro_excess_rain_06` | 1 |
| Coffee Thermal Stress (Murang'a) | `kalro_coffee_heat_03` | `kalro_coffee_heat_03, kalro_excess_rain_06, kalro_maize_heat_02` | 1 |
| Tea Moisture & Frost (Kericho) | `kalro_tea_frost_moisture_04` | `kalro_tea_frost_moisture_04, kalro_excess_rain_06, kalro_maize_drought_01` | 1 |
| Common Beans Terminal Drought (Kitui) | `kalro_beans_drought_05` | `kalro_beans_drought_05, kalro_excess_rain_06, kalro_maize_drought_01` | 1 |
| Excess Rain & Waterlogging (All Crops) | `kalro_excess_rain_06` | `kalro_excess_rain_06, kalro_maize_heat_02, kalro_maize_drought_01` | 1 |
