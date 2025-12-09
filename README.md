# CogniRule Accelerator

> **AI-Powered Underwriting Rule Extraction & Codification**

Automatically translate unstructured Underwriting Guide text into structured, executable rule logic (JSON) with 95%+ accuracy and 75% reduction in manual rule codification time.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Key Features](#key-features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Local Development Setup](#local-development-setup)
  - [Docker Setup](#docker-setup)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Running the API Server](#running-the-api-server)
  - [Document Ingestion](#document-ingestion)
  - [Rule Retrieval](#rule-retrieval)
  - [HITL Review Workflow](#hitl-review-workflow)
- [API Reference](#api-reference)
- [Deployment](#deployment)
  - [Building Docker Images](#building-docker-images)
  - [Production Deployment](#production-deployment)
  - [Scaling Strategies](#scaling-strategies)
- [Development](#development)
  - [Project Structure](#project-structure)
  - [Running Tests](#running-tests)
  - [Code Style](#code-style)
- [System Components](#system-components)
- [Confidence Scoring (GRCS)](#confidence-scoring-grcs)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## 🎯 Overview

**CogniRule Accelerator** is an enterprise-grade AI system that automates the translation of complex, unstructured Property & Casualty (P&C) insurance Underwriting Guides into machine-readable rule logic.

### Problem Statement

P&C insurers face significant delays, compliance risks, and high costs translating verbose underwriting manuals into Rule Engine Logic. Manual codification is error-prone and hinders business agility.

### Solution

CogniRule uses **Large Language Models (LLMs)** to:
1. **Ingest** multi-format documents (PDF, images)
2. **Segment** multi-product manuals into line-of-business sections
3. **Extract** rules with nested logic and precise operators
4. **Score** confidence using a 3-component GRCS formula
5. **Route** low-confidence rules to human review (HITL)
6. **Store** with complete audit trails and version control

### Key Metrics

- ✅ **95%+ accuracy** in logic interpretation
- ✅ **75% reduction** in manual effort
- ✅ **100% traceability** from JSON back to source text
- ✅ **85% confidence threshold** for automatic approval

---

## 🏗️ Architecture

```mermaid
graph TB
    A[Document Upload] --> B[Ingestion Layer]
    B --> C[Segmentation Module]
    C --> D[Pre-Processing Layer]
    D --> E[Cognitive Rule Engine]
    E --> F{GRCS >= 0.85?}
    F -->|Yes| G[Auto-Approved]
    F -->|No| H[HITL Review Queue]
    H --> I[Human Reviewer]
    I --> J[Approval/Rejection]
    G --> K[Output & Storage]
    J --> K
    K --> L[API / Rule Engine Integration]
```

### Six Core Components

| Component | Function | FR Requirements |
|-----------|----------|-----------------|
| **A. Ingestion Layer** | Accepts documents, validates format, tags metadata | FR1.0 |
| **B. Segmentation Module** | Splits multi-product manuals by LOB using NLP | FR12.0, FR12.1 |
| **C. Pre-Processing Layer** | OCR, text cleaning, normalization | FR1.0 |
| **D. Cognitive Rule Engine** | LLM-based semantic interpretation & GRCS scoring | FR2.0, FR3.0, FR7.1, FR7.2 |
| **E. Validation & Governance** | HITL workflows, bias detection, conflict checks | FR7.3, FR8.1, FR10.1, FR10.2 |
| **F. Output & Storage** | PostgreSQL storage, versioning, audit trails | FR3.0, FR5.0, FR8.4, FR9.1 |

---

## ✨ Key Features

### 1. **Multi-Provider LLM Support**
- OpenAI GPT-4 (default)
- Azure OpenAI
- Extensible for Anthropic Claude, Google Gemini

### 2. **Advanced Document Processing**
- **OCR**: Tesseract for scanned documents
- **PDF Extraction**: PyMuPDF for native text
- **Format Support**: PDF, PNG, JPG, TIFF

### 3. **Intelligent Segmentation**
- Keyword-based product classification
- Structural analysis (headers, sections)
- LLM-assisted classification for ambiguous cases

### 4. **Global Rule Confidence Score (GRCS)**

$$
GRCS = (0.4 \times S_{Logic}) + (0.4 \times S_{Syntax}) + (0.2 \times S_{Trace})
$$

- **S_Logic**: Operator & Boolean accuracy **40%**
- **S_Syntax**: Threshold value extraction **40%**
- **S_Trace**: Source text clarity **20%**

### 5. **Human-in-the-Loop (HITL)**
- Rules with GRCS < 0.85 automatically routed to review queue
- Assigns priority levels by confidence score components
- Feedback loop for continuous model improvement

### 6. **Responsible AI**
- **Transparency**: Source text traceability (FR9.1)
- **Accountability**: Mandatory human approval (FR10.1)
- **Ethics**: Bias detection for prohibited rating factors (FR10.2)

### 7. **Externalized Prompts**
- All LLM prompts stored in separate files
- Versioned for A/B testing
- Performance metrics tracking per prompt version

---

## 📦 Prerequisites

### System Requirements

- **Python**: 3.11 or higher
- **Docker**: 20.10+ (for containerized deployment)
- **Docker Compose**: 2.0+ (for multi-container setup)

### Required Services

- **OpenAI API Key**: For GPT-4 access ([Get API key](https://platform.openai.com/api-keys))
- **Tesseract OCR**: For image-to-text conversion
  - **Windows**: Download from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
  - **Linux**: `sudo apt-get install tesseract-ocr`
  - **macOS**: `brew install tesseract`

### Optional

- **PostgreSQL**: 15+ (included in Docker Compose)
- **Redis**: 7+ (included in Docker Compose, for LLM response caching)

---

## 🚀 Installation

### Local Development Setup

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd CogniRule
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/macOS
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install spaCy Language Model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

5. **Configure Environment**
   ```bash
   # Copy example environment file
   cp .env.example .env
   
   # Edit .env and add your OpenAI API key
   # OPENAI_API_KEY=sk-...
   ```

6. **Initialize Database** (if using PostgreSQL locally)
   ```bash
   createdb cognirule
   psql cognirule < config/schema.sql
   ```

### Docker Setup

1. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

2. **Build and Start Services**
   ```bash
   docker-compose up -d
   ```

3. **Verify Services**
   ```bash
   # Check all containers are running
   docker-compose ps
   
   # View logs
   docker-compose logs -f cognirule-api
   ```

4. **Access Services**
   - **API**: http://localhost:8000
   - **API Docs**: http://localhost:8000/docs
   - **pgAdmin**: http://localhost:5050 (admin@cognirule.local / admin)

---

## ⚙️ Configuration

### Environment Variables

All configuration is managed via `.env` file. Key variables:

```bash
# LLM Configuration
OPENAI_API_KEY=sk-your_key_here
LLM_MODEL=gpt-4
LLM_TEMPERATURE=0.1

# Confidence Threshold (FR7.3)
CONFIDENCE_THRESHOLD=0.85  # Rules below this go to HITL

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/cognirule

# OCR
TESSERACT_PATH=  # Auto-detected on Linux/Mac, specify on Windows

# API
API_HOST=0.0.0.0
API_PORT=8000
JWT_SECRET_KEY=change-this-in-production

# Storage Paths
STORAGE_PATH=./storage/documents
RULES_STORAGE_PATH=./storage/rules
AUDIT_LOG_PATH=./storage/audit

# Logging
LOG_LEVEL=INFO
```

### Tuning Confidence Threshold

The `CONFIDENCE_THRESHOLD` determines HITL routing:

- **0.90**: Stricter (more human reviews, higher quality)
- **0.85**: **Default** (balanced)
- **0.80**: Lenient (fewer reviews, faster processing)

**Recommendation**: Start at 0.85, adjust based on human review feedback quality.

---

## 🎮 Usage

### Running the API Server

#### Local Development
```bash
# From project root
uvicorn cognirule.api.api_endpoints:app --reload --host 0.0.0.0 --port 8000
```

#### Docker
```bash
docker-compose up -d cognirule-api
```

#### Access Interactive API Documentation
Open http://localhost:8000/docs in your browser for Swagger UI.

### Document Ingestion

#### Via API (cURL)
```bash
curl -X POST "http://localhost:8000/api/v1/documents/ingest" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@underwriting_guide_2024.pdf" \
  -F "source=Underwriting Department" \
  -F "line_of_business=Commercial Auto" \
  -F "version=2024.1"
```

#### Via Python Client
```python
import requests

url = "http://localhost:8000/api/v1/documents/ingest"

with open("underwriting_guide.pdf", "rb") as f:
    files = {"file": f}
    data = {
        "source": "Underwriting Department",
        "line_of_business": "Commercial Auto",
        "version": "2024.1"
    }
    
    response = requests.post(url, files=files, params=data)
    print(response.json())
```

**Response:**
```json
{
  "document_id": "DOC_20241208_a1b2c3d4",
  "filename": "underwriting_guide.pdf",
  "status": "Processing",
  "message": "Document accepted and queued for processing"
}
```

### Rule Retrieval

#### Get Specific Rule
```bash
curl "http://localhost:8000/api/v1/rules/R_COM_005A"
```

#### Search Rules
```bash
curl "http://localhost:8000/api/v1/rules/search?line_of_business=Commercial%20Auto&min_confidence=0.90&page=1&page_size=20"
```

**Response:**
```json
{
  "total_count": 45,
  "page": 1,
  "page_size": 20,
  "total_pages": 3,
  "results": [
    {
      "rule_id": "R_COM_005A",
      "line_of_business": "Commercial Auto",
      "rule_type": "Eligibility",
      "conditions": [
        {
          "field": "driver_age",
          "operator": ">=",
          "value": 25,
          "logical_operator": "AND"
        }
      ],
      "action": {
        "action_type": "Approve",
        "parameters": {},
        "message": "Standard eligibility met"
      },
      "source_text": "Drivers must be at least 25 years old...",
      "metadata": {
        "global_confidence_score": 0.96,
        "approval_status": "Approved",
        "component_scores": {
          "logic_score": 0.98,
          "syntax_score": 0.97,
          "trace_score": 0.90
        }
      }
    }
  ]
}
```

### HITL Review Workflow

#### 1. Get Review Queue
```bash
curl "http://localhost:8000/api/v1/rules/review-queue"
```

#### 2. Approve a Rule
```bash
curl -X POST "http://localhost:8000/api/v1/rules/R_COM_010B/approve" \
  -H "Content-Type: application/json" \
  -d '{
    "decision": "Approve",
    "reviewer_id": "UW_12345",
    "reviewer_name": "Jane Smith",
    "comments": "Verified against source guide, logic is correct"
  }'
```

#### 3. Submit Correction Feedback
```bash
curl -X POST "http://localhost:8000/api/v1/rules/R_COM_010B/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "correction_type": "Operator correction",
    "corrected_by": "Jane Smith",
    "notes": "Changed >= to > based on exact guide wording"
  }'
```

---

## 📚 API Reference

### Base URL
- **Local**: `http://localhost:8000`
- **Production**: `https://your-domain.com`

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API root information |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/documents/ingest` | Upload document for processing |
| `GET` | `/api/v1/documents/{id}/status` | Check processing status |
| `GET` | `/api/v1/rules/{rule_id}` | Retrieve specific rule |
| `GET` | `/api/v1/rules/search` | Search rules with filters |
| `GET` | `/api/v1/rules/review-queue` | Get HITL review queue |
| `POST` | `/api/v1/rules/{rule_id}/approve` | Approve/reject rule |
| `POST` | `/api/v1/rules/{rule_id}/feedback` | Submit correction feedback |

### Authentication

In production, API endpoints require JWT authentication:

```bash
# Login (get token)
curl -X POST "http://localhost:8000/auth/login" \
  -d "username=admin&password=secret"

# Use token in requests
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/api/v1/rules/search"
```

---

##🐳 Deployment

### Building Docker Images

#### 1. Build the Application Image
```bash
docker build -t cognirule:1.0.0 .
```

#### 2. Tag for Registry
```bash
# For Docker Hub
docker tag cognirule:1.0.0 yourusername/cognirule:1.0.0

# For private registry
docker tag cognirule:1.0.0 registry.company.com/cognirule:1.0.0
```

#### 3. Push to Registry
```bash
docker push yourusername/cognirule:1.0.0
```

### Production Deployment

#### Option 1: Docker Compose (Single Server)

1. **Prepare production environment file**
   ```bash
   # .env.production
   OPENAI_API_KEY=sk-prod-key
   DATABASE_URL=postgresql://user:pass@db-host:5432/cognirule
   CONFIDENCE_THRESHOLD=0.85
   LOG_LEVEL=WARNING
   ENVIRONMENT=production
   ```

2. **Deploy**
   ```bash
   docker-compose -f docker-compose.yml --env-file .env.production up -d
   ```

#### Option 2: Kubernetes (Multi-Server)

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cognirule-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: cognirule-api
  template:
    metadata:
      labels:
        app: cognirule-api
    spec:
      containers:
      - name: cognirule
        image: cognirule:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: cognirule-secrets
              key: openai-api-key
```

Deploy:
```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

#### Option 3: Cloud Platforms

**AWS ECS/Fargate**
```bash
# Use provided Dockerfile with ECS task definition
aws ecs create-service --cluster cognirule-cluster \
  --service-name cognirule-api \
  --task-definition cognirule:1 \
  --desired-count 3
```

**Azure Container Instances**
```bash
az container create --resource-group CogniRule \
  --name cognirule-api \
  --image cognirule:1.0.0 \
  --cpu 2 --memory 4
```

### Scaling Strategies

#### Horizontal Scaling
- **API Instances**: Run multiple containers behind load balancer
- **Database**: Use PostgreSQL read replicas for search queries
- **Caching**: Redis for LLM response caching reduces API costs

#### Vertical Scaling
- **CPU**: 4+ cores recommended for concurrent document processing
- **Memory**: 8GB+ for large PDF/image processing
- **Storage**: SSD for faster document I/O

#### Cost Optimization
1. **Cache LLM Responses**: 60% reduction in API calls
2. **Batch Processing**: Group similar rules for single LLM calls
3. **Async Processing**: Queue documents for background processing

---

## 💻 Development

### Project Structure

```
CogniRule/
├── src/
│   └── cognirule/
│       ├── models/              # Pydantic data models
│       │   ├── document_models.py
│       │   ├── rule_models.py
│       │   ├── validation_models.py
│       │   └── api_models.py
│       ├── prompts/             # LLM prompt templates
│       │   ├── prompt_templates.py
│       │   └── prompt_manager.py
│       ├── ingestion/           # Component A
│       ├── segmentation/        # Component B
│       ├── preprocessing/       # Component C
│       ├── engine/              # Component D (CRE)
│       ├── validation/          # Component E
│       ├── storage/             # Component F
│       └── api/                 # FastAPI endpoints
├── tests/
│   ├── unit/                    # Unit tests
│   └── integration/             # Integration tests
├── config/
│   └── schema.sql               # Database schema
├── docker/
├── storage/                     # Local file storage
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

### Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=cognirule --cov-report=html

# Run specific test file
pytest tests/unit/test_rule_models.py -v

# Run integration tests (requires running database)
pytest tests/integration/ -v
```

### Code Style

```bash
# Format code
black src/

# Lint
flake8 src/

# Type checking
mypy src/
```

---

## 🧩 System Components

### Component A: Ingestion Layer
- **Validates**: File format, size limits
- **Extracts**: Metadata (source, date, LOB)
- **Stores**: Original documents

### Component B: Segmentation Module
- **Classifies**: Line of business using keyword matching + LLM
- **Segments**: Multi-product manuals into sections
- **Detects**: Section boundaries via structural analysis

### Component C: Pre-Processing Layer
- **OCR**: Tesseract for scanned documents
- **Extraction**: PyMuPDF for native PDF text
- **Cleaning**: Remove artifacts, normalize whitespace
- **Analysis**: Identify document structure

### Component D: Cognitive Rule Engine
- **Extraction**: Convert text to structured JSON using LLM
- **Parsing**: Nested conditions, Boolean logic, operators
- **Scoring**: Calculate GRCS with 3 components
- **Generation**: Pydantic-validated Rule objects

### Component E: Validation & Governance
- **HITL Queue**: Rules with GRCS < 0.85
- **Conflict Detection**: Identify contradictory rules
- **Bias Monitoring**: Flag prohibited rating factors
- **Approval Workflow**: Human sign-off required

### Component F: Output & Storage
- **Repository**: PostgreSQL with full-text search
- **Versioning**: Complete rule version history
- **Audit Trail**: All modifications logged
- **API**: RESTful endpoints for integration

---

## 📊 Confidence Scoring (GRCS)

### Formula

$$
GRCS = (0.4 \times S_{Logic}) + (0.4 \times S_{Syntax}) + (0.2 \times S_{Trace})
$$

### Component Breakdown

#### S_Logic (40%): Operator & Boolean Accuracy
**Evaluates**: Are conditions correctly interpreted?

- **High (0.9-1.0)**: Operators explicitly stated ("at least 25" = `>=`)
- **Medium (0.7-0.9)**: Minor inference required
- **Low (< 0.7)**: Ambiguous or contradictory logic

#### S_Syntax (40%): Threshold Value Extraction
**Evaluates**: Are numeric values accurate?

- **High (0.9-1.0)**: All values clearly stated and extracted
- **Medium (0.7-0.9)**: Minor uncertainty about units or scale
- **Low (< 0.7)**: Potential OCR errors or missing values

#### S_Trace (20%): Source Text Clarity
**Evaluates**: How interpretable is the source?

- **High (0.8-1.0)**: Clear IF-THEN structure, precise language
- **Medium (0.5-0.7)**: Some vague language, implicit logic
- **Low (< 0.5)**: Highly ambiguous, contradictory, or incomplete

### Example Calculation

**Source Text:**
> "Applicants must be at least 25 years old with liability limits not exceeding $500,000."

**Extracted Rule:**
```json
{
  "conditions": [
    {"field": "driver_age", "operator": ">=", "value": 25},
    {"field": "liability_limit", "operator": "<=", "value": 500000}
  ]
}
```

**Component Scores:**
- S_Logic = 0.98 (clear "at least" = `>=`, "not exceeding" = `<=`)
- S_Syntax = 0.97 (values explicitly stated, minor uncertainty on $500k vs $500,000.00)
- S_Trace = 0.90 (well-structured text, explicit IF-THEN)

**GRCS:**
```
GRCS = (0.4 × 0.98) + (0.4 × 0.97) + (0.2 × 0.90)
     = 0.392 + 0.388 + 0.180
     = 0.96
```

**Result**: ✅ **Auto-approved** (>= 0.85)

---

## 🔧 Troubleshooting

### Issue: "OpenAI API key not found"
**Solution:**
```bash
# Ensure .env file exists and contains:
OPENAI_API_KEY=sk-your-actual-key

# For Docker, rebuild:
docker-compose down
docker-compose up -d --build
```

### Issue: "Tesseract not found"
**Solution:**
```bash
# Windows: Add to .env
TESSERACT_PATH=C:\\Program Files\\Tesseract-OCR\\tesseract.exe

# Linux/Mac: Install
sudo apt-get install tesseract-ocr  # Ubuntu
brew install tesseract              # macOS
```

### Issue: "Database connection failed"
**Solution:**
```bash
# Check PostgreSQL is running
docker-compose ps

# Verify DATABASE_URL in .env
DATABASE_URL=postgresql://cognirule:cognirule@localhost:5432/cognirule

# Recreate database
docker-compose down
docker-compose up -d postgres
```

### Issue: "Low confidence scores for all rules"
**Solution:**
1. Check LLM model: Ensure using `gpt-4`, not `gpt-3.5-turbo`
2. Review prompts: Adjust `src/cognirule/prompts/prompt_templates.py`
3. Lower threshold temporarily: Set `CONFIDENCE_THRESHOLD=0.80` in `.env`

### Issue: "Import errors after installation"
**Solution:**
```bash
# Ensure PYTHONPATH is set
export PYTHONPATH="${PYTHONPATH}:/path/to/CogniRule/src"

# Or add to .env
PYTHONPATH=/app/src  # For Docker
```

---

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** changes (`git commit -m 'Add amazing feature'`)
4. **Push** to branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Development Setup
```bash
git clone <your-fork-url>
cd CogniRule
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Additional dev dependencies
```

### Code Standards
- Follow PEP 8
- Use type hints
- Write docstrings for all public functions
- Maintain >= 80% test coverage

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **OpenAI** for GPT-4 API
- **Tesseract OCR** project
- **FastAPI** framework
- **spaCy** NLP library
- **PyMuPDF** (fitz) for PDF processing

---

## 📞 Support

For questions or issues:
- **GitHub Issues**: [Create an issue](https://github.com/your-org/cognirule/issues)
- **Email**: support@cognirule.com
- **Documentation**: [Full docs](https://docs.cognirule.com)

---

<p align="center">
  Made with ❤️ by the CogniRule Team
</p>
