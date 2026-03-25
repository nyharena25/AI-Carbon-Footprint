#!/usr/bin/env python3
"""
Quick Setup Verification Script
Checks if OpenRouter integration is configured correctly
"""
import os
import sys

def check_env_file():
    """Check if .env file exists"""
    if os.path.exists('.env'):
        print("✅ .env file exists")
        return True
    else:
        print("❌ .env file NOT found")
        print("   Run: cp .env.example .env")
        return False

def check_dotenv_installed():
    """Check if python-dotenv is installed"""
    try:
        import dotenv
        print("✅ python-dotenv installed")
        return True
    except ImportError:
        print("❌ python-dotenv NOT installed")
        print("   Run: pip install python-dotenv")
        return False

def check_env_variables():
    """Check if required environment variables are set"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.getenv('OPENAI_API_KEY')
        base_url = os.getenv('OPENAI_BASE_URL')
        model_name = os.getenv('MODEL_NAME')
        
        print("\nEnvironment Variables:")
        print("-" * 50)
        
        if api_key:
            # Mask the key for security
            masked_key = api_key[:10] + "..." + api_key[-4:] if len(api_key) > 14 else "***"
            print(f"✅ OPENAI_API_KEY: {masked_key}")
        else:
            print("❌ OPENAI_API_KEY: NOT SET")
            print("   Add to .env: OPENAI_API_KEY=sk-or-v1-...")
        
        if base_url:
            print(f"✅ OPENAI_BASE_URL: {base_url}")
        else:
            print("⚠️  OPENAI_BASE_URL: NOT SET (will use default)")
            print("   Add to .env: OPENAI_BASE_URL=https://openrouter.ai/api/v1")
        
        if model_name:
            print(f"✅ MODEL_NAME: {model_name}")
        else:
            print("⚠️  MODEL_NAME: NOT SET (will use default: openai/gpt-4o-mini)")
        
        return bool(api_key)
    except Exception as e:
        print(f"❌ Error loading environment: {e}")
        return False

def check_config_module():
    """Check if config module loads"""
    try:
        from src.config.llm_config import select_model, TaskType, MODELS
        print(f"\n✅ Configuration module loaded")
        print(f"   Available models: {len(MODELS)}")
        
        # Test model selection
        simple_model = select_model(TaskType.SIMPLE)
        general_model = select_model(TaskType.GENERAL)
        advanced_model = select_model(TaskType.ADVANCED)
        
        print(f"\nModel Selection Test:")
        print(f"  Simple task:   {simple_model}")
        print(f"  General task:  {general_model}")
        print(f"  Advanced task: {advanced_model}")
        
        return True
    except Exception as e:
        print(f"\n❌ Configuration module error: {e}")
        return False

def check_factory_module():
    """Check if factory module loads"""
    try:
        from src.utils.llm_factory import create_chat_openai
        print("\n✅ Factory module loaded")
        return True
    except Exception as e:
        print(f"\n❌ Factory module error: {e}")
        return False

def main():
    """Run all checks"""
    print("=" * 60)
    print("OpenRouter Integration - Setup Verification")
    print("=" * 60)
    print()
    
    checks = [
        ("Environment file", check_env_file),
        ("python-dotenv package", check_dotenv_installed),
        ("Environment variables", check_env_variables),
        ("Configuration module", check_config_module),
        ("Factory module", check_factory_module),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ {name}: Error - {e}")
            results.append((name, False))
        print()
    
    # Summary
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print()
    print(f"Result: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n🎉 All checks passed! Your setup is ready.")
        print("\nNext steps:")
        print("  1. Start API: python -m uvicorn src.api.main:app --reload --port 8000")
        print("  2. Start UI:  python -m streamlit run carbon_ui.py --server.port 8502")
    else:
        print("\n⚠️  Some checks failed. Please fix the issues above.")
        print("\nQuick fixes:")
        print("  • Missing .env: cp .env.example .env")
        print("  • Missing packages: pip install -r requirements.txt")
        print("  • Missing API key: Add OPENAI_API_KEY to .env")
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())
