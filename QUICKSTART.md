# CogniRule Accelerator - Quick Reference

## 🚀 Installation

### Using Docker (Recommended)
```bash
# 1. Configure environment
cp .env.example .env
# Edit .env and add: OPENAI_API_KEY=sk-your-api-key

# 2. Start services
docker-compose up -d

# 3. Verify
curl http://localhost:8000/health
```

### Local Development
```bash
# 1. Setup Python environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 3. Configure
cp .env.example .env
# Edit .env

# 4. Run
uvicorn cognirule.api.api_endpoints:app --reload
```

## 🧪 Testing

```bash
# Quick verification
python examples/quick_start.py

# Full demonstration
python examples/demo_pipeline.py

# Run all tests
pytest

# Run with coverage
pytest --cov=cognirule --cov-report=html

# Run specific tests
pytest tests/unit/test_rule_models.py -v
```

## 📡 API Usage

### Health Check
```bash
curl http://localhost:8000/health
```

### Upload Document
```bash
curl -X POST "http://localhost:8000/api/v1/documents/ingest" \
  -F "file=@guide.pdf" \
  -F "source=Underwriting Dept" \
  -F "line_of_business=Commercial Auto"
```

### Search Rules
```bash
curl "http://localhost:8000/api/v1/rules/search?min_confidence=0.90"
```

### Get Specific Rule
```bash
curl "http://localhost:8000/api/v1/rules/R_CA_001"
```

## 🔧 Configuration

### Key Environment Variables
```bash
# Required
OPENAI_API_KEY=sk-your-key

# Optional (with defaults)
CONFIDENCE_THRESHOLD=0.85
DATABASE_URL=postgresql://...
LOG_LEVEL=INFO
```

### Confidence Threshold Tuning
- `0.90`: Strict (more reviews, higher quality)
- `0.85`: **Default** (balanced)
- `0.80`: Lenient (fewer reviews, faster)

## 📊 GRCS Formula

```
GRCS = (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)
```

- **S_Logic**: Operator & Boolean accuracy (40%)
- **S_Syntax**: Value extraction accuracy (40%)
- **S_Trace**: Source text clarity (20%)

Rules with GRCS < 0.85 → HITL Review Queue

## 🐳 Docker Commands

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f cognirule-api

# Stop services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build

# Access database
docker-compose exec postgres psql -U cognirule
```

## 📂 Project Structure

```
src/cognirule/
├── models/         # Pydantic data models
├── prompts/        # LLM prompt templates
├── ingestion/      # Component A
├── segmentation/   # Component B
├── preprocessing/  # Component C
├── engine/         # Component D (CRE)
├── validation/     # Component E
├── storage/        # Component F
└── api/            # FastAPI endpoints
```

## 🛠️ Development

### Code Formatting
```bash
black src/
```

### Linting
```bash
flake8 src/
```

### Type Checking
```bash
mypy src/
```

## 🔗 Useful URLs

- **API Docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health
- **pgAdmin**: http://localhost:5050 (admin@cognirule.local / admin)
- **Full README**: [README.md](./README.md)

## 📞 Troubleshooting

### "OpenAI API key not found"
→ Add `OPENAI_API_KEY` to `.env`

### "Tesseract not found"
→ Windows: Set `TESSERACT_PATH` in `.env`
→ Linux: `sudo apt-get install tesseract-ocr`

### "Database connection failed"
→ Check `docker-compose ps` for postgres status

### "Import errors"
→ Add to `.env`: `PYTHONPATH=/app/src`
