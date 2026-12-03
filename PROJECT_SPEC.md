JOMO KENYATTA UNIVERSITY OF AGRICULTURE AND TECHNOLOGY

Kilimo-Stream: Real-Time Micro-Climate Telemetry and AI-Driven Eco-Credit Scoring Platform for Agri-FinTech

BACKGROUND

Smallholder farming forms the backbone of Kenya’s agricultural economy and overall GDP. However, smallholder farmers face severe financial exclusion due to traditional credit scoring models used by commercial banks and microfinance institutions. Traditional financial scoring relies heavily on historical bank statements, formal collateral, and static income records-metrics that fail to reflect agricultural realities. Because financial institutions cannot quantify farming risks, they either charge exorbitant interest rates or deny credit entirely.

System & Domain Overview

Kilimo-Stream is a real time Agri-fintech streaming and AI evaluation platform designed to bridge the gap between smallholder farmers and financial institutions. By shifting the assessment paradigm from post-hoc financial tracking to real-time agronomic telemetry, Kilimo-Stream continuously computes a dynamic Eco-Credit Score. The system ingests streaming micro-climate data (soil moisture, rainfall patterns, localized temperature fluctuations) and cross-references it with geospatial land boundaries and localized agronomic knowledge bases to dynamically quantify risk and issue climate mitigation recommendations.

Problem Statement

Smallholder farmers in Kenya are trapped in a credit-access bottleneck caused by asymmetric risk information between lenders and borrowers.

Unquantified Micro—Climate Risk: Traditional credit algorithms treat broad geographical regions uniformly, ignoring micro-climatic variances that significantly impact crop yield.

Lagging Financial Metrics: Financial evaluation relies on past transaction history rather than active crop health and environmental indicators.

Lack of actionable risk mitigation: When weather anomalies occur, financial institutions lack real-time visibility, and farmer lack data-driven guidance to save yield, leading to predictable defaults.

Without a system that ingests real-time environmental telemetry and dynamically quantifies credit risk, financial inclusion for smallholder farmers remains constrained.

Proposed Solution

Kilimo-stream introduces an event -driven microservices architecture coupled with Retrieval-Augmented Generation AI engine:

Event-Driven Telemetry Stream: Utilizes distributed streaming message brokers to ingest high-throughput sensor payloads and weather API telemetry into localized, topic-based streams organized by geographic regions and crop types.

Geospatial & Core Backend Services: Implements core backend microservices backed by spatial relational databases to index exact polygon boundaries of farm plots and manage farmer onboarding profiles.

Stream Aggregations: A dedicated streaming ingestion service consumes telemetry events to calculate real-time rolling metrics (e.g., precipitation deficits, heat stress indices).

AI-Driven Assessment Engine: Replaces static rule engines with an intelligent retrieval-augmented vector database pipeline. It matches incoming climate anomalies against localized agricultural research literature to produce real-time dynamic mitigation plans alongside updated Eco-Credit Scores.

Cloud Infrastructure & Scale: Deployed on containerized cloud infrastructure configured to handle high throughput, low latency, and continuous data ingestion under heavy workloads.

Objectives

Main Objective

To design, implement, and evaluate a real-time micro-climate streaming and AI-driven credit risk assessment platform that dynamically generates Eco-credit Scores for smallholder farmers in Kenya.

Architect an Event Ingestion Engine: Build distributed message queue topic structures to ingest high-frequency micro-climate payloads (temperature, soil moisture, rainfall).

Develop Geospatial Data Management: Implement backend microservices integrated with spatial database extensions to manage farmer profiles and farm polygon boundaries.

Implement Real-Time Risk Aggregation: Create stream-processing microservices to aggregate continuous telemetry indicators into real-time risk metrics.

Deploy an AI Ingestion & Retrieval Pipeline: Integrate an AI engine with vector databases to evaluate aggregated risk against agricultural domain knowledge and generate dynamic mitigation plans.

Simulate Cloud Scalability: Deploy the end-to-end pipeline on cloud infrastructure and evaluate system throughput, end-to-end latency, and credit scoring responsiveness under load.

Literature Review & Research Questions

Literature Review Context

Traditional credit risk modeling in rural sub-Saharan Africa relies primarily on character-based scoring or static asset collateral. Recent advancements in satellite imagery and remote sensing have improved high-level crop monitoring, but often suffer from latency issues and lack localized micro-climate resolution. Furthermore, existing Agri-FinTech applications rely on static decision trees, which fail to capture complex environmental risks or provide context-aware mitigation strategies.

Kilimo-Stream builds upon event-driven architecture (EDA) principles and modern knowledge retrieval techniques to integrate continuous telemetry with domain-specific knowledge bases, bridging the gap between raw agronomic IoT data and dynamic credit risk computation.

Research Questions

RQ1: How effectively can real-time event-driven streaming architecture ingest and aggregate micro-climate telemetry compared to traditional batch processing systems?

RQ2: To what extent does integrating real-time environmental metrics (soil moisture, local rainfall) into an Eco-Credit Score improve credit risk visibility compared to static financial history?

RQ3: How accurately can an AI knowledge-retrieval pipeline produce actionable crop-mitigation plans from agronomic literature when triggered by micro-climate stress events?

 System & Database Design:

Schema design in spatial databases for storing coordinate polygons representing farm plots.

Event broker topic architecture design split by location and crop type.

 Backend & Stream Implementation:

Build modular backend services using Object-Oriented paradigms (Python FastAPI core services and React dashboard client).

Configure the AI pipeline to process, chunk, embed, and index localized agricultural research literature into a vector database for rapid semantic retrieval.

 Cloud Deployment & Simulation:

Containerize services and deploy to cloud compute nodes.

Run load-testing scripts simulating high-volume sensor payload emissions to test consumer concurrency and throughput.

Validation & Evaluation:

Measure ingestion latency, retrieval accuracy, and Eco-Credit Score calculation speed under simulated weather stress scenarios.

METHODOLOGY

The project will adopt Object-Oriented Analysis and Design (OOAD) as the primary methodology for analyzing, designing and developing the proposed Kilimo-Stream platform.

OOAD will provide a structured approach to understanding the system requirements, identifying relevant objects and defining their relationships and interactions.

The methodology will involve the following stages:

Object-Oriented Analysis

The system requirements will be gathered and analyzed to identify the main actors, objects and functionalities of the proposed platform. The analysis will focus on farmer management, environmental data collection, agricultural risk assessment and AI-powered recommendations.

 Object-Oriented Design

The identified system components will be translated into an object-oriented design. UML diagrams, including use case diagrams, class diagrams, sequence diagrams and activity diagrams, will be developed to illustrate the system structure, relationships and interactions.

 System Implementation

The system is implemented using Python and FastAPI for the backend API and stream services, paired with a React/Vite web dashboard. Object-oriented programming principles such as encapsulation, abstraction, and modularity guide the service layer (`GeospatialService`, `StreamProcessorService`, `EcoCreditEngineService`, `RAGAdvisoryService`, and `EventBrokerService`).

Kafka-compatible event streaming (Redpanda) facilitates environmental event streaming across region- and crop-partitioned topics, while PostgreSQL with PostGIS and `pgvector` manages relational, geospatial, and vector embedding data for AI-powered agricultural recommendations.

System Testing

The developed components will undergo functional and integration testing to verify that they meet the specified requirements. Performance testing will also be conducted to evaluate environmental event processing and system responsiveness.

System Evaluation

The completed prototype will be evaluated based on its ability to process environmental data, update agricultural risk indicators, generate Eco-Credit Scores and provide relevant agricultural recommendations.

Resources & Budget

The estimated resource budget for development, cloud infrastructure, and data simulation over the project lifecycle is outlined below:

Resource Category

Description / Tooling

Estimated Cost (KES)

Cloud Infrastructure

Managed cloud hosting (Compute nodes, Managed Event Clusters, Spatial DB instances)

45,000

Development Hardware

Workstation & local development environment

0 (Existing)

Domain Data Assets

External Weather API subscriptions & simulated IoT payload generation

15,000

Contingency

Agricultural extension publications & regional soil/crop datasets

5,000

Total Estimated Budget

Miscellaneous testing costs and domain registration

70,000 KES

Schedule

The development lifecycle spans 12 weeks, structured into six bi-weekly sprints:

Weeks 1–2: Requirements gathering, system architecture finalization, database design (spatial DB setup).

Weeks 3–4: Core microservices development (Farmer onboarding & geospatial boundary indexing).

Weeks 5–6: Event broker setup & real-time telemetry producer/consumer implementation.

Weeks 7–8: AI retrieval pipeline implementation & vector database document indexing.

Weeks 9–10: Cloud infrastructure deployment, system pipeline orchestration, and end-to-end integration.

Weeks 11–12: Load testing, throughput evaluation, final bug fixes, and project write-up.

Gantt Chart

Task Name

W1-2

W3-4

W5-6

W7-8

W9-10

W11-12

1. Requirements & Design

[XX]

2. Geospatial Microservices

[XX]

3. Event Streaming Pipeline

[XX]

4. AI Retrieval Pipeline

[XX]

5. Cloud Deployment

[XX]

6. System Testing & Report

[XX]
