# OpenRouter Integration — Installation Checklist

## ✅ Pre-Installation

- [ ] Python 3.11+ installed
- [ ] Git installed
- [ ] OpenRouter account created at [https://openrouter.ai/](https://openrouter.ai/)
- [ ] OpenRouter API key obtained from [https://openrouter.ai/keys](https://openrouter.ai/keys)

---

## 📦 Installation Steps

### 1. Clone Repository

```bash
git clone https://github.com/satyanshu404/AI-carbon-footprint-manager
cd AI-carbon-footprint-manager
```

- [ ] Repository cloned successfully

### 2. Create Virtual Environment

**Windows PowerShell:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

- [ ] Virtual environment created
- [ ] Virtual environment activated (you should see `(venv)` in your prompt)

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected output:**
- langchain>=0.2.11
- langchain-openai>=0.1.17
- langchain-community>=0.2.11
- llama-index>=0.10.59
- openai>=1.37.0
- fastapi>=0.115.5
- streamlit>=1.40.1
- ... and more

- [ ] All dependencies installed without errors

### 4. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your settings
```

**Required settings in `.env`:**

```bash
# OpenRouter API key (REQUIRED)
OPENAI_API_KEY=sk-or-v1-YOUR_KEY_HERE

# OpenRouter base URL (REQUIRED for OpenRouter)
OPENAI_BASE_URL=https://openrouter.ai/api/v1

# Model selection (OPTIONAL — defaults to gpt-4o-mini)
MODEL_NAME=openai/gpt-4o-mini

# Embedding model (OPTIONAL — defaults to text-embedding-3-small)
EMBEDDING_MODEL_NAME=text-embedding-3-small

# Optional: App identification
OPENROUTER_APP_NAME=AI-Carbon-Footprint-Manager
OPENROUTER_SITE_URL=https://github.com/satyanshu404/AI-carbon-footprint-manager
```

- [ ] `.env` file created
- [ ] `OPENAI_API_KEY` set with your OpenRouter key
- [ ] `OPENAI_BASE_URL` set to `https://openrouter.ai/api/v1`
- [ ] `MODEL_NAME` configured (or left as default)

---

## 🧪 Verification Steps

### 1. Run Automated Verification Script (Recommended)

```bash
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

- [ ] All 5 checks passed

**If checks fail:** See `SETUP_GUIDE.md` for troubleshooting steps.

### 2. Test Configuration Module (Manual)

```bash
python -c "from src.config.llm_config import select_model, TaskType; print('Configuration OK'); print(f'Model: {select_model(TaskType.GENERAL)}')"
```

**Expected output:**
```
Configuration OK
Model: openai/gpt-4o-mini
```

- [ ] Configuration module loads successfully

### 3. Test Database Setup

```bash
# Initialize database
python -c "from src.database.database import engine, Base; Base.metadata.create_all(bind=engine); print('✅ Database initialized')"
```

- [ ] Database initialized successfully

### 4. Run Test Suite

```bash
pytest tests/ -v
```

**Expected:** All tests pass (57 tests)

- [ ] All tests passing

### 5. Test API Server

**Terminal 1:**
```bash
python -m uvicorn src.api.main:app --reload --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

**Terminal 2:**
```bash
curl http://localhost:8000/health
```

**Expected output:**
```json
{"status":"healthy"}
```

- [ ] API server starts without errors
- [ ] Health check endpoint responds

### 6. Test Streamlit UI

**Terminal 2:**
```bash
python -m streamlit run carbon_ui.py --server.port 8502
```

**Expected output:**
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8502
```

- [ ] Streamlit UI starts without errors
- [ ] UI loads in browser at http://localhost:8502

### 7. Test Carbon Agent (Optional — Uses API Credits)

```bash
python -c "from src.utils.carbon_agent import run_carbon_agent; result = run_carbon_agent('Calculate 100 kWh in France'); print('✅ Agent response:', result.get('answer', result.get('error'))[:100])"
```

**Expected:** Agent returns carbon calculation result

- [ ] Carbon agent responds successfully

### 8. Run Usage Examples (Optional — Uses API Credits)

```bash
python examples/openrouter_usage_examples.py
```

**Expected:** 8 examples run successfully

- [ ] Usage examples complete

---

## 🔍 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'langchain_openai'"

**Solution:**
```bash
pip install langchain-openai
```

### Issue: "OPENAI_API_KEY not set"

**Solution:**
1. Check `.env` file exists
2. Verify `OPENAI_API_KEY=sk-or-v1-...` is set
3. Restart terminal/reload environment

### Issue: "Model not found"

**Solution:**
Ensure model name uses OpenRouter format:
```bash
# ✅ Correct
MODEL_NAME=openai/gpt-4o-mini

# ❌ Incorrect
MODEL_NAME=gpt-4o-mini
```

### Issue: "Rate limit exceeded"

**Solution:**
1. Check your OpenRouter dashboard for usage limits
2. Wait a few minutes and retry
3. Use a cheaper model: `MODEL_NAME=mistralai/mistral-7b-instruct`

### Issue: "Connection error"

**Solution:**
1. Check internet connection
2. Verify `OPENAI_BASE_URL=https://openrouter.ai/api/v1`
3. Check OpenRouter status: [https://status.openrouter.ai/](https://status.openrouter.ai/)

### Issue: High costs

**Solution:**
Use cost-effective models:
```bash
# In .env
MODEL_NAME=mistralai/mistral-7b-instruct  # $0.06/1M tokens
```

---

## 📊 Post-Installation

### Monitor Usage

1. Visit [https://openrouter.ai/](https://openrouter.ai/)
2. Log in to your account
3. Check "Usage" tab for:
   - Token consumption
   - Cost breakdown
   - Request history

- [ ] OpenRouter dashboard accessible
- [ ] Usage monitoring set up

### Set Budget Alerts (Recommended)

1. Go to OpenRouter dashboard
2. Navigate to "Settings" → "Billing"
3. Set spending limits and alerts

- [ ] Budget alerts configured

### Bookmark Resources

- [ ] [OpenRouter Dashboard](https://openrouter.ai/)
- [ ] [Model Pricing](https://openrouter.ai/models)
- [ ] [API Documentation](https://openrouter.ai/docs)
- [ ] [Integration Guide](docs/OPENROUTER_INTEGRATION.md)

---

## 🎓 Next Steps

### Learn the System

1. **Read documentation:**
   - [ ] `README.md` — Project overview
   - [ ] `docs/OPENROUTER_INTEGRATION.md` — Integration guide
   - [ ] `OPENROUTER_UPGRADE_SUMMARY.md` — Feature summary

2. **Run examples:**
   - [ ] `examples/openrouter_usage_examples.py` — 8 usage patterns

3. **Explore the UI:**
   - [ ] Open http://localhost:8502
   - [ ] Try different emission calculations
   - [ ] Upload CSV/PDF files
   - [ ] Generate AI reports

### Experiment with Models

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

- [ ] Tested multiple models
- [ ] Compared quality and cost

### Implement Cost Optimization

Review `src/config/llm_config.py` for:
- Task-based routing
- Cost-aware selection
- Automatic fallback

- [ ] Understood routing strategies
- [ ] Implemented cost optimization for your use case

---

## ✅ Installation Complete!

If all checkboxes are checked, your installation is complete and ready for production use.

### Quick Reference

**Start API:**
```bash
python -m uvicorn src.api.main:app --reload --port 8000
```

**Start UI:**
```bash
python -m streamlit run carbon_ui.py --server.port 8502
```

**Run tests:**
```bash
pytest tests/ -v
```

**Monitor usage:**
[https://openrouter.ai/](https://openrouter.ai/)

---

## 📞 Support

- **Documentation:** `docs/OPENROUTER_INTEGRATION.md`
- **Examples:** `examples/openrouter_usage_examples.py`
- **Issues:** GitHub Issues
- **OpenRouter Support:** [https://openrouter.ai/support](https://openrouter.ai/support)

---

**Happy carbon tracking! 🌱**
