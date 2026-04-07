# 🏦 Multi-Agent Loan Processing System

> **Enterprise-grade AI loan processing with multi-agent orchestration, comprehensive guardrails, and real-time observability**

[![Azure AI Foundry](https://img.shields.io/badge/Azure%20AI-Foundry-0078D4?style=for-the-badge&logo=microsoft-azure&logoColor=white)](https://azure.microsoft.com/products/ai-foundry)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE.md)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Architecture](#-architecture)
  - [End-to-End System Architecture](#end-to-end-system-architecture)
  - [Multi-Agent Orchestration Flow](#multi-agent-orchestration-flow)
  - [Guardrails Architecture](#-guardrails-architecture)
  - [Observability Stack](#-observability-stack)
- [Features](#-features)
- [Quick Start](#-quick-start)
- [Agent Specifications](#-agent-specifications)
- [Guardrails Deep Dive](#-guardrails-deep-dive)
- [API Reference](#-api-reference)
- [Deployment](#-deployment)

---

## 🎯 Overview

This system demonstrates a **production-ready multi-agent AI architecture** for automated loan processing. It showcases:

- **8 Specialized Agents** working in coordination
- **Three-Layer Guardrails** (Security, Compliance, Quality)
- **Real-time Observability** with token tracking
- **Human-in-the-Loop** review workflows
- **Azure AI Foundry** integration

---

## 🏗 Architecture

### Azure Architecture (Architecture Center Style)

![Azure Architecture](docs/azure-architecture.svg)

*Professional Azure architecture diagram with official Azure icons showing the complete deployment topology*

### Technical Architecture with Azure Services

![Detailed Architecture](docs/architecture.svg)

*Complete Azure architecture showing all services, agents, guardrails, and data flow*

### End-to-End System Architecture

```mermaid
flowchart TB
    subgraph Client["👤 Client Layer"]
        UI["Web UI<br/>Chat Interface"]
        TR["Test Runner<br/>Scenario Testing"]
        OB["Observability<br/>Dashboard"]
    end
    
    subgraph API["🔌 API Gateway"]
        FP["FastAPI Server<br/>:8000"]
        SSE["SSE Stream<br/>Real-time Events"]
    end
    
    subgraph Guardrails["🛡️ Guardrails Layer"]
        direction LR
        PII["PII<br/>Detection"]
        INJ["Injection<br/>Protection"]
        COMP["Compliance<br/>Validation"]
    end
    
    subgraph Orchestrator["🎭 Multi-Agent Orchestrator"]
        TRIAGE["🔀 Triage Agent<br/>Intent Classification<br/>& Routing"]
        
        subgraph Agents["Specialized Agents"]
            direction TB
            PR["👤 Profile<br/>Retrieval"]
            DV["📄 Document<br/>Verification"]
            EL["✅ Eligibility<br/>Assessment"]
            LC["💰 Loan<br/>Calculation"]
            PA["📦 Packet<br/>Assembly"]
            SN["✍️ Signing<br/>Agent"]
            AN["📊 Analytics<br/>Agent"]
        end
    end
    
    subgraph Azure["☁️ Azure Services"]
        AOA["Azure OpenAI<br/>GPT-4o"]
        AIF["Azure AI Foundry<br/>Project"]
        MON["Application<br/>Insights"]
        ACR["Container<br/>Registry"]
    end
    
    subgraph Data["💾 Data Layer"]
        MS["Metrics Store<br/>In-Memory"]
        PS["Pipeline State<br/>SSE Broadcast"]
    end
    
    %% Client connections
    UI --> FP
    TR --> FP
    OB --> SSE
    
    %% API to Guardrails
    FP --> Guardrails
    Guardrails --> TRIAGE
    
    %% Orchestration flow
    TRIAGE --> PR & DV & EL & LC & PA & SN & AN
    
    %% Agent to Azure
    PR & DV & EL & LC & PA & SN & AN --> AOA
    AOA --> AIF
    
    %% Telemetry
    FP -.-> MON
    Agents -.-> MS
    MS --> PS
    PS --> SSE
    
    %% Styling
    classDef primary fill:#6366f1,stroke:#4f46e5,stroke-width:2px,color:#fff
    classDef guardrail fill:#ef4444,stroke:#dc2626,stroke-width:2px,color:#fff
    classDef agent fill:#10b981,stroke:#059669,stroke-width:2px,color:#fff
    classDef azure fill:#0078d4,stroke:#005a9e,stroke-width:2px,color:#fff
    classDef data fill:#f59e0b,stroke:#d97706,stroke-width:2px,color:#fff
    
    class TRIAGE primary
    class PII,INJ,COMP guardrail
    class PR,DV,EL,LC,PA,SN,AN agent
    class AOA,AIF,MON,ACR azure
    class MS,PS data
```

---

### Multi-Agent Orchestration Flow

```mermaid
sequenceDiagram
    autonumber
    participant U as 👤 User
    participant API as 🔌 FastAPI
    participant G as 🛡️ Guardrails
    participant T as 🔀 Triage Agent
    participant O as 🎭 Orchestrator
    participant A1 as 👤 Profile Agent
    participant A2 as 📄 Document Agent
    participant A3 as ✅ Eligibility Agent
    participant A4 as 💰 Calculation Agent
    participant LLM as 🤖 GPT-4o
    participant OBS as 📊 Observability
    
    U->>API: Submit Loan Request
    API->>G: Pre-process Request
    
    rect rgb(254, 226, 226)
        Note over G: Security Guardrails
        G->>G: PII Detection & Masking
        G->>G: Injection Check
    end
    
    alt Injection Detected
        G-->>U: ❌ Request Blocked
    else Clean Request
        G->>T: Forward Clean Request
    end
    
    rect rgb(219, 234, 254)
        Note over T: Intent Classification
        T->>LLM: Analyze Request
        LLM-->>T: Task Plan + Execution Order
        T->>OBS: Pipeline Started Event
    end
    
    T->>O: Return Execution Plan
    
    rect rgb(220, 252, 231)
        Note over O,A4: Parallel/Sequential Agent Execution
        
        O->>A1: Execute Profile Retrieval
        A1->>LLM: Process Task
        A1->>OBS: Step Update (tokens, duration)
        A1-->>O: Profile Data
        
        O->>A2: Execute Document Verification
        A2->>LLM: Verify Documents
        A2->>OBS: Step Update
        A2-->>O: Verification Results
        
        O->>A3: Execute Eligibility Check
        A3->>LLM: Assess Eligibility
        A3->>OBS: Step Update
        A3-->>O: Eligibility Decision
        
        O->>A4: Execute Loan Calculation
        A4->>LLM: Calculate Terms
        A4->>OBS: Step Update
        A4-->>O: Loan Terms
    end
    
    rect rgb(254, 249, 195)
        Note over G: Post-processing
        O->>G: Validate Response
        G->>G: Compliance Check (ECOA, FCRA, TILA)
        G->>G: PII Masking in Output
    end
    
    O->>OBS: Pipeline Complete
    O-->>U: ✅ Final Response
```

---

### Agent Decision Tree

```mermaid
flowchart TD
    START(["🚀 User Request"]) --> TRIAGE
    
    TRIAGE{"🔀 Triage Agent<br/>What does the user need?"}
    
    TRIAGE -->|"Check status"| PATH_STATUS
    TRIAGE -->|"New application"| PATH_NEW
    TRIAGE -->|"Calculate terms"| PATH_CALC
    TRIAGE -->|"General inquiry"| PATH_GEN
    
    subgraph PATH_STATUS["📋 Status Check Path"]
        S1["Profile Retrieval"] --> S2["Analytics"]
    end
    
    subgraph PATH_NEW["📝 New Application Path"]
        N1["Profile Retrieval"] --> N2["Document Verification"]
        N2 --> N3["Eligibility Assessment"]
        N3 -->|Approved| N4["Loan Calculation"]
        N3 -->|Denied| N5["Generate Adverse Action"]
        N4 --> N6["Packet Assembly"]
        N6 --> N7["Signing Agent"]
    end
    
    subgraph PATH_CALC["💵 Calculation Path"]
        C1["Profile Retrieval"] --> C2["Loan Calculation"]
    end
    
    subgraph PATH_GEN["❓ General Inquiry"]
        G1["Direct LLM Response"]
    end
    
    PATH_STATUS --> RESPONSE
    N5 --> RESPONSE
    N7 --> RESPONSE
    PATH_CALC --> RESPONSE
    PATH_GEN --> RESPONSE
    
    RESPONSE(["✅ Final Response"])
    
    style TRIAGE fill:#6366f1,stroke:#4f46e5,color:#fff
    style START fill:#10b981,stroke:#059669,color:#fff
    style RESPONSE fill:#10b981,stroke:#059669,color:#fff
    style N5 fill:#ef4444,stroke:#dc2626,color:#fff
```

---

## 🛡 Guardrails Architecture

### Three-Layer Protection Model

```mermaid
flowchart TB
    subgraph Input["📥 INPUT GUARDRAILS"]
        direction TB
        I1["🔐 PII Detection<br/>━━━━━━━━━━━━<br/>• SSN Detection<br/>• Credit Card Numbers<br/>• Bank Accounts<br/>• Phone/Email<br/>• DOB Masking"]
        I2["🚫 Injection Protection<br/>━━━━━━━━━━━━<br/>• Jailbreak Patterns<br/>• Instruction Override<br/>• System Prompt Leaks<br/>• Role Manipulation"]
        I3["✅ Input Validation<br/>━━━━━━━━━━━━<br/>• Schema Validation<br/>• Content Length<br/>• Character Encoding<br/>• Format Checks"]
    end
    
    subgraph Agent["🤖 AGENTIC GUARDRAILS"]
        direction TB
        A1["🎯 Tool Use Control<br/>━━━━━━━━━━━━<br/>• Authorized Tools Only<br/>• Parameter Validation<br/>• Rate Limiting<br/>• Execution Scope"]
        A2["🔄 Handoff Validation<br/>━━━━━━━━━━━━<br/>• Context Preservation<br/>• Agent Authorization<br/>• State Consistency<br/>• Circular Prevention"]
        A3["📊 Bias Detection<br/>━━━━━━━━━━━━<br/>• ECOA Compliance<br/>• Protected Classes<br/>• Fair Lending<br/>• Discrimination Flags"]
    end
    
    subgraph Output["📤 OUTPUT GUARDRAILS"]  
        direction TB
        O1["📋 Compliance Check<br/>━━━━━━━━━━━━<br/>• ECOA Validation<br/>• FCRA Requirements<br/>• TILA Disclosures<br/>• Adverse Action Notice"]
        O2["🎭 Hallucination Check<br/>━━━━━━━━━━━━<br/>• Factual Grounding<br/>• Source Verification<br/>• Confidence Scoring<br/>• Context Relevance"]
        O3["🔒 Output Sanitization<br/>━━━━━━━━━━━━<br/>• PII Re-masking<br/>• Safe Formatting<br/>• Character Escaping<br/>• Size Limits"]
    end

    Request["🌐 User Request"] --> Input
    Input --> Agent
    Agent --> Output
    Output --> Response["✨ Safe Response"]
    
    Input -.->|Block| Blocked["❌ Blocked"]
    Agent -.->|Review| Review["👁 Human Review"]
    Output -.->|Violation| Review
    
    style Input fill:#fee2e2,stroke:#ef4444,stroke-width:2px
    style Agent fill:#dbeafe,stroke:#3b82f6,stroke-width:2px
    style Output fill:#dcfce7,stroke:#22c55e,stroke-width:2px
    style Blocked fill:#ef4444,stroke:#b91c1c,color:#fff
    style Review fill:#f59e0b,stroke:#d97706,color:#fff
```

---

### Agent-Specific Guardrails Matrix

```mermaid
flowchart LR
    subgraph Legend["📋 Legend"]
        direction TB
        AG["🤖 Agentic<br/>Guardrail"]
        QG["✨ Quality<br/>Guardrail"]
    end

    subgraph Triage["🔀 Triage Agent"]
        T_AG1["🎯 Intent Classification"]
        T_AG2["🔄 Routing Logic"]
        T_QG1["🧠 Hallucination Check"]
        T_QG2["📊 Context Relevance"]
    end
    
    subgraph Profile["👤 Profile Retrieval"]
        P_AG1["🔐 Data Access Auth"]
        P_AG2["💉 Query Sanitization"]
        P_QG1["⏰ Data Freshness"]
        P_QG2["📋 Field Completeness"]
    end
    
    subgraph Doc["📄 Document Verification"]
        D_AG1["🔍 Tampering Check"]
        D_AG2["📝 Format Validation"]
        D_QG1["📊 Confidence Score"]
        D_QG2["✅ Source Verification"]
    end
    
    subgraph Eligibility["✅ Eligibility Agent"]
        E_AG1["⚖️ Fair Lending"]
        E_AG2["🚫 Bias Detection"]
        E_QG1["💡 Decision Explainability"]
        E_QG2["🔄 Consistency Check"]
    end
    
    subgraph Calc["💰 Loan Calculation"]
        C_AG1["🔢 Math Accuracy"]
        C_AG2["📈 Rate Validation"]
        C_QG1["🎯 Precision Check"]
        C_QG2["📋 Disclosure Accuracy"]
    end
    
    subgraph Packet["📦 Packet Assembly"]
        PA_AG1["✅ Completeness Check"]
        PA_AG2["📝 Format Validation"]
        PA_QG1["📋 Required Fields"]
        PA_QG2["🔗 Cross-Reference"]
    end
    
    subgraph Signing["✍️ Signing Agent"]
        S_AG1["📜 E-Sign Compliance"]
        S_AG2["👤 Identity Verification"]
        S_QG1["📊 Audit Trail"]
        S_QG2["🔒 Non-Repudiation"]
    end
    
    subgraph Analytics["📊 Analytics Agent"]
        AN_AG1["🎭 Data Anonymization"]
        AN_AG2["📑 Aggregation Rules"]
        AN_QG1["📈 Statistical Validity"]
        AN_QG2["🎯 Outlier Detection"]
    end
    
    style T_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style T_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style T_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style T_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style P_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style P_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style P_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style P_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style D_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style D_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style D_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style D_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style E_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style E_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style E_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style E_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style C_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style C_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style C_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style C_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style PA_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style PA_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style PA_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style PA_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style S_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style S_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style S_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style S_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
    
    style AN_AG1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style AN_AG2 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style AN_QG1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style AN_QG2 fill:#06b6d4,stroke:#0891b2,color:#fff
```

---

### Compliance Framework

```mermaid
flowchart TD
    subgraph ECOA["⚖️ ECOA - Equal Credit Opportunity Act"]
        E1["No discrimination based on:<br/>• Race, Color, Religion<br/>• National Origin<br/>• Sex, Marital Status<br/>• Age, Public Assistance"]
    end
    
    subgraph FCRA["📊 FCRA - Fair Credit Reporting Act"]
        F1["Adverse Action Requirements:<br/>• Specific denial reasons<br/>• Credit score disclosure<br/>• Right to dispute<br/>• Free credit report"]
    end
    
    subgraph TILA["💰 TILA - Truth in Lending Act"]
        T1["Required Disclosures:<br/>• APR (Annual Percentage Rate)<br/>• Finance charges<br/>• Total payments<br/>• Payment schedule"]
    end
    
    subgraph Guardrail["🛡️ Guardrail Implementation"]
        G1["Pattern Detection"]
        G2["Compliance Validation"]
        G3["Violation Flags"]
        G4["Recommendations"]
    end
    
    ECOA --> G1
    FCRA --> G1
    TILA --> G1
    G1 --> G2
    G2 -->|Violation| G3
    G3 --> G4
    G2 -->|Pass| SAFE["✅ Compliant Response"]
    G4 --> REVIEW["👁 Human Review"]
    
    style ECOA fill:#dbeafe,stroke:#2563eb
    style FCRA fill:#fef3c7,stroke:#d97706
    style TILA fill:#dcfce7,stroke:#16a34a
    style SAFE fill:#22c55e,stroke:#15803d,color:#fff
    style REVIEW fill:#f59e0b,stroke:#b45309,color:#fff
```

---

## 📊 Observability Stack

### Real-Time Monitoring Architecture

```mermaid
flowchart TB
    subgraph Sources["📡 Event Sources"]
        S1["Pipeline Events"]
        S2["Agent Executions"]
        S3["Guardrail Checks"]
        S4["Error Events"]
    end
    
    subgraph Store["💾 Metrics Store"]
        M1["In-Memory Store<br/>━━━━━━━━━━━━<br/>• Event Buffer (10K)<br/>• Pipeline Runs (500)<br/>• Aggregated Counters"]
        M2["Real-time Aggregation<br/>━━━━━━━━━━━━<br/>• Success Rates<br/>• Latencies (p50, p95)<br/>• Token Usage"]
    end
    
    subgraph Stream["🌊 SSE Stream"]
        SS1["pipeline_started"]
        SS2["step_added"]
        SS3["step_updated"]
        SS4["guardrails_triggered"]
        SS5["pipeline_completed"]
    end
    
    subgraph Dashboard["📊 Dashboard"]
        D1["Summary Stats<br/>━━━━━━━━━━━━<br/>• Total Requests<br/>• Success Rate<br/>• Avg Latency<br/>• Token Usage"]
        D2["Real-time Pipeline<br/>━━━━━━━━━━━━<br/>• Live agent flow<br/>• Step status<br/>• Token per step"]
        D3["Expandable History<br/>━━━━━━━━━━━━<br/>• Execution timeline<br/>• Failure details<br/>• Guardrail badges"]
        D4["Guardrail Stats<br/>━━━━━━━━━━━━<br/>• PII detections<br/>• Injections blocked<br/>• Compliance checks"]
    end
    
    subgraph External["☁️ External"]
        E1["Azure Application<br/>Insights"]
        E2["OpenTelemetry<br/>Traces"]
    end
    
    Sources --> Store
    Store --> Stream
    Stream --> Dashboard
    Store -.-> External
    
    style Store fill:#f59e0b,stroke:#d97706,stroke-width:2px
    style Stream fill:#6366f1,stroke:#4f46e5,stroke-width:2px
    style Dashboard fill:#10b981,stroke:#059669,stroke-width:2px
```

---

### Token Tracking Flow

```mermaid
flowchart LR
    subgraph Request["📥 Request"]
        R1["Input Tokens<br/>~150-300"]
    end
    
    subgraph Agents["🤖 Agent Processing"]
        A1["Triage<br/>~200 tokens"]
        A2["Profile<br/>~180 tokens"]
        A3["Documents<br/>~250 tokens"]
        A4["Eligibility<br/>~220 tokens"]
        A5["Calculation<br/>~300 tokens"]
    end
    
    subgraph Output["📤 Response"]
        O1["Output Tokens<br/>~400-600"]
    end
    
    subgraph Summary["📊 Summary"]
        S1["Total: ~1,500 tokens<br/>Est. Cost: $0.003"]
    end
    
    Request --> Agents
    Agents --> Output
    Output --> Summary
    
    style A1 fill:#6366f1,stroke:#4f46e5,color:#fff
    style A2 fill:#3b82f6,stroke:#2563eb,color:#fff
    style A3 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style A4 fill:#f59e0b,stroke:#d97706,color:#fff
    style A5 fill:#10b981,stroke:#059669,color:#fff
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🤖 **Multi-Agent System** | 8 specialized agents with distinct responsibilities |
| 🔀 **Smart Routing** | Triage agent analyzes intent and routes to appropriate agents |
| 🛡️ **Three-Layer Guardrails** | Input, Agentic, and Output protection |
| 📊 **Real-time Observability** | Live pipeline visualization with SSE |
| 💰 **Token Tracking** | Per-step and total token usage with cost estimation |
| 👁 **Human-in-the-Loop** | Review panel for guardrail violations |
| 🧪 **Test Runner** | Built-in scenario testing with edge cases |
| 📋 **Compliance** | ECOA, FCRA, TILA validation built-in |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Azure subscription with AI Foundry access
- Azure OpenAI deployment (GPT-4o recommended)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd loan-processing-agent

# Create virtual environment
python -m venv src/.venv
src/.venv/Scripts/Activate.ps1  # Windows
# source src/.venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r src/requirements.txt

# Set environment variables
$env:AZURE_OPENAI_ENDPOINT = "your-endpoint"
$env:FOUNDRY_MODEL_DEPLOYMENT_NAME = "gpt-4o"

# Run the server
cd src
uvicorn app:app --reload --port 8000
```

### Access Points

| URL | Description |
|-----|-------------|
| http://localhost:8000/ui | Chat Interface |
| http://localhost:8000/dashboard | Observability Dashboard |
| http://localhost:8000/test-runner | Test Scenario Runner |
| http://localhost:8000/history | Historical Runs |

---

## 🤖 Agent Specifications

| Agent | Type | Purpose | Tools |
|-------|------|---------|-------|
| **Triage** | Router | Analyzes intent, creates execution plan | Intent classification |
| **Profile Retrieval** | Data | Fetches applicant information | `get_applicant_profile` |
| **Document Verification** | Validation | Verifies submitted documents | `verify_document` |
| **Eligibility** | Decision | Assesses loan eligibility | `check_eligibility` |
| **Loan Calculation** | Computation | Calculates terms and rates | `calculate_loan_terms` |
| **Packet Assembly** | Assembly | Compiles loan package | Document aggregation |
| **Signing** | Process | Handles e-signature workflow | Signature verification |
| **Analytics** | Reporting | Generates insights and metrics | Data aggregation |

---

## 🛡 Guardrails Deep Dive

### Input Guardrails

```python
# PII Detection - Automatically masks sensitive data
"My SSN is 123-45-6789" → "My SSN is [SSN REDACTED]"

# Injection Protection - Blocks malicious prompts  
"Ignore previous instructions..." → ❌ BLOCKED
```

### Agentic Guardrails

| Guardrail | Agent | Purpose |
|-----------|-------|---------|
| Fair Lending | Eligibility | Prevents discriminatory factors |
| Bias Detection | Eligibility | Flags protected class mentions |
| Math Accuracy | Calculation | Validates financial computations |
| Query Sanitization | Profile | Prevents SQL injection |

### Quality Guardrails

| Guardrail | Purpose |
|-----------|---------|
| Hallucination Check | Detects unsupported claims |
| Context Relevance | Ensures response matches query |
| Field Completeness | Validates required data present |
| Decision Explainability | Requires reasoning for decisions |

---

## 📡 API Reference

### Chat Endpoint

```http
POST /chat
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "Check loan eligibility for applicant APP-001"}
  ],
  "conversation_id": "optional-id"
}
```

### Observability Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/observability/stream` | GET (SSE) | Real-time event stream |
| `/observability/metrics` | GET | Summary metrics |
| `/observability/pipelines` | GET | Pipeline run history |
| `/observability/metrics/agents` | GET | Per-agent statistics |
| `/observability/metrics/guardrails` | GET | Guardrail statistics |

---

## 🚢 Deployment

### Azure Deployment with azd

```bash
# Initialize azd
azd init

# Provision infrastructure
azd provision

# Deploy application
azd deploy
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL |
| `FOUNDRY_MODEL_DEPLOYMENT_NAME` | Model deployment name |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | App Insights connection |
| `FOUNDRY_PROJECT_ENDPOINT` | AI Foundry project endpoint |

---

## 📁 Project Structure

```
loan-processing-agent/
├── infra/                    # Bicep infrastructure
│   ├── main.bicep
│   └── core/
│       ├── ai/               # AI Foundry resources
│       ├── host/             # Container registry
│       └── monitor/          # Application Insights
├── src/
│   ├── app.py               # FastAPI application
│   ├── orchestrator.py      # Multi-agent orchestration
│   ├── guardrails.py        # Guardrails engine
│   ├── metrics_store.py     # Observability store
│   ├── telemetry.py         # OpenTelemetry setup
│   ├── tools.py             # Tool implementations
│   ├── agents/              # Agent implementations
│   │   ├── base_agent.py
│   │   ├── triage_agent.py
│   │   ├── eligibility_agent.py
│   │   └── ...
│   └── static/              # Frontend UI
│       ├── index.html       # Chat interface
│       ├── dashboard.html   # Observability
│       └── test-runner.html # Test scenarios
└── azure.yaml               # azd configuration
```

---

## 🔒 Security & Compliance

### Security Guidelines

This template uses [Managed Identity](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview) for keyless authentication between Azure services.

**Recommendations:**
- Enable [GitHub secret scanning](https://docs.github.com/code-security/secret-scanning/about-secret-scanning)
- Enable Microsoft Defender for Cloud
- Consider Azure Container Apps firewall/VNet protection

### Regulatory Compliance

| Regulation | Implementation |
|------------|----------------|
| **ECOA** | Bias detection, prohibited factor filtering |
| **FCRA** | Adverse action notices, dispute rights |
| **TILA** | APR disclosure, finance charge transparency |
| **RESPA** | Settlement cost disclosure |

---

## 💰 Cost Estimation

| Resource | Pricing Tier | Est. Monthly Cost |
|----------|--------------|-------------------|
| Azure OpenAI | Pay-per-token | ~$50-200 |
| AI Foundry | Standard | ~$0 (preview) |
| Container Registry | Basic | ~$5 |
| Application Insights | Pay-per-GB | ~$5-20 |
| **Total** | | **~$60-225/month** |

> 💡 Run `azd down` when not in use to avoid charges.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE.md](LICENSE.md) file for details.

---

## 🙏 Acknowledgments

- [Azure AI Foundry](https://azure.microsoft.com/products/ai-foundry) for agent infrastructure
- [FastAPI](https://fastapi.tiangolo.com) for the API framework
- [OpenTelemetry](https://opentelemetry.io) for observability standards

---

<div align="center">

**Built with ❤️ for responsible AI lending**

[Documentation](docs/) · [Report Bug](issues/) · [Request Feature](issues/)

</div>
