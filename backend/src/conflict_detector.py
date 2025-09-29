import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import math

class ConflictDetector:
    def __init__(self, stations_path: str = "data/inputs/stations.csv", blocks_path: str = "data/inputs/blocks.csv"):
        """Initialize conflict detector with railway network data"""
        self.stations_df = pd.read_csv(stations_path)
        self.blocks_df = pd.read_csv(blocks_path)
        
        self.stations_dict = self.stations_df.set_index('station_id').to_dict('index')
        self.blocks_dict = self.blocks_df.set_index('block_id').to_dict('index')
        
        # Track active trains and their positions
        self.active_trains = {}
        self.conflict_threshold_minutes = 5  # Minimum time gap between trains
        self.proximity_threshold_km = 10  # Distance threshold for conflict detection
        
    def update_train_position(self, event: Dict):
        """Update train position based on received event"""
        train_id = event['train_id']
        
        self.active_trains[train_id] = {
            'timestamp': datetime.fromisoformat(event['timestamp']),
            'position': event['position'],
            'current_speed': event['current_speed'],
            'train_type': event['train_type'],
            'event_type': event['event_type'],
            'delay_minutes': event.get('delay_minutes', 0),
            'current_station': event['current_station'],
            'next_station': event.get('next_station'),
            'progress': event.get('progress', 0.0),
            'block_id': event.get('block_id')
        }
    
    def calculate_distance(self, pos1: Dict, pos2: Dict) -> float:
        """Calculate distance between two positions in kilometers"""
        lat1, lon1 = pos1['latitude'], pos1['longitude']
        lat2, lon2 = pos2['latitude'], pos2['longitude']
        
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
    
    def estimate_arrival_time(self, train_data: Dict, target_station: Dict) -> Optional[datetime]:
        """Estimate when a train will arrive at a target station"""
        if not train_data['next_station'] or train_data['current_speed'] <= 0:
            return None
        
        # Calculate remaining distance to next station
        current_pos = train_data['position']
        next_station_pos = target_station
        
        distance_km = self.calculate_distance(current_pos, next_station_pos)
        
        # Account for progress if available
        if train_data.get('progress', 0) > 0:
            total_distance = distance_km / (1 - train_data['progress'])
            remaining_distance = distance_km
        else:
            remaining_distance = distance_km
        
        # Estimate time based on current speed (with some buffer for acceleration/deceleration)
        average_speed = train_data['current_speed'] * 0.8  # Account for speed variations
        
        if average_speed <= 0:
            return None
        
        time_hours = remaining_distance / average_speed
        time_minutes = time_hours * 60
        
        return train_data['timestamp'] + timedelta(minutes=time_minutes)
    
    def detect_proximity_conflicts(self) -> List[Dict]:
        """Detect trains that are too close to each other"""
        conflicts = []
        train_list = list(self.active_trains.items())
        
        for i, (train_id1, data1) in enumerate(train_list):
            for train_id2, data2 in train_list[i+1:]:
                # Skip if trains are not both moving
                if data1['event_type'] not in ['RUNNING', 'POSITION_UPDATE'] or \
                   data2['event_type'] not in ['RUNNING', 'POSITION_UPDATE']:
                    continue
                
                distance = self.calculate_distance(data1['position'], data2['position'])
                
                if distance < self.proximity_threshold_km:
                    # Determine severity based on speeds and distance
                    combined_speed = data1['current_speed'] + data2['current_speed']
                    severity = "HIGH" if distance < 5 and combined_speed > 100 else "MEDIUM"
                    
                    conflict = {
                        'conflict_id': f"PROX_{train_id1}_{train_id2}_{int(data1['timestamp'].timestamp())}",
                        'conflict_type': 'PROXIMITY',
                        'severity': severity,
                        'trains_involved': [train_id1, train_id2],
                        'distance_km': round(distance, 2),
                        'detection_time': datetime.now().isoformat(),
                        'details': {
                            'train1': {
                                'id': train_id1,
                                'type': data1['train_type'],
                                'speed': data1['current_speed'],
                                'position': data1['position'],
                                'station': data1['current_station']['name']
                            },
                            'train2': {
                                'id': train_id2,
                                'type': data2['train_type'],
                                'speed': data2['current_speed'],
                                'position': data2['position'],
                                'station': data2['current_station']['name']
                            }
                        },
                        'risk_factors': {
                            'closing_speed': combined_speed,
                            'time_to_collision_minutes': (distance / (combined_speed / 60)) if combined_speed > 0 else float('inf')
                        }
                    }
                    conflicts.append(conflict)
        
        return conflicts
    
    def detect_station_conflicts(self) -> List[Dict]:
        """Detect potential conflicts at stations (platform occupation, timing)"""
        conflicts = []
        station_arrivals = {}
        
        # Group trains by their next station
        for train_id, data in self.active_trains.items():
            if data.get('next_station') and data['event_type'] in ['RUNNING', 'POSITION_UPDATE']:
                next_station_id = data['next_station'].get('station_id')
                if next_station_id:
                    if next_station_id not in station_arrivals:
                        station_arrivals[next_station_id] = []
                    
                    # Estimate arrival time
                    station_info = self.stations_dict.get(next_station_id, {})
                    eta = self.estimate_arrival_time(data, {
                        'latitude': station_info.get('latitude', 0),
                        'longitude': station_info.get('longitude', 0)
                    })
                    
                    if eta:
                        station_arrivals[next_station_id].append({
                            'train_id': train_id,
                            'train_data': data,
                            'eta': eta
                        })
        
        # Check for conflicts at each station
        for station_id, arrivals in station_arrivals.items():
            if len(arrivals) < 2:
                continue
            
            # Sort by ETA
            arrivals.sort(key=lambda x: x['eta'])
            station_info = self.stations_dict.get(station_id, {})
            
            for i in range(len(arrivals) - 1):
                arrival1 = arrivals[i]
                arrival2 = arrivals[i + 1]
                
                time_gap = (arrival2['eta'] - arrival1['eta']).total_seconds() / 60
                
                if time_gap < self.conflict_threshold_minutes:
                    # Check if both trains need platforms
                    priority1 = self.get_train_priority(arrival1['train_data']['train_type'])
                    priority2 = self.get_train_priority(arrival2['train_data']['train_type'])
                    
                    severity = "HIGH" if time_gap < 2 else "MEDIUM"
                    
                    conflict = {
                        'conflict_id': f"STATION_{station_id}_{arrival1['train_id']}_{arrival2['train_id']}",
                        'conflict_type': 'STATION_TIMING',
                        'severity': severity,
                        'station': {
                            'id': station_id,
                            'name': station_info.get('name', f'Station {station_id}'),
                            'platforms': station_info.get('platforms', 1)
                        },
                        'trains_involved': [arrival1['train_id'], arrival2['train_id']],
                        'time_gap_minutes': round(time_gap, 1),
                        'detection_time': datetime.now().isoformat(),
                        'details': {
                            'train1': {
                                'id': arrival1['train_id'],
                                'type': arrival1['train_data']['train_type'],
                                'eta': arrival1['eta'].isoformat(),
                                'priority': priority1,
                                'delay': arrival1['train_data']['delay_minutes']
                            },
                            'train2': {
                                'id': arrival2['train_id'],
                                'type': arrival2['train_data']['train_type'],
                                'eta': arrival2['eta'].isoformat(),
                                'priority': priority2,
                                'delay': arrival2['train_data']['delay_minutes']
                            }
                        }
                    }
                    conflicts.append(conflict)
        
        return conflicts
    
    def detect_block_conflicts(self) -> List[Dict]:
        """Detect conflicts on single-track blocks"""
        conflicts = []
        block_occupancy = {}
        
        # Group trains by blocks they're currently on
        for train_id, data in self.active_trains.items():
            if data.get('block_id') and data['event_type'] in ['RUNNING', 'POSITION_UPDATE']:
                block_id = data['block_id']
                if block_id not in block_occupancy:
                    block_occupancy[block_id] = []
                block_occupancy[block_id].append((train_id, data))
        
        # Check for conflicts in each block
        for block_id, trains in block_occupancy.items():
            if len(trains) > 1:
                block_info = self.blocks_dict.get(block_id, {})
                
                # If it's a single-track block (not bidirectional), this is a conflict
                if not block_info.get('is_bidirectional', True):
                    conflict = {
                        'conflict_id': f"BLOCK_{block_id}_{len(trains)}trains",
                        'conflict_type': 'BLOCK_OCCUPATION',
                        'severity': 'HIGH',
                        'block': {
                            'id': block_id,
                            'length': block_info.get('length', 0),
                            'speed_limit': block_info.get('speed_limit', 0),
                            'is_bidirectional': block_info.get('is_bidirectional', False)
                        },
                        'trains_involved': [train_id for train_id, _ in trains],
                        'detection_time': datetime.now().isoformat(),
                        'details': {
                            f'train_{i+1}': {
                                'id': train_id,
                                'type': data['train_type'],
                                'speed': data['current_speed'],
                                'progress': data.get('progress', 0)
                            } for i, (train_id, data) in enumerate(trains)
                        }
                    }
                    conflicts.append(conflict)
        
        return conflicts
    
    def get_train_priority(self, train_type: str) -> int:
        """Get priority score for train type (higher = more priority)"""
        priorities = {
            'EXPRESS': 3,
            'PASSENGER': 2,
            'FREIGHT': 1
        }
        return priorities.get(train_type, 1)
    
    def detect_all_conflicts(self) -> List[Dict]:
        """Detect all types of conflicts"""
        all_conflicts = []
        
        # Detect different types of conflicts
        proximity_conflicts = self.detect_proximity_conflicts()
        station_conflicts = self.detect_station_conflicts()
        block_conflicts = self.detect_block_conflicts()
        
        all_conflicts.extend(proximity_conflicts)
        all_conflicts.extend(station_conflicts)
        all_conflicts.extend(block_conflicts)
        
        # Sort by severity (HIGH first)
        severity_order = {'HIGH': 3, 'MEDIUM': 2, 'LOW': 1}
        all_conflicts.sort(key=lambda x: severity_order.get(x['severity'], 0), reverse=True)
        
        return all_conflicts
    
    def cleanup_inactive_trains(self, max_age_minutes: int = 30):
        """Remove trains that haven't been updated recently"""
        current_time = datetime.now()
        trains_to_remove = []
        
        for train_id, data in self.active_trains.items():
            age_minutes = (current_time - data['timestamp']).total_seconds() / 60
            if age_minutes > max_age_minutes:
                trains_to_remove.append(train_id)
        
        for train_id in trains_to_remove:
            del self.active_trains[train_id]
        
        if trains_to_remove:
            print(f"🧹 Cleaned up {len(trains_to_remove)} inactive trains")

if __name__ == "__main__":
    # Test conflict detector
    detector = ConflictDetector()
    
    # Simulate some test events
    test_events = [
        {
            'timestamp': datetime.now().isoformat(),
            'train_id': 'T001',
            'event_type': 'POSITION_UPDATE',
            'train_type': 'EXPRESS',
            'current_speed': 120,
            'position': {'latitude': 28.6436, 'longitude': 77.2088},
            'current_station': {'station_id': 1, 'name': 'New Delhi', 'short_code': 'NDLS'},
            'next_station': {'station_id': 11, 'name': 'Kanpur Central', 'short_code': 'CNB'},
            'progress': 0.3
        },
        {
            'timestamp': datetime.now().isoformat(),
            'train_id': 'T002',
            'event_type': 'POSITION_UPDATE',
            'train_type': 'FREIGHT',
            'current_speed': 80,
            'position': {'latitude': 28.7436, 'longitude': 77.3088},
            'current_station': {'station_id': 2, 'name': 'Mumbai Central', 'short_code': 'BCT'},
            'next_station': {'station_id': 11, 'name': 'Kanpur Central', 'short_code': 'CNB'},
            'progress': 0.5
        }
    ]
    
    for event in test_events:
        detector.update_train_position(event)
    
    conflicts = detector.detect_all_conflicts()
    print(f"🚨 Detected {len(conflicts)} conflicts")
    
    for conflict in conflicts:
        print(f"  - {conflict['conflict_type']}: {conflict['severity']} severity")
        print(f"    Trains: {conflict['trains_involved']}")
