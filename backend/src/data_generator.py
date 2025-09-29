import pandas as pd
import numpy as np
import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import math

class SimulationEngine:
    def __init__(self, data_path: str = "data/inputs/"):
        """Initialize simulation engine with input data"""
        self.data_path = data_path
        self.stations_df = pd.read_csv(f"{data_path}stations.csv")
        self.blocks_df = pd.read_csv(f"{data_path}blocks.csv")
        self.trains_df = pd.read_csv(f"{data_path}trains.csv")
        
        # Create lookup dictionaries
        self.stations_dict = self.stations_df.set_index('station_id').to_dict('index')
        self.blocks_dict = self.blocks_df.set_index('block_id').to_dict('index')
        
        # Track train states
        self.train_states = {}
        self.simulation_start = datetime.now()
        
    def parse_route(self, route_str: str) -> List[int]:
        """Parse route string to list of station IDs"""
        return [int(x) for x in route_str.split(',')]
    
    def get_block_between_stations(self, from_station: int, to_station: int) -> Dict:
        """Find block between two stations"""
        for _, block in self.blocks_dict.items():
            if ((block['start_station'] == from_station and block['end_station'] == to_station) or
                (block['is_bidirectional'] and block['start_station'] == to_station and block['end_station'] == from_station)):
                return block
        return None
    
    def calculate_travel_time(self, block: Dict, train_speed: float) -> float:
        """Calculate travel time for a block"""
        if not block:
            return 60  # Default 1 minute if block not found
        
        distance = block['length']  # km
        speed = min(train_speed, block['speed_limit'])  # km/h
        time_hours = distance / speed
        return time_hours * 60  # Convert to minutes
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two coordinates in km"""
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def interpolate_position(self, start_station: Dict, end_station: Dict, progress: float) -> Tuple[float, float]:
        """Interpolate train position between two stations"""
        lat = start_station['latitude'] + (end_station['latitude'] - start_station['latitude']) * progress
        lon = start_station['longitude'] + (end_station['longitude'] - start_station['longitude']) * progress
        return lat, lon
    
    def initialize_train_states(self):
        """Initialize all train states at simulation start"""
        for _, train in self.trains_df.iterrows():
            route = self.parse_route(train['route'])
            stops = self.parse_route(train['stops'])
            
            # Add some randomness to departure times (0-30 minutes delay)
            departure_delay = random.randint(0, 30)
            
            self.train_states[train['train_id']] = {
                'route': route,
                'stops': stops,
                'current_stop_index': 0,
                'current_block_progress': 0.0,
                'departure_time': self.simulation_start + timedelta(minutes=departure_delay),
                'current_speed': 0,
                'max_speed': train['max_speed'],
                'type': train['type'],
                'status': 'SCHEDULED',
                'delay_minutes': 0,
                'last_update': self.simulation_start,
                'acceleration': train['acceleration'],
                'braking_rate': train['braking_rate']
            }
    
    def generate_event(self, train_id: str, event_type: str, timestamp: datetime, **kwargs) -> Dict:
        """Generate a train event"""
        train_state = self.train_states[train_id]
        current_station_id = train_state['route'][train_state['current_stop_index']]
        current_station = self.stations_dict[current_station_id]
        
        event = {
            'timestamp': timestamp.isoformat(),
            'train_id': train_id,
            'event_type': event_type,
            'train_type': train_state['type'],
            'current_speed': train_state['current_speed'],
            'max_speed': train_state['max_speed'],
            'delay_minutes': train_state['delay_minutes'],
            'current_station': {
                'station_id': current_station_id,
                'name': current_station['name'],
                'short_code': current_station['short_code']
            },
            'position': {
                'latitude': current_station['latitude'],
                'longitude': current_station['longitude']
            }
        }
        
        # Add event-specific data
        event.update(kwargs)
        return event
    
    def run_full_simulation(self, duration_hours: int = 3, output_file: str = "data/outputs/live_feed.jsonl"):
        """Run complete 3-hour simulation"""
        print(f"🚂 Starting {duration_hours}-hour railway simulation...")
        
        self.initialize_train_states()
        events = []
        
        # Simulation time step (1 minute intervals)
        time_step = timedelta(minutes=1)
        current_time = self.simulation_start
        end_time = self.simulation_start + timedelta(hours=duration_hours)
        
        while current_time < end_time:
            # Process each train
            for train_id, state in self.train_states.items():
                
                # Check if train should depart
                if state['status'] == 'SCHEDULED' and current_time >= state['departure_time']:
                    state['status'] = 'DEPARTED'
                    state['current_speed'] = random.uniform(30, state['max_speed'] * 0.6)
                    
                    event = self.generate_event(
                        train_id, 'DEPARTURE', current_time,
                        platform=random.randint(1, 8),
                        next_station=self.stations_dict[state['route'][1]]['name'] if len(state['route']) > 1 else None
                    )
                    events.append(event)
                
                elif state['status'] in ['DEPARTED', 'RUNNING']:
                    # Train is moving
                    if state['current_stop_index'] < len(state['route']) - 1:
                        current_station_id = state['route'][state['current_stop_index']]
                        next_station_id = state['route'][state['current_stop_index'] + 1]
                        
                        current_station = self.stations_dict[current_station_id]
                        next_station = self.stations_dict[next_station_id]
                        
                        # Get block info
                        block = self.get_block_between_stations(current_station_id, next_station_id)
                        if block:
                            # Calculate progress
                            travel_time = self.calculate_travel_time(block, state['max_speed'])
                            progress_per_minute = 1.0 / travel_time
                            
                            state['current_block_progress'] += progress_per_minute
                            
                            # Update speed based on train type and conditions
                            if state['type'] == 'EXPRESS':
                                target_speed = min(state['max_speed'], block['speed_limit'])
                                speed_variation = random.uniform(0.9, 1.0)
                            elif state['type'] == 'FREIGHT':
                                target_speed = min(state['max_speed'], block['speed_limit'] * 0.7)
                                speed_variation = random.uniform(0.8, 0.95)
                            else:  # PASSENGER
                                target_speed = min(state['max_speed'], block['speed_limit'] * 0.85)
                                speed_variation = random.uniform(0.85, 0.98)
                            
                            state['current_speed'] = target_speed * speed_variation
                            
                            # Add random delays
                            if random.random() < 0.05:  # 5% chance of delay
                                delay = random.randint(1, 10)
                                state['delay_minutes'] += delay
                            
                            # Interpolate position
                            if state['current_block_progress'] < 1.0:
                                lat, lon = self.interpolate_position(
                                    current_station, next_station, state['current_block_progress']
                                )
                                
                                state['status'] = 'RUNNING'
                                
                                # Generate position update
                                event = self.generate_event(
                                    train_id, 'POSITION_UPDATE', current_time,
                                    next_station={
                                        'station_id': next_station_id,
                                        'name': next_station['name'],
                                        'short_code': next_station['short_code']
                                    },
                                    progress=state['current_block_progress'],
                                    position={
                                        'latitude': lat,
                                        'longitude': lon
                                    },
                                    block_id=block['block_id'] if 'block_id' in block else None
                                )
                                events.append(event)
                            
                            else:
                                # Arrived at next station
                                state['current_stop_index'] += 1
                                state['current_block_progress'] = 0.0
                                state['current_speed'] = 0
                                state['status'] = 'ARRIVED'
                                
                                # Check if this is a scheduled stop
                                if next_station_id in state['stops']:
                                    stop_duration = random.randint(2, 10)  # 2-10 minutes stop
                                    
                                    event = self.generate_event(
                                        train_id, 'ARRIVAL', current_time,
                                        platform=random.randint(1, next_station['platforms']),
                                        stop_duration=stop_duration,
                                        is_scheduled_stop=True,
                                        position={
                                            'latitude': next_station['latitude'],
                                            'longitude': next_station['longitude']
                                        }
                                    )
                                    events.append(event)
                                else:
                                    # Just passing through
                                    state['status'] = 'DEPARTED'
                                    state['current_speed'] = random.uniform(20, state['max_speed'] * 0.5)
                    
                    else:
                        # Reached final destination
                        if state['status'] != 'COMPLETED':
                            state['status'] = 'COMPLETED'
                            final_station = self.stations_dict[state['route'][-1]]
                            
                            event = self.generate_event(
                                train_id, 'ARRIVAL', current_time,
                                platform=random.randint(1, final_station['platforms']),
                                is_final_destination=True,
                                position={
                                    'latitude': final_station['latitude'],
                                    'longitude': final_station['longitude']
                                }
                            )
                            events.append(event)
            
            current_time += time_step
        
        # Write events to JSONL file
        print(f"💾 Writing {len(events)} events to {output_file}")
        
        with open(output_file, 'w') as f:
            for event in events:
                f.write(json.dumps(event) + '\n')
        
        print(f"✅ Simulation complete! Generated {len(events)} events over {duration_hours} hours")
        
        # Print summary stats
        train_types = {}
        event_types = {}
        for event in events:
            train_types[event['train_type']] = train_types.get(event['train_type'], 0) + 1
            event_types[event['event_type']] = event_types.get(event['event_type'], 0) + 1
        
        print("\n📊 Simulation Summary:")
        print(f"Train Events by Type: {dict(train_types)}")
        print(f"Event Types: {dict(event_types)}")
        
        return events

if __name__ == "__main__":
    engine = SimulationEngine()
    events = engine.run_full_simulation(duration_hours=3)
