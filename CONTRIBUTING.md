# Contributing to CogniRule Accelerator

Thank you for your interest in contributing to CogniRule! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

### Prerequisites
- Python 3.11 or higher
- Docker and docker-compose (for integration testing)
- Git

### Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/your-username/cognirule.git
   cd cognirule
   ```

2. **Set Up Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

3. **Install Pre-commit Hooks** (optional but recommended)
   ```bash
   pip install pre-commit
   pre-commit install
   ```

## 🧪 Running Tests

### Unit Tests
```bash
pytest tests/unit/ -v
```

### Integration Tests
```bash
# Start services first
docker-compose up -d

# Run tests
pytest tests/integration/ -v
```

### Coverage
```bash
pytest --cov=cognirule --cov-report=html
open htmlcov/index.html
```

## 📝 Code Standards

### Python Style
We follow PEP 8 with some modifications:
- Line length: 100 characters (not 79)
- Use type hints for all function signatures
- Use docstrings for all public functions

### Formatting
```bash
# Format code
black src/

# Sort imports
isort src/

# Lint
flake8 src/
pylint src/
```

### Type Checking
```bash
mypy src/
```

## 🏗️ Project Structure

When adding new code, follow this structure:
```
src/cognirule/
├── models/           # Pydantic data models only
├── prompts/          # LLM prompt templates
├── [component]/      # Business logic for component
├── api/              # API endpoints
└── utils/            # Shared utilities
```

## 📋 Pull Request Process

### Before Submitting

1. **Create a Feature Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Write Tests**
   - Add unit tests for new functionality
   - Ensure test coverage >= 80%
   - All tests must pass

3. **Update Documentation**
   - Update README.md if adding user-facing features
   - Add docstrings to all new functions
   - Update CHANGELOG.md

4. **Run Quality Checks**
   ```bash
   # Format
   black src/ tests/
   isort src/ tests/
   
   # Tests
   pytest
   
   # Type check
   mypy src/
   ```

### Submitting

1. **Commit Changes**
   ```bash
   git add .
   git commit -m "feat: Add feature description"
   ```
   
   Use conventional commits:
   - `feat:` New feature
   - `fix:` Bug fix
   - `docs:` Documentation only
   - `test:` Adding tests
   - `refactor:` Code refactoring
   - `perf:` Performance improvement

2. **Push and Create PR**
   ```bash
   git push origin feature/your-feature-name
   ```
   
   Then create a Pull Request on GitHub

3. **PR Description**
   - Describe what the PR does
   - Link related issues
   - Include screenshots for UI changes
   - List any breaking changes

## 🐛 Bug Reports

### Before Filing
- Search existing issues
- Try to reproduce with latest version
- Collect environment details

### Include in Report
- **Description**: Clear description of the bug
- **Steps to Reproduce**: Numbered steps
- **Expected Behavior**: What should happen
- **Actual Behavior**: What actually happens
- **Environment**: 
  - Python version
  - Operating system
  - Docker version (if applicable)
- **Logs**: Relevant error messages

## 💡 Feature Requests

We welcome feature requests! Please include:
- **Use Case**: Why is this needed?
- **Proposed Solution**: How might it work?
- **Alternatives**: Other approaches considered
- **Additional Context**: Screenshots, mockups, etc.

## 🔍 Code Review Process

### What We Look For
- **Correctness**: Does it work as intended?
- **Tests**: Are there adequate tests?
- **Documentation**: Is it well-documented?
- **Style**: Does it follow our standards?
- **Performance**: Any performance implications?
- **Security**: Any security concerns?

### Response Time
- Initial response: Within 2 business days
- Full review: Within 1 week
- Updates requested: Please respond within 2 weeks

## 🎯 Areas for Contribution

### High Priority
- [ ] Integration tests for API endpoints
- [ ] Additional prompt templates
- [ ] Performance optimizations
- [ ] Documentation improvements

### Good First Issues
- [ ] Add more example scripts
- [ ] Improve error messages
- [ ] Add CLI commands
- [ ] Write tutorials

### Advanced
- [ ] Azure OpenAI integration
- [ ] Advanced conflict detection
- [ ] LLM response caching with Redis
- [ ] Kubernetes manifests

## 📚 Resources

- [Python Style Guide (PEP 8)](https://pep8.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Pytest Documentation](https://docs.pytest.org/)

## 🤝 Community

- **Questions**: Open a GitHub Discussion
- **Bugs**: File an Issue
- **Security**: Email security@cognirule.com

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to CogniRule! 🚀
