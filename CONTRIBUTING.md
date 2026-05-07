# Contributing to NiftySense AI

Thank you for your interest in contributing! This guide will help you get started.

## 🏗 Development Setup

1. **Fork & Clone**
   ```bash
   git clone https://github.com/ravi1947/niftysense-ai.git
   cd niftysense-ai
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Verify setup**
   ```bash
   python -m src.agents.agentic_demo
   ```

## 📝 Code Style

- **Python**: Follow PEP 8. Use type hints where possible.
- **JavaScript**: Use camelCase for variables/functions, PascalCase for classes.
- **Docstrings**: All public functions must have docstrings explaining purpose, args, and return values.
- **Comments**: Explain *why*, not *what*. The code should be self-documenting.

## 🔀 Branch Strategy

| Branch | Purpose |
|--------|---------|
| `main` | Stable release |
| `develop` | Integration branch |
| `feature/*` | New features |
| `fix/*` | Bug fixes |
| `docs/*` | Documentation updates |

## 🧪 Testing

Before submitting a PR, ensure:

```bash
# Run tests
python -m pytest src/agents/test_agentic_features.py -v

# Run agentic demo
python -m src.agents.agentic_demo

# Start the app and verify UI
streamlit run dashboard/app.py
```

## 📦 Adding Dependencies

If your feature requires a new library:

1. Add it to `requirements.txt` with a minimum version constraint (e.g., `library>=1.0.0`)
2. Document why the dependency is needed in your PR description
3. Ensure the app still works without the dependency if possible (graceful degradation)

## 🏛 Architecture Guidelines

- **Agents**: New agents should extend `BaseAgent` from `src/agents/base_agent.py`
- **Analysis**: New analyzers go in `src/analysis/` and should return structured dicts
- **Data Sources**: New data fetchers go in `src/data/` with caching support
- **Dashboard**: New UI components go in `dashboard/components/`
- **API**: New endpoints go in `src/api/routers/` as FastAPI routers

## 🐛 Reporting Issues

Please include:
- Python version (`python3 --version`)
- OS and version
- Steps to reproduce
- Expected vs actual behavior
- Error logs (if applicable)

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.
