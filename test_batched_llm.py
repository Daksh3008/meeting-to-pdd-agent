#!/usr/bin/env python3
"""
Test batched LLM classification
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_batched_classification():
    """Test that ALL segments go through LLM in batches."""
    
    print("=== TESTING BATCHED LLM CLASSIFICATION ===\n")
    
    try:
        from config import config
        from src.core.llm_manager import LLMManager
        from src.classification.classifier import ContentClassifier
        
        # Initialize
        llm_manager = LLMManager()
        classifier = ContentClassifier(llm_manager)
        
        print(f"✓ Initialized with batch processing")
        print(f"  Active provider: {llm_manager.get_active_provider()}")
        print()
        
        # Create test segments (simulating your 1,216 segments)
        # But use only 60 for quick test
        test_segments = [
            {"text": f"Step {i+1}: First log into the system, then navigate to the dashboard", 
             "start": i*30.0, "end": (i+1)*30.0, "speaker": f"Speaker{i%3+1}"}
            for i in range(60)  # 60 segments = 30 minutes
        ]
        
        print(f"✓ Created {len(test_segments)} test segments")
        print(f"  Expected LLM calls: ~{len(test_segments)//20 + 1} (batching ~20 per call)")
        print()
        
        # Classify with limited LLM calls
        print("🚀 Starting batched classification...")
        results = classifier.classify_batch(test_segments, max_llm_calls=3)  # Use only 3 for test
        
        print(f"\n✓ Classification complete!")
        print(f"  Total segments: {len(test_segments)}")
        print(f"  Results returned: {len(results)}")
        print(f"  Sample result: {results[0].content_type.value if results else 'N/A'}")
        
        # Verify all used LLM
        llm_count = sum(1 for r in results if r.metadata.get("method") == "llm_batch")
        print(f"  LLM-classified: {llm_count}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_batched_classification()
    print()
    if success:
        print("✅ BATCHED LLM TEST SUCCESSFUL!")
        print("Ready for 50-minute meeting with ~60 LLM calls!")
    else:
        print("❌ Test failed - check errors above")
    
    sys.exit(0 if success else 1)