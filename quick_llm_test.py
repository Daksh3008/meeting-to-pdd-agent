#!/usr/bin/env python3
"""
Quick LLM diagnostic test
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def quick_llm_test():
    """Quick LLM status check."""
    
    print("=== LLM QUICK DIAGNOSTIC ===\n")
    
    try:
        from config import config
        from src.core.llm_manager import LLMManager
        
        print("Configuration Status:")
        print(f"  Groq Configured: {config.is_groq_configured}")
        print(f"  Gemini Configured: {config.is_gemini_configured}")
        print(f"  Any LLM Configured: {config.is_any_llm_configured}")
        print()
        
        if not config.is_any_llm_configured:
            print("ERROR: No LLM providers configured!")
            return False
        
        print("Initializing LLM Manager...")
        llm_manager = LLMManager(
            groq_api_key=config.groq_api_key if config.is_groq_configured else None,
            groq_model=config.groq_model,
            google_api_key=config.google_api_key if config.is_gemini_configured else None,
            gemini_model=config.gemini_model,
            fallback_chain=config.fallback_chain,
            timeout=config.llm_timeout,
        )
        
        print(f"Available Providers: {list(llm_manager.providers.keys())}")
        print(f"Active Provider: {llm_manager.get_active_provider()}")
        print(f"Healthy: {llm_manager.is_healthy()}")
        print()
        
        # Test quick request
        print("Testing quick LLM request...")
        try:
            response = llm_manager.generate(
                prompt="Say 'Hello LLM Working!' in exactly those words.",
                temperature=0.1,
                max_tokens=20,
            )
            print(f"Response: {response}")
            print("SUCCESS: LLMs are working!")
            return True
            
        except Exception as e:
            print(f"ERROR: LLM request failed: {e}")
            return False
            
    except Exception as e:
        print(f"DIAGNOSTIC ERROR: {e}")
        return False

if __name__ == "__main__":
    success = quick_llm_test()
    print()
    if success:
        print("=== LLM STATUS: WORKING ===")
    else:
        print("=== LLM STATUS: NOT WORKING ===")
        print("Check your API keys in .env file!")
    
    sys.exit(0 if success else 1)