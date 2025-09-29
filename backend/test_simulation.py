#!/usr/bin/env python3
"""
Test script to debug the railway simulation issue
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

try:
    print("🔍 Testing imports...")
    from src.data_generator import SimulationEngine
    print("✅ SimulationEngine imported successfully")
    
    print("🔍 Testing data generation...")
    engine = SimulationEngine(data_path="data/inputs/")
    print("✅ SimulationEngine initialized")
    
    print("🔍 Testing simulation run...")
    events = engine.run_full_simulation(duration_hours=1, output_file="data/outputs/test_feed.jsonl")
    print(f"✅ Simulation completed successfully! Generated {len(events)} events")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
