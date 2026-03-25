# OpenRouter Quick Reference Card

## 🚀 Quick Start (30 seconds)

```bash
# 1. Set environment variables in .env
OPENAI_API_KEY=sk-or-v1-YOUR_KEY_HERE
OPENAI_BASE_URL=https://openrouter.ai/api/v1
MODEL_NAME=openai/gpt-4o-mini

# 2. Start application
python -m uvicorn src.api.main:app --reload --port 8000
python -m streamlit run carbon_ui.py --server.port 8502
```

---

## 💰 Model Pricing (per 1M tokens)

| Model | Cost | Speed | Use Case |
|-------|------|-------|----------|
| `mistralai/mistral-7b-instruct` | $0.06 | ⚡⚡⚡ | Simple tasks |
| `meta-llama/llama-3.1-8b-instruct` | $0.06 | ⚡⚡⚡ | Simple tasks |
| `openai/gpt-4o-mini` | $0.15 | ⚡⚡ | General tasks |
| `mistralai/mistral-small` | $0.20 | ⚡⚡ | Function calling |
| `meta-llama/llama-3.1-70b-instruct` | $0.52 | ⚡ | Complex reasoning |
| `mistralai/mistral-large` | $2.00 | ⚡ | Advanced analysis |
| `openai/gpt-4o` | $2.50 | ⚡ | Multi-step reasoning |
| `anthropic/claude-3.5-sonnet` | $3.00 | ⚡ | Highest quality |

---

## 🎯 Model Selection Cheat Sheet

### By Task Type

```python
from src.config.llm_config import select_model, TaskType

# Simple: classification, extraction
model = select_model(TaskType.SIMPLE)
# → mistralai/mistral-7b-instruct

# General: standard reasoning
model = select_model(TaskType.GENERAL)
# → openai/gpt-4o-mini

# Advanced: complex multi-step
model = select_model(TaskType.ADVANCED)
# → openai/gpt-4o
```

### By Budget

```python
# Only models ≤ $0.10/1M
model = select_model(TaskType.SIMPLE, max_cost_per_1m=0.10)

# Only models ≤ $0.20/1M
model = select_model(TaskType.GENERAL, max_cost_per_1m=0.20)

# Only models ≤ $1.00/1M
model = select_model(TaskType.ADVANCED, max_cost_per_1m=1.00)
```

### By Capability

```python
# Requires function calling (for agents)
model = select_model(TaskType.ADVANCED, requires_functions=True)

# Requires vision (for images)
model = select_model(TaskType.GENERAL, requires_vision=True)
```

---

## 🔧 Common Code Patterns

### Pattern 1: Use Carbon Agent

```python
from src.utils.carbon_agent import run_carbon_agent

result = run_carbon_agent("Calculate 1000 kWh in France")
print(result["answer"])
```

### Pattern 2: Direct LLM Call

```python
from src.utils.llm_factory import create_chat_openai

llm = create_chat_openai(model="openai/gpt-4o-mini")
response = llm.invoke("Your query here")
print(response.content)
```

### Pattern 3: With Fallback

```python
from src.utils.llm_factory import create_chat_openai_with_fallback

llm = create_chat_openai_with_fallback(
    model="openai/gpt-4o",
    max_retries=2
)
```

### Pattern 4: Track Usage

```python
from src.config.llm_config import usage_tracker

# ... make LLM calls ...

summary = usage_tracker.get_summary()
print(f"Cost: ${summary['estimated_cost_usd']:.4f}")
```

---

## 🌍 Environment Variables

### Required

```bash
OPENAI_API_KEY=sk-or-v1-...        # Your OpenRouter API key
OPENAI_BASE_URL=https://openrouter.ai/api/v1  # OpenRouter endpoint
```

### Optional

```bash
MODEL_NAME=openai/gpt-4o-mini      # Default model
EMBEDDING_MODEL_NAME=text-embedding-3-small  # Embedding model
OPENROUTER_APP_NAME=Your-App-Name  # For rankings
OPENROUTER_SITE_URL=https://...    # For rankings
```

---

## 📊 Cost Optimization Strategies

### Strategy 1: Task-Based Routing

```python
# Route by complexity
if task_is_simple:
    model = "mistralai/mistral-7b-instruct"  # $0.06/1M
elif task_is_general:
    model = "openai/gpt-4o-mini"  # $0.15/1M
else:
    model = "openai/gpt-4o"  # $2.50/1M
```

**Savings:** 60-80% vs using gpt-4o for everything

### Strategy 2: Time-Based Routing

```python
from datetime import datetime

# Use cheaper models during peak hours
hour = datetime.now().hour
if 9 <= hour <= 17:  # Business hours
    model = "mistralai/mistral-7b-instruct"
else:
    model = "openai/gpt-4o"
```

**Savings:** 40-60% during business hours

### Strategy 3: Budget Limits

```python
# Set daily budget
DAILY_BUDGET = 10.00  # $10/day

if usage_tracker.get_summary()["estimated_cost_usd"] < DAILY_BUDGET:
    model = "openai/gpt-4o"
else:
    model = "mistralai/mistral-7b-instruct"
```

**Savings:** Prevents overspending

---

## 🔄 Fallback Chain

If a model fails, automatically tries:

1. `openai/gpt-4o-mini` (primary)
2. `mistralai/mistral-small` (secondary)
3. `meta-llama/llama-3.1-8b-instruct` (tertiary)

**Customize:**

```python
# In src/config/llm_config.py
FALLBACK_CHAIN = [
    "your-primary-model",
    "your-secondary-model",
    "your-tertiary-model",
]
```

---

## 🐛 Troubleshooting

### Error: "OPENAI_API_KEY not set"

```bash
# Add to .env
OPENAI_API_KEY=sk-or-v1-...
```

### Error: "Model not found"

```bash
# Use OpenRouter format
MODEL_NAME=openai/gpt-4o-mini  # ✅
# Not: MODEL_NAME=gpt-4o-mini  # ❌
```

### Error: "Rate limit exceeded"

```bash
# Use cheaper model
MODEL_NAME=mistralai/mistral-7b-instruct
```

### Error: High costs

```bash
# Set budget constraint
model = select_model(TaskType.GENERAL, max_cost_per_1m=0.20)
```

---

## 📈 Performance Benchmarks

### Latency (Average)

| Model | Latency | Tokens/sec |
|-------|---------|------------|
| mistral-7b | ~800ms | ~50 |
| gpt-4o-mini | ~1200ms | ~40 |
| llama-3.1-70b | ~1800ms | ~30 |
| gpt-4o | ~2500ms | ~25 |

### Quality (Subjective)

| Model | Accuracy | Reasoning | Creativity |
|-------|----------|-----------|------------|
| mistral-7b | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| gpt-4o-mini | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| llama-3.1-70b | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| gpt-4o | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

---

## 🎓 Carbon Footprint Specific

### Recommended Models by Task

| Task | Model | Why |
|------|-------|-----|
| Data entry | mistral-7b | Simple classification |
| CSV validation | mistral-7b | Pattern matching |
| Emission calculation | gpt-4o-mini | Balanced accuracy |
| AI report generation | gpt-4o-mini | Narrative quality |
| Multi-step analysis | gpt-4o | Complex reasoning |
| PDF/image analysis | gpt-4o | Vision support |

### Example Configurations

**Cost-optimized:**
```bash
MODEL_NAME=mistralai/mistral-7b-instruct
```

**Balanced:**
```bash
MODEL_NAME=openai/gpt-4o-mini
```

**Quality-optimized:**
```bash
MODEL_NAME=openai/gpt-4o
```

---

## 📚 Quick Links

- **Dashboard:** [https://openrouter.ai/](https://openrouter.ai/)
- **Pricing:** [https://openrouter.ai/models](https://openrouter.ai/models)
- **Docs:** [https://openrouter.ai/docs](https://openrouter.ai/docs)
- **Status:** [https://status.openrouter.ai/](https://status.openrouter.ai/)

---

## 🔑 API Key Management

### Get Key

1. Visit [https://openrouter.ai/keys](https://openrouter.ai/keys)
2. Sign up / Log in
3. Click "Create Key"
4. Copy key (starts with `sk-or-v1-`)

### Rotate Key

```bash
# 1. Generate new key at https://openrouter.ai/keys
# 2. Update .env
OPENAI_API_KEY=sk-or-v1-NEW_KEY
# 3. Restart application
# 4. Delete old key from OpenRouter dashboard
```

**Recommended:** Rotate every 90 days

---

## 💡 Pro Tips

1. **Start cheap:** Use `mistral-7b` for development, upgrade for production
2. **Monitor usage:** Check OpenRouter dashboard daily
3. **Set alerts:** Configure budget alerts to prevent overspending
4. **Cache responses:** Use LangChain caching for repeated queries
5. **Batch requests:** Process multiple queries in parallel
6. **Use streaming:** For long responses, enable streaming
7. **Test locally:** Use cheap models for testing, expensive for production
8. **Track metrics:** Log latency, cost, and quality for each model

---

## 🎯 One-Liners

```bash
# Check configuration
python -c "from src.config.llm_config import select_model, TaskType; print(select_model(TaskType.GENERAL))"

# Test API key
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('OK' if os.getenv('OPENAI_API_KEY') else 'NOT SET')"

# Get usage summary
python -c "from src.config.llm_config import usage_tracker; print(usage_tracker.get_summary())"

# List available models
python -c "from src.config.llm_config import MODELS; print('\n'.join(MODELS.keys()))"

# Test carbon agent
python -c "from src.utils.carbon_agent import run_carbon_agent; print(run_carbon_agent('100 kWh in France')['answer'])"
```

---

**Print this card and keep it handy! 📋**
