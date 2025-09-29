from ortools.sat.python import cp_model
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import math

class TrainScheduleOptimizer:
    def __init__(self):
        """Initialize the CP-SAT optimizer for train scheduling"""
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        
        # Optimization parameters
        self.time_horizon_minutes = 180  # 3 hours
        self.min_gap_between_trains = 5  # minutes
        self.max_delay_penalty = 100
        self.priority_weights = {
            'EXPRESS': 3,
            'PASSENGER': 2,
            'FREIGHT': 1
        }
    
    def create_optimization_model(self, conflicts: List[Dict], active_trains: Dict) -> Dict:
        """Create optimization model to resolve conflicts"""
        if not conflicts:
            return {'status': 'NO_CONFLICTS', 'recommendations': []}
        
        recommendations = []
        
        for conflict in conflicts:
            if conflict['conflict_type'] == 'PROXIMITY':
                rec = self.resolve_proximity_conflict(conflict, active_trains)
            elif conflict['conflict_type'] == 'STATION_TIMING':
                rec = self.resolve_station_conflict(conflict, active_trains)
            elif conflict['conflict_type'] == 'BLOCK_OCCUPATION':
                rec = self.resolve_block_conflict(conflict, active_trains)
            else:
                continue
            
            if rec:
                recommendations.extend(rec)
        
        return {
            'status': 'OPTIMIZED',
            'recommendations': recommendations,
            'total_conflicts_resolved': len(conflicts),
            'optimization_time': datetime.now().isoformat()
        }
    
    def resolve_proximity_conflict(self, conflict: Dict, active_trains: Dict) -> List[Dict]:
        """Resolve proximity conflicts between trains"""
        recommendations = []
        train_ids = conflict['trains_involved']
        
        if len(train_ids) != 2:
            return recommendations
        
        train1_id, train2_id = train_ids
        train1_data = conflict['details']['train1']
        train2_data = conflict['details']['train2']
        
        # Determine which train should slow down/stop based on priority
        train1_priority = self.priority_weights.get(train1_data['type'], 1)
        train2_priority = self.priority_weights.get(train2_data['type'], 1)
        
        # Lower priority train should give way
        if train1_priority < train2_priority:
            action_train = train1_id
            action_train_data = train1_data
            priority_train = train2_id
        elif train2_priority < train1_priority:
            action_train = train2_id
            action_train_data = train2_data
            priority_train = train1_id
        else:
            # Same priority - slower train should slow down more
            if train1_data['speed'] <= train2_data['speed']:
                action_train = train1_id
                action_train_data = train1_data
                priority_train = train2_id
            else:
                action_train = train2_id
                action_train_data = train2_data
                priority_train = train1_id
        
        # Calculate recommended action
        distance = conflict['distance_km']
        time_to_collision = conflict['risk_factors']['time_to_collision_minutes']
        
        if distance < 3:  # Very close
            recommendation = {
                'recommendation_id': f"REC_PROX_{conflict['conflict_id']}",
                'type': 'EMERGENCY_STOP',
                'priority': 'CRITICAL',
                'train_id': action_train,
                'action': 'STOP',
                'reason': f'Emergency stop due to proximity conflict with {priority_train}',
                'details': {
                    'current_speed': action_train_data['speed'],
                    'target_speed': 0,
                    'duration_minutes': 10,
                    'distance_to_conflict': distance,
                    'estimated_delay': 12
                },
                'conflict_id': conflict['conflict_id'],
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(minutes=15)).isoformat()
            }
        elif distance < 8:  # Moderately close
            new_speed = max(20, action_train_data['speed'] * 0.3)
            recommendation = {
                'recommendation_id': f"REC_PROX_{conflict['conflict_id']}",
                'type': 'SPEED_REDUCTION',
                'priority': 'HIGH',
                'train_id': action_train,
                'action': 'REDUCE_SPEED',
                'reason': f'Reduce speed due to proximity to {priority_train}',
                'details': {
                    'current_speed': action_train_data['speed'],
                    'target_speed': new_speed,
                    'duration_minutes': 15,
                    'distance_to_conflict': distance,
                    'estimated_delay': 8
                },
                'conflict_id': conflict['conflict_id'],
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(minutes=20)).isoformat()
            }
        else:  # Further apart but still concerning
            new_speed = max(40, action_train_data['speed'] * 0.6)
            recommendation = {
                'recommendation_id': f"REC_PROX_{conflict['conflict_id']}",
                'type': 'SPEED_ADJUSTMENT',
                'priority': 'MEDIUM',
                'train_id': action_train,
                'action': 'ADJUST_SPEED',
                'reason': f'Maintain safe distance from {priority_train}',
                'details': {
                    'current_speed': action_train_data['speed'],
                    'target_speed': new_speed,
                    'duration_minutes': 10,
                    'distance_to_conflict': distance,
                    'estimated_delay': 5
                },
                'conflict_id': conflict['conflict_id'],
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(minutes=25)).isoformat()
            }
        
        recommendations.append(recommendation)
        return recommendations
    
    def resolve_station_conflict(self, conflict: Dict, active_trains: Dict) -> List[Dict]:
        """Resolve station timing conflicts"""
        recommendations = []
        train_ids = conflict['trains_involved']
        
        if len(train_ids) != 2:
            return recommendations
        
        train1_data = conflict['details']['train1']
        train2_data = conflict['details']['train2']
        
        # Determine priority
        if train1_data['priority'] > train2_data['priority']:
            delay_train = train_ids[1]
            delay_train_data = train2_data
            priority_train = train_ids[0]
        elif train2_data['priority'] > train1_data['priority']:
            delay_train = train_ids[0]
            delay_train_data = train1_data
            priority_train = train_ids[1]
        else:
            # Same priority - delay the train with less existing delay
            if train1_data['delay'] <= train2_data['delay']:
                delay_train = train_ids[0]
                delay_train_data = train1_data
                priority_train = train_ids[1]
            else:
                delay_train = train_ids[1]
                delay_train_data = train2_data
                priority_train = train_ids[0]
        
        # Calculate optimal delay
        time_gap = conflict['time_gap_minutes']
        required_delay = self.min_gap_between_trains - time_gap + 2  # Add buffer
        
        # Check platform availability
        station_platforms = conflict['station']['platforms']
        
        if station_platforms > 1:
            # Multiple platforms available - suggest platform assignment
            recommendation = {
                'recommendation_id': f"REC_PLAT_{conflict['conflict_id']}",
                'type': 'PLATFORM_ASSIGNMENT',
                'priority': 'MEDIUM',
                'train_id': delay_train,
                'action': 'ASSIGN_PLATFORM',
                'reason': f'Alternative platform assignment to avoid conflict with {priority_train}',
                'details': {
                    'current_eta': delay_train_data['eta'],
                    'suggested_platform': 'alternative',
                    'station_name': conflict['station']['name'],
                    'estimated_delay': 2
                },
                'conflict_id': conflict['conflict_id'],
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(minutes=30)).isoformat()
            }
        else:
            # Single platform - delay required
            recommendation = {
                'recommendation_id': f"REC_DELAY_{conflict['conflict_id']}",
                'type': 'ARRIVAL_DELAY',
                'priority': 'HIGH',
                'train_id': delay_train,
                'action': 'DELAY_ARRIVAL',
                'reason': f'Delay arrival to avoid platform conflict with {priority_train}',
                'details': {
                    'current_eta': delay_train_data['eta'],
                    'recommended_delay_minutes': max(required_delay, 5),
                    'station_name': conflict['station']['name'],
                    'new_eta': (datetime.fromisoformat(delay_train_data['eta']) + 
                              timedelta(minutes=max(required_delay, 5))).isoformat()
                },
                'conflict_id': conflict['conflict_id'],
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(minutes=45)).isoformat()
            }
        
        recommendations.append(recommendation)
        return recommendations
    
    def resolve_block_conflict(self, conflict: Dict, active_trains: Dict) -> List[Dict]:
        """Resolve block occupation conflicts"""
        recommendations = []
        train_ids = conflict['trains_involved']
        
        if len(train_ids) < 2:
            return recommendations
        
        # Sort trains by priority and progress
        train_priorities = []
        for train_id in train_ids:
            train_detail_key = None
            for key in conflict['details'].keys():
                if conflict['details'][key]['id'] == train_id:
                    train_detail_key = key
                    break
            
            if train_detail_key:
                train_data = conflict['details'][train_detail_key]
                priority = self.priority_weights.get(train_data['type'], 1)
                progress = train_data.get('progress', 0)
                
                train_priorities.append({
                    'train_id': train_id,
                    'priority': priority,
                    'progress': progress,
                    'speed': train_data['speed'],
                    'type': train_data['type']
                })
        
        # Sort by priority (desc) then by progress (desc)
        train_priorities.sort(key=lambda x: (x['priority'], x['progress']), reverse=True)
        
        # First train continues, others need to wait or reroute
        priority_train = train_priorities[0]
        
        for train_info in train_priorities[1:]:
            train_id = train_info['train_id']
            
            # If significant progress difference, suggest waiting
            if priority_train['progress'] - train_info['progress'] > 0.3:
                recommendation = {
                    'recommendation_id': f"REC_WAIT_{conflict['conflict_id']}_{train_id}",
                    'type': 'BLOCK_WAIT',
                    'priority': 'HIGH',
                    'train_id': train_id,
                    'action': 'WAIT_FOR_BLOCK',
                    'reason': f'Wait for {priority_train["train_id"]} to clear block',
                    'details': {
                        'block_id': conflict['block']['id'],
                        'block_length': conflict['block']['length'],
                        'wait_duration_minutes': 15,
                        'priority_train': priority_train['train_id'],
                        'estimated_delay': 18
                    },
                    'conflict_id': conflict['conflict_id'],
                    'created_at': datetime.now().isoformat(),
                    'expires_at': (datetime.now() + timedelta(minutes=30)).isoformat()
                }
            else:
                # Suggest alternative route if available
                recommendation = {
                    'recommendation_id': f"REC_REROUTE_{conflict['conflict_id']}_{train_id}",
                    'type': 'ROUTE_CHANGE',
                    'priority': 'MEDIUM',
                    'train_id': train_id,
                    'action': 'ALTERNATIVE_ROUTE',
                    'reason': f'Take alternative route to avoid block conflict',
                    'details': {
                        'current_block': conflict['block']['id'],
                        'suggested_action': 'Find alternative path',
                        'estimated_extra_time': 25,
                        'estimated_delay': 20
                    },
                    'conflict_id': conflict['conflict_id'],
                    'created_at': datetime.now().isoformat(),
                    'expires_at': (datetime.now() + timedelta(minutes=60)).isoformat()
                }
            
            recommendations.append(recommendation)
        
        return recommendations
    
    def optimize_schedule_with_constraints(self, trains: List[Dict], conflicts: List[Dict]) -> Dict:
        """Use CP-SAT solver for complex scheduling optimization"""
        if not conflicts:
            return {'status': 'NO_OPTIMIZATION_NEEDED', 'recommendations': []}
        
        # Create a simplified model for demonstration
        model = cp_model.CpModel()
        
        # Variables: arrival times for each train at each station
        train_vars = {}
        
        for i, train in enumerate(trains):
            train_id = train.get('train_id', f'train_{i}')
            # Create variable for arrival time (in minutes from now)
            arrival_time = model.NewIntVar(0, self.time_horizon_minutes, f'arrival_{train_id}')
            train_vars[train_id] = {
                'arrival_time': arrival_time,
                'original_eta': train.get('eta', 0),
                'priority': self.priority_weights.get(train.get('type', 'FREIGHT'), 1)
            }
        
        # Constraints based on conflicts
        for conflict in conflicts:
            if conflict['conflict_type'] == 'STATION_TIMING':
                train_ids = conflict['trains_involved']
                if len(train_ids) == 2 and all(tid in train_vars for tid in train_ids):
                    # Ensure minimum gap between arrivals
                    model.Add(train_vars[train_ids[1]]['arrival_time'] >= 
                             train_vars[train_ids[0]]['arrival_time'] + self.min_gap_between_trains)
        
        # Objective: minimize total delay weighted by priority
        delay_terms = []
        for train_id, vars_dict in train_vars.items():
            original_time = vars_dict['original_eta']
            priority = vars_dict['priority']
            
            # Delay = new_time - original_time (if positive)
            delay_var = model.NewIntVar(0, self.time_horizon_minutes, f'delay_{train_id}')
            model.Add(delay_var >= vars_dict['arrival_time'] - original_time)
            model.Add(delay_var >= 0)
            
            delay_terms.append(delay_var * priority)
        
        if delay_terms:
            model.Minimize(sum(delay_terms))
        
        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 10.0  # Quick solve
        status = solver.Solve(model)
        
        recommendations = []
        
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            for train_id, vars_dict in train_vars.items():
                new_arrival_time = solver.Value(vars_dict['arrival_time'])
                original_time = vars_dict['original_eta']
                
                if new_arrival_time > original_time + 2:  # Significant delay
                    delay_minutes = new_arrival_time - original_time
                    
                    recommendation = {
                        'recommendation_id': f"REC_OPT_{train_id}",
                        'type': 'SCHEDULE_OPTIMIZATION',
                        'priority': 'MEDIUM',
                        'train_id': train_id,
                        'action': 'ADJUST_SCHEDULE',
                        'reason': 'Optimized schedule to resolve multiple conflicts',
                        'details': {
                            'original_eta_minutes': original_time,
                            'optimized_eta_minutes': new_arrival_time,
                            'delay_minutes': delay_minutes,
                            'optimization_method': 'CP-SAT'
                        },
                        'created_at': datetime.now().isoformat(),
                        'expires_at': (datetime.now() + timedelta(hours=1)).isoformat()
                    }
                    recommendations.append(recommendation)
        
        return {
            'status': 'OPTIMIZED' if status == cp_model.OPTIMAL else 'FEASIBLE',
            'recommendations': recommendations,
            'solver_status': solver.StatusName(status),
            'solve_time_seconds': solver.WallTime()
        }

if __name__ == "__main__":
    # Test optimizer
    optimizer = TrainScheduleOptimizer()
    
    # Test with sample conflicts
    sample_conflicts = [
        {
            'conflict_id': 'TEST_CONFLICT_1',
            'conflict_type': 'PROXIMITY',
            'severity': 'HIGH',
            'trains_involved': ['T001', 'T002'],
            'distance_km': 4.5,
            'details': {
                'train1': {'id': 'T001', 'type': 'EXPRESS', 'speed': 120},
                'train2': {'id': 'T002', 'type': 'FREIGHT', 'speed': 80}
            },
            'risk_factors': {'time_to_collision_minutes': 3.5}
        }
    ]
    
    result = optimizer.create_optimization_model(sample_conflicts, {})
    print(f"🤖 Optimizer result: {result['status']}")
    print(f"📋 Generated {len(result['recommendations'])} recommendations")
