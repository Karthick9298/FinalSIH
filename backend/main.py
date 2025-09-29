#!/usr/bin/env python3
"""
Railway Traffic Control System - Main Entry Point
This script orchestrates the complete railway simulation and control system.
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

from src.data_generator import SimulationEngine
from replay_server import app
import uvicorn

def generate_simulation_data(duration_hours: int = 3):
    """Generate simulation data"""
    print("🏗️ Generating railway simulation data...")
    
    try:
        engine = SimulationEngine(data_path="data/inputs/")
        events = engine.run_full_simulation(
            duration_hours=duration_hours,
            output_file="data/outputs/live_feed.jsonl"
        )
        
        print(f"✅ Generated {len(events)} events for {duration_hours} hours of simulation")
        return len(events)
    
    except Exception as e:
        print(f"❌ Error generating simulation data: {e}")
        import traceback
        traceback.print_exc()
        return 0

def start_replay_server(host: str = "0.0.0.0", port: int = 8000):
    """Start the WebSocket replay server"""
    print(f"🚀 Starting Railway Traffic Control Server on {host}:{port}")
    
    uvicorn.run(
        "replay_server:app",
        host=host,
        port=port,
        log_level="info",
        reload=False
    )

def main():
    """Main function with CLI interface"""
    parser = argparse.ArgumentParser(
        description="Railway Traffic Control System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py generate --duration 3        # Generate 3 hours of simulation data
  python main.py serve --port 8000           # Start server on port 8000
  python main.py run --duration 2 --port 8080 # Generate data and start server
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Generate command
    gen_parser = subparsers.add_parser('generate', help='Generate simulation data')
    gen_parser.add_argument('--duration', type=int, default=3, 
                           help='Simulation duration in hours (default: 3)')
    
    # Serve command
    serve_parser = subparsers.add_parser('serve', help='Start WebSocket server')
    serve_parser.add_argument('--host', default='0.0.0.0', 
                             help='Server host (default: 0.0.0.0)')
    serve_parser.add_argument('--port', type=int, default=8000, 
                             help='Server port (default: 8000)')
    
    # Run command (generate + serve)
    run_parser = subparsers.add_parser('run', help='Generate data and start server')
    run_parser.add_argument('--duration', type=int, default=3, 
                           help='Simulation duration in hours (default: 3)')
    run_parser.add_argument('--host', default='0.0.0.0', 
                           help='Server host (default: 0.0.0.0)')
    run_parser.add_argument('--port', type=int, default=8000, 
                           help='Server port (default: 8000)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Ensure data directories exist
    os.makedirs("data/inputs", exist_ok=True)
    os.makedirs("data/outputs", exist_ok=True)
    
    try:
        if args.command == 'generate':
            generate_simulation_data(args.duration)
            
        elif args.command == 'serve':
            start_replay_server(args.host, args.port)
            
        elif args.command == 'run':
            # First generate data
            event_count = generate_simulation_data(args.duration)
            
            if event_count > 0:
                print("\n" + "="*60)
                print("🎯 Data generation complete!")
                print("🌐 Starting WebSocket server...")
                print(f"📡 Connect frontend to: ws://localhost:{args.port}/ws")
                print("="*60 + "\n")
                
                # Then start server
                start_replay_server(args.host, args.port)
            else:
                print("❌ Failed to generate simulation data")
                sys.exit(1)
    
    except KeyboardInterrupt:
        print("\n🛑 Shutting down Railway Traffic Control System...")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("""
🚂 Railway Traffic Control System
==================================
Backend Simulation & AI Controller
==================================
    """)
    main()
