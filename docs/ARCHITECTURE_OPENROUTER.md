# OpenRouter Integration Architecture

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Application                          │
│  (carbon_ui.py, API endpoints, Agent scripts)                   │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LLM Factory Layer                             │
│              (src/utils/llm_factory.py)                          │
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌───────────────┐ │
│  │ create_chat_     │  │ create_llama_    │  │ create_openai_│ │
│  │ openai()         │  │ openai()         │  │ client()      │ │
│  └──────────────────┘  └──────────────────┘  └───────────────┘ │
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐                    │
│  │ create_openai_   │  │ create_chat_     │                    │
│  │ embedding()      │  │ openai_with_     │                    │
│  │                  │  │ fallback()       │                    │
│  └──────────────────┘  └──────────────────┘                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Configuration Layer                             │
│              (src/config/llm_config.py)                          │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Model Registry (MODELS)                                  │  │
│  │  • OpenAI: gpt-4o, gpt-4o-mini, gpt-4-turbo             │  │
│  │  • Mistral: mistral-7b, mistral-small, mistral-large    │  │
│  │  • Meta: llama-3.1-8b, llama-3.1-70b                    │  │
│  │  • Anthropic: claude-3.5-sonnet                          │  │
│  │  • Google: gemini-pro                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Intelligent Selection (select_model)                     │  │
│  │  • Task-based routing (SIMPLE/GENERAL/ADVANCED)          │  │
│  │  • Cost-aware selection (max_cost_per_1m)                │  │
│  │  • Capability filtering (functions, vision)              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Fallback Chain (get_fallback_model)                     │  │
│  │  1. openai/gpt-4o-mini                                   │  │
│  │  2. mistralai/mistral-small                              │  │
│  │  3. meta-llama/llama-3.1-8b-instruct                     │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Usage Tracking (UsageTracker)                           │  │
│  │  • Token consumption                                      │  │
│  │  • Cost estimation                                        │  │
│  │  • Per-model statistics                                  │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Environment Configuration                       │
│                      (.env file)                                 │
│                                                                   │
│  OPENAI_API_KEY=sk-or-v1-...                                    │
│  OPENAI_BASE_URL=https://openrouter.ai/api/v1                  │
│  MODEL_NAME=openai/gpt-4o-mini                                  │
│  EMBEDDING_MODEL_NAME=text-embedding-3-small                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      OpenRouter API                              │
│                https://openrouter.ai/api/v1                      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Model Providers                               │
│                                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ OpenAI   │  │ Mistral  │  │ Meta     │  │ Anthropic│       │
│  │ GPT-4o   │  │ Mistral  │  │ LLaMA    │  │ Claude   │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Request Flow

### 1. Simple Request Flow

```
User Query
    │
    ▼
Carbon Agent (src/utils/carbon_agent.py)
    │
    ├─→ get_agent()
    │   └─→ get_openrouter_config()
    │       └─→ Read OPENAI_API_KEY, OPENAI_BASE_URL from .env
    │
    ├─→ get_model_for_agent()
    │   └─→ select_model(TaskType.ADVANCED, requires_functions=True)
    │       └─→ Returns: "openai/gpt-4o"
    │
    ├─→ create_chat_openai(model="openai/gpt-4o")
    │   └─→ ChatOpenAI(
    │       model="openai/gpt-4o",
    │       api_key=sk-or-v1-...,
    │       base_url="https://openrouter.ai/api/v1"
    │   )
    │
    ▼
OpenRouter API
    │
    ▼
OpenAI GPT-4o
    │
    ▼
Response
    │
    ├─→ usage_tracker.log_usage(tokens, cost, latency)
    │
    ▼
User receives answer
```

### 2. Request with Fallback

```
User Query
    │
    ▼
create_chat_openai_with_fallback(model="openai/gpt-4o")
    │
    ├─→ Try: openai/gpt-4o
    │   └─→ ❌ Rate limit exceeded
    │
    ├─→ get_fallback_model("openai/gpt-4o")
    │   └─→ Returns: "openai/gpt-4o-mini"
    │
    ├─→ Try: openai/gpt-4o-mini
    │   └─→ ❌ Unavailable
    │
    ├─→ get_fallback_model("openai/gpt-4o-mini")
    │   └─→ Returns: "mistralai/mistral-small"
    │
    ├─→ Try: mistralai/mistral-small
    │   └─→ ✅ Success!
    │
    ▼
Response from Mistral
```

### 3. Cost-Aware Selection

```
User Query (simple classification task)
    │
    ▼
select_model(
    task_type=TaskType.SIMPLE,
    max_cost_per_1m=0.10
)
    │
    ├─→ Check candidates: [mistral-7b, llama-3.1-8b, gpt-4o-mini]
    │
    ├─→ Filter by cost:
    │   • mistral-7b: $0.06 ✅
    │   • llama-3.1-8b: $0.06 ✅
    │   • gpt-4o-mini: $0.15 ❌ (exceeds budget)
    │
    ├─→ Select first match: mistral-7b
    │
    ▼
Returns: "mistralai/mistral-7b-instruct"
    │
    ▼
create_chat_openai(model="mistralai/mistral-7b-instruct")
    │
    ▼
OpenRouter → Mistral API → Response
```

---

## 📦 Component Responsibilities

### 1. Configuration Layer (`src/config/llm_config.py`)

**Responsibilities:**
- Maintain model registry with pricing and capabilities
- Implement intelligent model selection logic
- Manage fallback chain
- Track usage and costs
- Provide OpenRouter configuration

**Key Functions:**
```python
select_model(task_type, requires_functions, max_cost_per_1m)
get_openrouter_config()
get_fallback_model(failed_model)
get_model_for_agent()
get_model_for_embedding()
```

### 2. Factory Layer (`src/utils/llm_factory.py`)

**Responsibilities:**
- Create LangChain ChatOpenAI instances
- Create LlamaIndex OpenAI instances
- Create OpenAI embedding instances
- Create raw OpenAI clients
- Implement retry logic with fallback

**Key Functions:**
```python
create_chat_openai(model, temperature, **kwargs)
create_llama_openai(model, temperature, **kwargs)
create_openai_embedding(model, dimensions, **kwargs)
create_openai_client(**kwargs)
create_chat_openai_with_fallback(model, max_retries, **kwargs)
```

### 3. Agent Layer (`src/utils/carbon_agent.py`)

**Responsibilities:**
- Build ReACT agent with tools
- Execute natural language queries
- Track token usage and latency
- Handle errors gracefully

**Key Functions:**
```python
get_agent()
run_carbon_agent(query)
```

### 4. Application Layer (Various files)

**Responsibilities:**
- Use factory to create LLM instances
- Execute business logic
- Handle user interactions
- Display results

**Files:**
- `carbon_ui.py` — Streamlit UI
- `calculate_carbon_footprint.py` — Image analysis agent
- `extract_data_model.py` — Data model extractor
- `generate_data_models_2.0.py` — Data model generator
- `search_engine_2.0.py` — RAG search engine
- `decarbonization_protocol.py` — Tracking agent

---

## 🔀 Model Selection Decision Tree

```
Start
  │
  ├─→ Is MODEL_NAME set in .env?
  │   ├─→ Yes: Use that model
  │   └─→ No: Continue to task-based selection
  │
  ├─→ What is the task type?
  │   ├─→ SIMPLE
  │   │   └─→ Candidates: [mistral-7b, llama-3.1-8b, gpt-4o-mini]
  │   │
  │   ├─→ GENERAL
  │   │   └─→ Candidates: [gpt-4o-mini, mistral-small, llama-3.1-70b]
  │   │
  │   └─→ ADVANCED
  │       └─→ Candidates: [gpt-4o, claude-3.5-sonnet, mistral-large]
  │
  ├─→ Filter by requirements:
  │   ├─→ Requires function calling?
  │   │   └─→ Remove models without function support
  │   │
  │   ├─→ Requires vision?
  │   │   └─→ Remove models without vision support
  │   │
  │   └─→ Has cost constraint?
  │       └─→ Remove models exceeding max_cost_per_1m
  │
  ├─→ Select first matching model
  │
  └─→ Return model name (e.g., "openai/gpt-4o-mini")
```

---

## 🔄 Fallback Mechanism

```
Primary Request
  │
  ├─→ Try primary model
  │   ├─→ Success? → Return response
  │   └─→ Failure? → Continue
  │
  ├─→ Log error and get fallback
  │   └─→ get_fallback_model(failed_model)
  │       └─→ Returns next model in chain
  │
  ├─→ Try fallback model #1
  │   ├─→ Success? → Return response
  │   └─→ Failure? → Continue
  │
  ├─→ Try fallback model #2
  │   ├─→ Success? → Return response
  │   └─→ Failure? → Continue
  │
  └─→ All fallbacks exhausted
      └─→ Raise error with details
```

**Fallback Chain:**
1. `openai/gpt-4o-mini` (primary)
2. `mistralai/mistral-small` (secondary)
3. `meta-llama/llama-3.1-8b-instruct` (tertiary)

---

## 📊 Usage Tracking Flow

```
LLM Request
  │
  ├─→ Record start time
  │
  ├─→ Execute request
  │
  ├─→ Record end time
  │
  ├─→ Extract usage metadata:
  │   • input_tokens
  │   • output_tokens
  │   • model_name
  │
  ├─→ Calculate:
  │   • latency_ms = (end_time - start_time) * 1000
  │   • cost = (input_tokens / 1M) * model_cost_per_1m
  │
  ├─→ usage_tracker.log_usage(
  │       model=model_name,
  │       input_tokens=input_tokens,
  │       output_tokens=output_tokens,
  │       latency_ms=latency_ms
  │   )
  │
  └─→ Update global statistics:
      • total_input_tokens += input_tokens
      • total_output_tokens += output_tokens
      • total_cost += cost
      • requests_by_model[model_name] += 1
```

---

## 🔐 Security Architecture

```
Application Layer
  │
  ├─→ Never hardcode API keys
  │
  ├─→ Read from environment variables
  │   └─→ load_dotenv() → .env file
  │
  ├─→ Validate API key format
  │   └─→ Must start with "sk-" or "sk-or-v1-"
  │
  ├─→ Pass to OpenRouter via HTTPS
  │   └─→ base_url="https://openrouter.ai/api/v1"
  │
  └─→ Never log API keys
      └─→ Error messages sanitized
```

**Security Best Practices:**
1. ✅ API keys in `.env` (not committed)
2. ✅ `.gitignore` excludes `.env`
3. ✅ Environment variable validation
4. ✅ HTTPS for all API calls
5. ✅ Error messages don't leak keys
6. ✅ Separate keys for dev/prod (recommended)
7. ✅ Key rotation every 90 days (recommended)

---

## 🎯 Integration Points

### 1. LangChain Integration

```python
from langchain_openai import ChatOpenAI
from src.utils.llm_factory import create_chat_openai

# Old way (direct OpenAI)
llm = ChatOpenAI(model="gpt-4o", api_key=api_key)

# New way (OpenRouter via factory)
llm = create_chat_openai(model="openai/gpt-4o")
```

### 2. LlamaIndex Integration

```python
from llama_index.llms.openai import OpenAI
from src.utils.llm_factory import create_llama_openai

# Old way (direct OpenAI)
llm = OpenAI(model="gpt-4o", api_key=api_key)

# New way (OpenRouter via factory)
llm = create_llama_openai(model="openai/gpt-4o")
```

### 3. Raw OpenAI Client Integration

```python
from openai import OpenAI
from src.utils.llm_factory import create_openai_client

# Old way (direct OpenAI)
client = OpenAI(api_key=api_key)

# New way (OpenRouter via factory)
client = create_openai_client()
```

---

## 📈 Performance Characteristics

### Latency by Model

```
mistral-7b          ████████ 800ms
llama-3.1-8b        █████████ 900ms
gpt-4o-mini         ████████████ 1200ms
mistral-small       █████████████ 1300ms
llama-3.1-70b       ██████████████████ 1800ms
mistral-large       ████████████████████ 2000ms
gpt-4o              █████████████████████████ 2500ms
claude-3.5-sonnet   ██████████████████████████ 2600ms
```

### Cost by Model (per 1M tokens)

```
mistral-7b          ▌ $0.06
llama-3.1-8b        ▌ $0.06
gpt-4o-mini         █ $0.15
mistral-small       █▌ $0.20
llama-3.1-70b       ████ $0.52
mistral-large       ████████████████ $2.00
gpt-4o              █████████████████████ $2.50
claude-3.5-sonnet   █████████████████████████ $3.00
```

### Quality by Model (subjective)

```
mistral-7b          ███ 3/5
llama-3.1-8b        ███ 3/5
gpt-4o-mini         ████ 4/5
mistral-small       ████ 4/5
llama-3.1-70b       ████ 4/5
mistral-large       █████ 5/5
gpt-4o              █████ 5/5
claude-3.5-sonnet   █████ 5/5
```

---

## 🔧 Configuration Hierarchy

```
1. Environment Variables (.env)
   ├─→ OPENAI_API_KEY (required)
   ├─→ OPENAI_BASE_URL (required for OpenRouter)
   ├─→ MODEL_NAME (optional, overrides selection)
   └─→ EMBEDDING_MODEL_NAME (optional)
   
2. Function Parameters
   ├─→ create_chat_openai(model="...", temperature=...)
   └─→ select_model(task_type=..., max_cost_per_1m=...)
   
3. Intelligent Selection (if no override)
   ├─→ Task-based routing
   ├─→ Cost-aware filtering
   └─→ Capability matching
   
4. Fallback Chain (on failure)
   ├─→ Primary fallback
   ├─→ Secondary fallback
   └─→ Tertiary fallback
```

**Priority:** Environment > Parameters > Selection > Fallback

---

## 🎓 Design Patterns Used

### 1. Factory Pattern
- `llm_factory.py` creates LLM instances
- Centralizes configuration
- Ensures consistency

### 2. Strategy Pattern
- `select_model()` implements different selection strategies
- Task-based, cost-aware, capability-based

### 3. Chain of Responsibility
- Fallback chain tries models sequentially
- Each model can handle or pass to next

### 4. Singleton Pattern
- `usage_tracker` is a global instance
- Tracks usage across all requests

### 5. Adapter Pattern
- Factory adapts different LLM libraries (LangChain, LlamaIndex)
- Provides unified interface

---

**Architecture designed for scalability, reliability, and cost optimization! 🚀**
