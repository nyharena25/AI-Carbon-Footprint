# OpenRouter Integration Guide

## Overview

This project now supports **OpenRouter** — a unified API gateway that provides access to multiple LLM providers (OpenAI, Anthropic, Mistral, Meta LLaMA, Google, and more) through a single OpenAI-compatible interface.

### Benefits

- **Multi-model flexibility**: Switch between GPT-4, Claude, Mistral, LLaMA without code changes
- **Cost optimization**: Route simple tasks to cheaper models, complex tasks to advanced models
- **Automatic fallback**: If one model fails, automatically try alternatives
- **Usage tracking**: Monitor token consumption and costs across all models
- **Backward compatible**: Works with existing OpenAI API keys

---

## Quick Start

### 1. Get an OpenRouter API Key

1. Visit [https://openrouter.ai/keys](https://openrouter.ai/keys)
2. Sign up or log in
3. Create a new API key
4. Copy the key (starts with `sk-or-v1-...`)

### 2. Configure Environment

Edit your `.env` file:

```bash
# OpenRouter API key
OPENAI_API_KEY=sk-or-v1-...

# OpenRouter base URL (required for OpenRouter)
OPENAI_BASE_URL=https://openrouter.ai/api/v1

# Model selection (OpenRouter format: provider/model-name)
MODEL_NAME=openai/gpt-4o-mini

# Embedding model (for RAG/vector search)
EMBEDDING_MODEL_NAME=text-embedding-3-small

# Optional: App identification (for OpenRouter rankings)
OPENROUTER_APP_NAME=AI-Carbon-Footprint-Manager
OPENROUTER_SITE_URL=https://github.com/satyanshu404/AI-carbon-footprint-manager
```

### 3. Run the Application

```bash
# Start API
python -m uvicorn src.api.main:app --reload --port 8000

# Start UI
python -m streamlit run carbon_ui.py --server.port 8502
```

That's it! The application now uses OpenRouter.

---

## Supported Models

### Cost-Effective Models (Simple Tasks)

| Model | Provider | Cost/1M tokens | Use Case |
|-------|----------|----------------|----------|
| `mistralai/mistral-7b-instruct` | Mistral | $0.06 | Classification, extraction |
| `meta-llama/llama-3.1-8b-instruct` | Meta | $0.06 | Simple reasoning |
| `openai/gpt-4o-mini` | OpenAI | $0.15 | General tasks |

### Balanced Models (General Tasks)

| Model | Provider | Cost/1M tokens | Use Case |
|-------|----------|----------------|----------|
| `openai/gpt-4o-mini` | OpenAI | $0.15 | Default choice |
| `mistralai/mistral-small` | Mistral | $0.20 | Function calling |
| `meta-llama/llama-3.1-70b-instruct` | Meta | $0.52 | Complex reasoning |

### Advanced Models (Complex Tasks)

| Model | Provider | Cost/1M tokens | Use Case |
|-------|----------|----------------|----------|
| `openai/gpt-4o` | OpenAI | $2.50 | Multi-step reasoning |
| `mistralai/mistral-large` | Mistral | $2.00 | Advanced analysis |
| `anthropic/claude-3.5-sonnet` | Anthropic | $3.00 | Highest quality |

---

## Model Selection Strategies

### Strategy 1: Manual Selection

Set `MODEL_NAME` in `.env`:

```bash
# Use GPT-4o for all tasks
MODEL_NAME=openai/gpt-4o

# Use Mistral 7B for cost savings
MODEL_NAME=mistralai/mistral-7b-instruct

# Use Claude for highest quality
MODEL_NAME=anthropic/claude-3.5-sonnet
```

### Strategy 2: Automatic Task-Based Routing

The system automatically selects models based on task complexity:

```python
from src.config.llm_config import select_model, TaskType

# Simple task → mistral-7b or llama-3.1-8b
model = select_model(TaskType.SIMPLE)

# General task → gpt-4o-mini
model = select_model(TaskType.GENERAL)

# Advanced task → gpt-4o or claude-3.5-sonnet
model = select_model(TaskType.ADVANCED)
```

### Strategy 3: Cost-Aware Selection

Limit maximum cost per 1M tokens:

```python
# Only use models costing ≤ $0.20 per 1M tokens
model = select_model(
    task_type=TaskType.GENERAL,
    max_cost_per_1m=0.20
)
```

### Strategy 4: Capability-Based Selection

Select models with specific capabilities:

```python
# Requires function calling (for agents)
model = select_model(
    task_type=TaskType.ADVANCED,
    requires_functions=True
)

# Requires vision (for image analysis)
model = select_model(
    task_type=TaskType.GENERAL,
    requires_vision=True
)
```

---

## Automatic Fallback

If a model fails (rate limit, unavailable, error), the system automatically tries fallback models:

**Fallback Chain:**
1. `openai/gpt-4o-mini` (primary)
2. `mistralai/mistral-small` (secondary)
3. `meta-llama/llama-3.1-8b-instruct` (tertiary)

Example:

```python
from src.utils.llm_factory import create_chat_openai_with_fallback

# Automatically falls back if primary model fails
llm = create_chat_openai_with_fallback(
    model="openai/gpt-4o",
    max_retries=2
)
```

---

## Usage Tracking

Monitor token consumption and costs:

```python
from src.config.llm_config import usage_tracker

# After running queries...
summary = usage_tracker.get_summary()

print(f"Total input tokens: {summary['total_input_tokens']:,}")
print(f"Total output tokens: {summary['total_output_tokens']:,}")
print(f"Estimated cost: ${summary['estimated_cost_usd']:.4f}")
print(f"Requests by model: {summary['requests_by_model']}")
```

---

## API Endpoints

### Calculate Carbon Footprint with AI Agent

```bash
curl -X POST "http://localhost:8000/api/v1/agent/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Calculate emissions for 1000 kWh electricity in France and 500 km car travel"
  }'
```

Response includes model used:

```json
{
  "query": "Calculate emissions...",
  "answer": "Total: 57 kgCO₂e (Scope 2: 57 kgCO₂e from electricity)",
  "agent": "ReACT (LangGraph + openai/gpt-4o-mini)",
  "latency_ms": 2341.23
}
```

---

## Advanced Configuration

### Custom Model Registry

Add your own models in `src/config/llm_config.py`:

```python
MODELS = {
    "my-custom-model": ModelConfig(
        name="provider/model-name",
        provider=ModelProvider.OPENAI,
        context_window=128_000,
        cost_per_1m_tokens=1.50,
        supports_functions=True,
        supports_vision=False,
    ),
}
```

### Custom Routing Logic

Implement your own model selection:

```python
def select_model_by_time_of_day():
    """Use cheaper models during peak hours"""
    from datetime import datetime
    hour = datetime.now().hour
    
    if 9 <= hour <= 17:  # Business hours
        return "mistralai/mistral-7b-instruct"
    else:
        return "openai/gpt-4o"
```

---

## Migration from Direct OpenAI

### Before (Direct OpenAI)

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o", temperature=0)
```

### After (OpenRouter)

```python
from src.utils.llm_factory import create_chat_openai

llm = create_chat_openai(model="openai/gpt-4o", temperature=0)
```

**Key Changes:**
1. Model names now use `provider/model-name` format
2. Base URL automatically set to OpenRouter
3. API key read from `OPENAI_API_KEY` (same variable)
4. Custom headers added for OpenRouter rankings

---

## Troubleshooting

### Error: "OPENAI_API_KEY not set"

**Solution:** Add your OpenRouter API key to `.env`:

```bash
OPENAI_API_KEY=sk-or-v1-...
```

### Error: "Model not found"

**Solution:** Ensure model name uses OpenRouter format:

```bash
# ✅ Correct
MODEL_NAME=openai/gpt-4o-mini

# ❌ Incorrect
MODEL_NAME=gpt-4o-mini
```

### Error: "Rate limit exceeded"

**Solution:** The system automatically falls back to alternative models. If all models are rate-limited, wait or upgrade your OpenRouter plan.

### High Costs

**Solution:** Use cost-effective models for simple tasks:

```bash
# In .env
MODEL_NAME=mistralai/mistral-7b-instruct
```

Or implement task-based routing (see Strategy 2 above).

---

## Performance Optimization

### 1. Cache Responses

Use LangChain's caching:

```python
from langchain.cache import InMemoryCache
from langchain.globals import set_llm_cache

set_llm_cache(InMemoryCache())
```

### 2. Batch Requests

Process multiple queries in parallel:

```python
import asyncio
from src.utils.carbon_agent import run_carbon_agent

queries = [
    "Calculate 1000 kWh in France",
    "Calculate 500 km car travel",
]

async def process_batch():
    tasks = [run_carbon_agent(q) for q in queries]
    return await asyncio.gather(*tasks)
```

### 3. Use Streaming

For long responses, use streaming:

```python
llm = create_chat_openai(model="openai/gpt-4o-mini", streaming=True)

for chunk in llm.stream("Your query here"):
    print(chunk.content, end="", flush=True)
```

---

## Carbon Footprint Specific Recommendations

### For Data Entry & Classification

**Recommended:** `mistralai/mistral-7b-instruct` ($0.06/1M tokens)

```bash
MODEL_NAME=mistralai/mistral-7b-instruct
```

### For AI Report Generation

**Recommended:** `openai/gpt-4o-mini` ($0.15/1M tokens)

```bash
MODEL_NAME=openai/gpt-4o-mini
```

### For Complex Multi-Step Analysis

**Recommended:** `openai/gpt-4o` ($2.50/1M tokens)

```bash
MODEL_NAME=openai/gpt-4o
```

### For Document Analysis (PDF/Images)

**Recommended:** `openai/gpt-4o` (supports vision)

```bash
MODEL_NAME=openai/gpt-4o
```

---

## Security Best Practices

1. **Never commit `.env` file** — it contains your API key
2. **Use environment variables** — don't hardcode keys
3. **Rotate keys regularly** — generate new keys every 90 days
4. **Monitor usage** — check OpenRouter dashboard for anomalies
5. **Set spending limits** — configure budget alerts in OpenRouter

---

## Resources

- **OpenRouter Dashboard:** [https://openrouter.ai/](https://openrouter.ai/)
- **Model Pricing:** [https://openrouter.ai/models](https://openrouter.ai/models)
- **API Documentation:** [https://openrouter.ai/docs](https://openrouter.ai/docs)
- **LangChain Docs:** [https://python.langchain.com/](https://python.langchain.com/)

---

## Support

For issues or questions:

1. Check this documentation
2. Review logs: `tail -f logs/app.log`
3. Open an issue on GitHub
4. Contact OpenRouter support: [https://openrouter.ai/support](https://openrouter.ai/support)
