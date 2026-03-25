#!/usr/bin/env python3
"""
Migration Script: Update Agent Files to Use OpenRouter
Automatically updates all agent files to use the new llm_factory
"""
import os
import re
from pathlib import Path


AGENT_FILES = [
    "extract_data_model.py",
    "generate_data_models_2.0.py",
    "search_engine_2.0.py",
    "decarbonization_protocol.py",
]


def update_agent_file(filepath: str) -> bool:
    """Update a single agent file to use llm_factory"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Pattern 1: Replace direct ChatOpenAI initialization
        pattern1 = r'llm = ChatOpenAI\(model=constants\.Constants\.MODEL_NAME\)\.bind\(functions=functions\)'
        replacement1 = '''# Use factory for OpenRouter support
        try:
            from src.utils.llm_factory import create_chat_openai
            llm = create_chat_openai(model=constants.Constants.MODEL_NAME).bind(functions=functions)
        except ImportError:
            # Fallback for standalone usage
            llm = ChatOpenAI(model=constants.Constants.MODEL_NAME).bind(functions=functions)'''
        
        content = re.sub(pattern1, replacement1, content)
        
        # Pattern 2: Replace ChatOpenAI with temperature
        pattern2 = r'llm = ChatOpenAI\(model=([^,]+),\s*temperature=([^)]+)\)'
        replacement2 = r'''# Use factory for OpenRouter support
        try:
            from src.utils.llm_factory import create_chat_openai
            llm = create_chat_openai(model=\1, temperature=\2)
        except ImportError:
            llm = ChatOpenAI(model=\1, temperature=\2)'''
        
        content = re.sub(pattern2, replacement2, content)
        
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Updated: {filepath}")
            return True
        else:
            print(f"⏭️  Skipped (no changes needed): {filepath}")
            return False
    
    except Exception as e:
        print(f"❌ Error updating {filepath}: {e}")
        return False


def main():
    """Main migration function"""
    print("=" * 60)
    print("OpenRouter Migration Script")
    print("=" * 60)
    print()
    
    # Get project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    updated_count = 0
    
    # Update agent files
    print("Updating agent files...")
    for filename in AGENT_FILES:
        filepath = project_root / filename
        if filepath.exists():
            if update_agent_file(str(filepath)):
                updated_count += 1
        else:
            print(f"⚠️  File not found: {filepath}")
    
    print()
    print("=" * 60)
    print(f"Migration complete! Updated {updated_count} files.")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Update your .env file with OpenRouter configuration")
    print("2. Test the application: python -m pytest tests/")
    print("3. Review docs/OPENROUTER_INTEGRATION.md for details")
    print()


if __name__ == "__main__":
    main()
