"""
OpenRouter Usage Examples
Demonstrates various ways to use OpenRouter integration
"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()


# ══════════════════════════════════════════════════════════════════════════════
# Example 1: Basic Model Selection
# ══════════════════════════════════════════════════════════════════════════════

def example_basic_model_selection():
    """Select models based on task complexity"""
    from src.config.llm_config import select_model, TaskType
    
    print("=" * 60)
    print("Example 1: Basic Model Selection")
    print("=" * 60)
    
    # Simple task → cheap model
    simple_model = select_model(TaskType.SIMPLE)
    print(f"Simple task model: {simple_model}")
    
    # General task → balanced model
    general_model = select_model(TaskType.GENERAL)
    print(f"General task model: {general_model}")
    
    # Advanced task → powerful model
    advanced_model = select_model(TaskType.ADVANCED)
    print(f"Advanced task model: {advanced_model}")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 2: Cost-Aware Selection
# ══════════════════════════════════════════════════════════════════════════════

def example_cost_aware_selection():
    """Select models with cost constraints"""
    from src.config.llm_config import select_model, TaskType
    
    print("=" * 60)
    print("Example 2: Cost-Aware Selection")
    print("=" * 60)
    
    # Only use models costing ≤ $0.20 per 1M tokens
    budget_model = select_model(
        task_type=TaskType.GENERAL,
        max_cost_per_1m=0.20
    )
    print(f"Budget model (≤$0.20/1M): {budget_model}")
    
    # Only use models costing ≤ $0.10 per 1M tokens
    ultra_budget_model = select_model(
        task_type=TaskType.SIMPLE,
        max_cost_per_1m=0.10
    )
    print(f"Ultra-budget model (≤$0.10/1M): {ultra_budget_model}")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 3: Using the Carbon Agent
# ══════════════════════════════════════════════════════════════════════════════

def example_carbon_agent():
    """Use the carbon footprint agent with OpenRouter"""
    from src.utils.carbon_agent import run_carbon_agent
    
    print("=" * 60)
    print("Example 3: Carbon Agent Query")
    print("=" * 60)
    
    query = "Calculate emissions for 1000 kWh electricity in France"
    print(f"Query: {query}")
    print()
    
    result = run_carbon_agent(query)
    
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Answer: {result['answer']}")
        print(f"Agent: {result['agent']}")
        print(f"Latency: {result.get('latency_ms', 'N/A')} ms")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 4: Direct LLM Usage
# ══════════════════════════════════════════════════════════════════════════════

def example_direct_llm():
    """Use LLM directly with OpenRouter"""
    from src.utils.llm_factory import create_chat_openai
    
    print("=" * 60)
    print("Example 4: Direct LLM Usage")
    print("=" * 60)
    
    # Create LLM with specific model
    llm = create_chat_openai(
        model="mistralai/mistral-7b-instruct",
        temperature=0.7
    )
    
    response = llm.invoke("What is carbon footprint? Answer in one sentence.")
    print(f"Model: mistralai/mistral-7b-instruct")
    print(f"Response: {response.content}")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 5: Fallback Mechanism
# ══════════════════════════════════════════════════════════════════════════════

def example_fallback():
    """Demonstrate automatic fallback"""
    from src.utils.llm_factory import create_chat_openai_with_fallback
    
    print("=" * 60)
    print("Example 5: Automatic Fallback")
    print("=" * 60)
    
    try:
        # Try to use a model that might fail
        llm = create_chat_openai_with_fallback(
            model="openai/gpt-4o",
            max_retries=2
        )
        print("✅ Successfully created LLM (with fallback support)")
        print(f"Model: {llm.model_name}")
    except Exception as e:
        print(f"❌ All fallback attempts failed: {e}")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 6: Usage Tracking
# ══════════════════════════════════════════════════════════════════════════════

def example_usage_tracking():
    """Track token usage and costs"""
    from src.config.llm_config import usage_tracker
    from src.utils.llm_factory import create_chat_openai
    
    print("=" * 60)
    print("Example 6: Usage Tracking")
    print("=" * 60)
    
    # Make some LLM calls
    llm = create_chat_openai(model="openai/gpt-4o-mini", temperature=0)
    
    queries = [
        "What is Scope 1 emissions?",
        "What is Scope 2 emissions?",
        "What is Scope 3 emissions?",
    ]
    
    for query in queries:
        response = llm.invoke(query)
        print(f"Q: {query}")
        print(f"A: {response.content[:80]}...")
        print()
    
    # Get usage summary
    summary = usage_tracker.get_summary()
    print("Usage Summary:")
    print(f"  Total input tokens: {summary['total_input_tokens']:,}")
    print(f"  Total output tokens: {summary['total_output_tokens']:,}")
    print(f"  Estimated cost: ${summary['estimated_cost_usd']:.4f}")
    print(f"  Requests by model:")
    for model, stats in summary['requests_by_model'].items():
        print(f"    {model}: {stats['count']} requests")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 7: Multi-Model Comparison
# ══════════════════════════════════════════════════════════════════════════════

def example_multi_model_comparison():
    """Compare responses from different models"""
    from src.utils.llm_factory import create_chat_openai
    import time
    
    print("=" * 60)
    print("Example 7: Multi-Model Comparison")
    print("=" * 60)
    
    query = "Explain carbon offsetting in 20 words or less."
    
    models = [
        "mistralai/mistral-7b-instruct",
        "openai/gpt-4o-mini",
        "meta-llama/llama-3.1-8b-instruct",
    ]
    
    for model_name in models:
        try:
            llm = create_chat_openai(model=model_name, temperature=0)
            
            start = time.time()
            response = llm.invoke(query)
            latency = (time.time() - start) * 1000
            
            print(f"\nModel: {model_name}")
            print(f"Latency: {latency:.0f} ms")
            print(f"Response: {response.content}")
        except Exception as e:
            print(f"\nModel: {model_name}")
            print(f"Error: {e}")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Example 8: Environment Variable Override
# ══════════════════════════════════════════════════════════════════════════════

def example_env_override():
    """Show how environment variables control model selection"""
    from src.config.llm_config import select_model, TaskType
    
    print("=" * 60)
    print("Example 8: Environment Variable Override")
    print("=" * 60)
    
    # Check current MODEL_NAME from env
    current_model = os.getenv("MODEL_NAME", "not set")
    print(f"MODEL_NAME in .env: {current_model}")
    
    # select_model will use env MODEL_NAME if set
    selected = select_model(TaskType.GENERAL)
    print(f"Selected model: {selected}")
    
    print("\nTo override, set MODEL_NAME in .env:")
    print("  MODEL_NAME=mistralai/mistral-7b-instruct")
    print("  MODEL_NAME=openai/gpt-4o")
    print("  MODEL_NAME=anthropic/claude-3.5-sonnet")
    
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════

def main():
    """Run all examples"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 10 + "OpenRouter Integration Examples" + " " * 16 + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    # Check if API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY not set in environment")
        print("   Please set it in .env file")
        return
    
    print("✅ OPENAI_API_KEY is set")
    print(f"✅ OPENAI_BASE_URL: {os.getenv('OPENAI_BASE_URL', 'not set (using default)')}")
    print()
    
    # Run examples
    try:
        example_basic_model_selection()
        example_cost_aware_selection()
        example_env_override()
        
        # These examples make actual API calls
        print("The following examples make actual API calls (will consume tokens):")
        print("Press Enter to continue or Ctrl+C to skip...")
        input()
        
        example_direct_llm()
        example_carbon_agent()
        example_usage_tracking()
        example_multi_model_comparison()
        example_fallback()
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error running examples: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 60)
    print("Examples complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("  1. Review docs/OPENROUTER_INTEGRATION.md")
    print("  2. Experiment with different models in .env")
    print("  3. Monitor usage at https://openrouter.ai/")
    print()


if __name__ == "__main__":
    main()
