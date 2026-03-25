# 🤖 AI AGENTS - AI Carbon Footprint Manager

## 🏗️ ARCHITECTURE CRITIQUE

```
docs/data  ──►  extract_data_model.py  ──►  data_model_schemas/*.json
                                                    │
                                                    ▼
                             generate_data_models_1.0.py / 2.0.py
                                                    │
                            ┌───────────────────────┤
                            ▼                       ▼
             Database/Indexes/VectorStoreIndex/   data_model_schemas/
                            │
                            ▼
                    search_engine_2.0.py  ──►  templates/custom_output_schema_*.txt
                            │
                            ▼
             calculate_carbon_footprint.py  ⚠️ INCOMPLET (Future Work)
                            │
                            ▼
              decarbonization_protocol.py  (tracking + comparaison)
```

Fichiers clés : `constants.py` · `tools/` · `prompts/` · `templates/`

## ⚙️ WORKFLOWS DÉVELOPPEUR

```bash
# Setup
git clone https://github.com/satyanshu404/AI-carbon-footprint-manager
cd AI-carbon-footprint-manager
pip install -r requirements.txt         # Python 3.11+ requis


# Lancer chaque composant séparément (pas d'orchestrateur global)
streamlit run extract_data_model.py          # Étape 1 : extraction templates
streamlit run generate_data_models_2.0.py    # Étape 2 : création modèles v2 (préférer v2)
streamlit run search_engine_2.0.py           # Étape 3 : moteur de recherche RAG
streamlit run calculate_carbon_footprint.py  # Étape 4 : calculateur ⚠️ INCOMPLET
streamlit run decarbonization_protocol.py    # Étape 5 : suivi décarbonation
```

## 🔧 CONVENTIONS SPÉCIFIQUES

- Nommage : `snake_case` avec versioning explicite (`_1.0`, `_2.0`, `_2.0`)
- Agents : pattern **ReACT** (Reason → Act → Communicate) via LangChain 0.2.11
- RAG : **Self-Route Technique** — chaque requête est routée soit vers VectorStoreIndex (LlamaIndex 0.10.59) soit vers LLM long-context selon complexité
- Sorties search engine : deux formats définis dans `templates/` (`compact` ou `simple`)
- Schémas : toujours JSON dans `data_model_schemas/` (extrait par `extract_data_model.py`)
- Prompts : externalisés dans `prompts/` (ne pas hardcoder dans les scripts)
- Tools LangChain : définis dans `tools/` et injectés dans chaque agent

## 🔗 INTÉGRATIONS EXTERNES

- **OpenAI API** : LLM principal des agents ReACT
- **Google Custom Search** : `GOOGLE_API_KEY` + `GOOGLE_SEARCH_ENGINE_ID` pour l'agent search
- **LlamaIndex VectorStoreIndex** : index persisté dans `Database/Indexes/VectorStoreIndex/`
- Pas de base de données relationnelle (identifié comme Future Work dans README)

## 📚 EXEMPLES CODEBASE

**Pipeline complet** : `extract_data_model.py` → `generate_data_models_2.0.py` → `search_engine_2.0.py`
**Output schemas** : `templates/custom_output_schema_compact.txt` · `templates/custom_output_schema_simple.txt`
**Tracking modes** : `decarbonization_protocol.py` — auto / custom / side-by-side comparison
**⚠️ Feature manquante** : `calculate_carbon_footprint.py` — logique de calcul à compléter (priorité Future Work #1)