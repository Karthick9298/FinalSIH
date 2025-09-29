#!/usr/bin/env python3
"""
Test simulation with minimal data to isolate the issue
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

try:
    print("Testing minimal simulation...")
    from src.data_generator import SimulationEngine
    
    engine = SimulationEngine(data_path="data/inputs/")
    print("✅ Engine initialized")
    
    # Test with very short duration (1 minute simulation)
    print("🚂 Starting 1-minute test simulation...")
    events = engine.run_full_simulation(
        duration_hours=0.1,  # 6 minutes
        output_file="data/outputs/test_feed.jsonl"
    )
    
    print(f"✅ Test simulation completed! Generated {len(events)} events")
    
except Exception as e:
    print(f"❌ Error in test simulation: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
