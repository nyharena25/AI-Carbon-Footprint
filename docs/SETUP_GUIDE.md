# Quick Setup Guide — Fix Your Installation

## Current Status

Your verification shows:
- ✅ `.env` file exists
- ✅ Configuration module works
- ❌ Dependencies not installed
- ❌ Environment variables not loaded (due to missing dependencies)

## Fix in 3 Steps (5 minutes)

### Step 1: Install Dependencies

```powershell
# Make sure you're in the project directory and venv is activated
pip install -r requirements.txt
```

This will install:
- `python-dotenv` — For loading .env files
- `langchain-openai` — For LangChain integration
- `openai` — For OpenAI/OpenRouter API
- All other required packages

**Expected time:** 2-3 minutes

### Step 2: Configure .env File

Open `.env` file and add your OpenRouter API key:

```bash
# Get your key from: https://openrouter.ai/keys
OPENAI_API_KEY=sk-or-v1-YOUR_KEY_HERE

# OpenRouter base URL (required)
OPENAI_BASE_URL=https://openrouter.ai/api/v1

# Model selection (optional - defaults to gpt-4o-mini)
MODEL_NAME=openai/gpt-4o-mini

# Embedding model (optional)
EMBEDDING_MODEL_NAME=text-embedding-3-small
```

**Don't have an OpenRouter key yet?**
1. Visit https://openrouter.ai/keys
2. Sign up (free)
3. Click "Create Key"
4. Copy the key (starts with `sk-or-v1-`)

### Step 3: Verify Setup

```powershell
python verify_setup.py
```

**Expected output:**
```
✅ PASS: Environment file
✅ PASS: python-dotenv package
✅ PASS: Environment variables
✅ PASS: Configuration module
✅ PASS: Factory module

Result: 5/5 checks passed

🎉 All checks passed! Your setup is ready.
```

---

## Alternative: Use Existing OpenAI Key (No OpenRouter)

If you want to use your existing OpenAI API key without OpenRouter:

**Option 1: Direct OpenAI (No Changes Needed)**

In `.env`:
```bash
# Your existing OpenAI key
OPENAI_API_KEY=sk-proj-...

# Comment out or remove OPENAI_BASE_URL
# OPENAI_BASE_URL=https://openrouter.ai/api/v1

# Use OpenAI models directly
MODEL_NAME=openai/gpt-4o-mini
```

The system will automatically use OpenAI's API directly.

**Option 2: OpenRouter with OpenAI Key**

OpenRouter also accepts OpenAI API keys! Just set:
```bash
OPENAI_API_KEY=sk-proj-YOUR_OPENAI_KEY
OPENAI_BASE_URL=https://openrouter.ai/api/v1
```

This gives you access to multiple models while using your OpenAI credits.

---

## Troubleshooting

### Issue: "pip install fails"

**Solution 1: Upgrade pip**
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Solution 2: Install individually**
```powershell
pip install python-dotenv
pip install langchain-openai
pip install openai
pip install langchain
pip install llama-index
```

### Issue: "ModuleNotFoundError" after installation

**Solution: Restart terminal**
```powershell
# Deactivate and reactivate venv
deactivate
.\venv\Scripts\Activate.ps1

# Verify installation
python -c "import dotenv; print('dotenv OK')"
python -c "import langchain_openai; print('langchain_openai OK')"
```

### Issue: "OPENAI_API_KEY not set" after adding to .env

**Solution: Check .env file format**

Make sure `.env` has no extra spaces or quotes:

```bash
# ✅ Correct
OPENAI_API_KEY=sk-or-v1-abc123

# ❌ Incorrect (has quotes)
OPENAI_API_KEY="sk-or-v1-abc123"

# ❌ Incorrect (has spaces)
OPENAI_API_KEY = sk-or-v1-abc123
```

### Issue: "Rate limit exceeded"

**Solution: Use cheaper model**

In `.env`:
```bash
MODEL_NAME=mistralai/mistral-7b-instruct
```

This model costs $0.06 per 1M tokens (vs $2.50 for gpt-4o).

---

## Quick Commands Reference

```powershell
# Verify setup
python verify_setup.py

# Test configuration
python -c "from src.config.llm_config import select_model, TaskType; print(select_model(TaskType.GENERAL))"

# Run examples (uses API credits)
python examples/openrouter_usage_examples.py

# Start API server
python -m uvicorn src.api.main:app --reload --port 8000

# Start Streamlit UI
python -m streamlit run carbon_ui.py --server.port 8502

# Run tests
pytest tests/ -v
```

---

## What to Do After Setup

### 1. Test the Carbon Agent

```powershell
python -c "from src.utils.carbon_agent import run_carbon_agent; result = run_carbon_agent('Calculate 100 kWh in France'); print(result.get('answer', result.get('error')))"
```

### 2. Start the Application

**Terminal 1 (API):**
```powershell
python -m uvicorn src.api.main:app --reload --port 8000
```

**Terminal 2 (UI):**
```powershell
python -m streamlit run carbon_ui.py --server.port 8502
```

Open http://localhost:8502 in your browser.

### 3. Monitor Usage

Visit https://openrouter.ai/ to see:
- Token consumption
- Cost breakdown
- Request history

### 4. Experiment with Models

Try different models in `.env`:

```bash
# Cost-effective (simple tasks)
MODEL_NAME=mistralai/mistral-7b-instruct

# Balanced (general tasks)
MODEL_NAME=openai/gpt-4o-mini

# Advanced (complex reasoning)
MODEL_NAME=openai/gpt-4o

# Alternative providers
MODEL_NAME=anthropic/claude-3.5-sonnet
MODEL_NAME=meta-llama/llama-3.1-70b-instruct
```

---

## Need More Help?

1. **Full documentation:** `docs/OPENROUTER_INTEGRATION.md`
2. **Installation checklist:** `INSTALLATION_CHECKLIST.md`
3. **Quick reference:** `OPENROUTER_QUICK_REFERENCE.md`
4. **Architecture:** `docs/ARCHITECTURE_OPENROUTER.md`
5. **Usage examples:** `examples/openrouter_usage_examples.py`

---

## Summary

**To fix your current issue:**

1. Run: `pip install -r requirements.txt`
2. Add your API key to `.env`
3. Run: `python verify_setup.py`
4. If all checks pass, you're ready! 🎉

**Total time:** ~5 minutes

**Questions?** Check the documentation files listed above or open a GitHub issue.
