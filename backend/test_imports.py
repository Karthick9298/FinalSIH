#!/usr/bin/env python3
"""
Test script to isolate import issues
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

try:
    print("Testing pandas import...")
    import pandas as pd
    print("✅ Pandas imported successfully")
    
    print("Testing numpy import...")
    import numpy as np
    print("✅ Numpy imported successfully")
    
    print("Testing data_generator import...")
    from src.data_generator import SimulationEngine
    print("✅ SimulationEngine imported successfully")
    
    print("Testing engine initialization...")
    engine = SimulationEngine(data_path="data/inputs/")
    print("✅ SimulationEngine initialized successfully")
    
    print("Testing CSV file reading...")
    engine.stations_df = pd.read_csv("data/inputs/stations.csv")
    print(f"✅ Stations CSV loaded: {len(engine.stations_df)} stations")
    
    engine.blocks_df = pd.read_csv("data/inputs/blocks.csv")
    print(f"✅ Blocks CSV loaded: {len(engine.blocks_df)} blocks")
    
    engine.trains_df = pd.read_csv("data/inputs/trains.csv")
    print(f"✅ Trains CSV loaded: {len(engine.trains_df)} trains")
    
    print("All imports and initialization successful!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
