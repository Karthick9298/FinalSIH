import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from .conflict_detector import ConflictDetector
from .optimizer_engine import TrainScheduleOptimizer

class AIController:
    def __init__(self, data_path: str = "data/inputs/"):
        """Initialize AI Controller with conflict detection and optimization"""
        self.conflict_detector = ConflictDetector(
            stations_path=f"{data_path}stations.csv",
            blocks_path=f"{data_path}blocks.csv"
        )
        self.optimizer = TrainScheduleOptimizer()
        
        # Controller state
        self.active_recommendations = {}
        self.processed_conflicts = set()
        self.performance_metrics = {
            'total_conflicts_detected': 0,
            'total_recommendations_generated': 0,
            'recommendations_accepted': 0,
            'average_resolution_time': 0
        }
        
        # Configuration
        self.conflict_check_interval = 30  # seconds
        self.recommendation_timeout = 300  # 5 minutes
        self.max_recommendations_per_train = 3
        
    async def process_train_event(self, event: Dict) -> Dict:
        """Process incoming train event and return any immediate actions"""
        try:
            # Update train position in conflict detector
            self.conflict_detector.update_train_position(event)
            
            # Check for immediate critical conflicts
            conflicts = self.conflict_detector.detect_all_conflicts()
            critical_conflicts = [c for c in conflicts if c['severity'] == 'HIGH']
            
            response = {
                'event_processed': True,
                'train_id': event['train_id'],
                'timestamp': datetime.now().isoformat(),
                'immediate_actions': []
            }
            
            if critical_conflicts:
                # Generate immediate recommendations for critical conflicts
                for conflict in critical_conflicts:
                    if conflict['conflict_id'] not in self.processed_conflicts:
                        recommendations = await self.generate_recommendations([conflict])
                        if recommendations:
                            response['immediate_actions'].extend(recommendations)
                            self.processed_conflicts.add(conflict['conflict_id'])
            
            return response
            
        except Exception as e:
            return {
                'event_processed': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def run_periodic_analysis(self) -> Dict:
        """Run periodic conflict analysis and optimization"""
        try:
            # Clean up old train data
            self.conflict_detector.cleanup_inactive_trains()
            
            # Detect all current conflicts
            all_conflicts = self.conflict_detector.detect_all_conflicts()
            
            if not all_conflicts:
                return {
                    'analysis_complete': True,
                    'conflicts_found': 0,
                    'recommendations_generated': 0,
                    'timestamp': datetime.now().isoformat()
                }
            
            # Filter out already processed conflicts
            new_conflicts = [
                c for c in all_conflicts 
                if c['conflict_id'] not in self.processed_conflicts
            ]
            
            self.performance_metrics['total_conflicts_detected'] += len(new_conflicts)
            
            # Generate recommendations for new conflicts
            recommendations = await self.generate_recommendations(new_conflicts)
            
            # Mark conflicts as processed
            for conflict in new_conflicts:
                self.processed_conflicts.add(conflict['conflict_id'])
            
            # Clean up expired recommendations
            await self.cleanup_expired_recommendations()
            
            return {
                'analysis_complete': True,
                'conflicts_found': len(all_conflicts),
                'new_conflicts': len(new_conflicts),
                'recommendations_generated': len(recommendations),
                'active_recommendations': len(self.active_recommendations),
                'timestamp': datetime.now().isoformat(),
                'recommendations': recommendations
            }
            
        except Exception as e:
            return {
                'analysis_complete': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def generate_recommendations(self, conflicts: List[Dict]) -> List[Dict]:
        """Generate AI recommendations for conflicts"""
        if not conflicts:
            return []
        
        try:
            # Use optimizer to generate recommendations
            optimization_result = self.optimizer.create_optimization_model(
                conflicts, 
                self.conflict_detector.active_trains
            )
            
            recommendations = optimization_result.get('recommendations', [])
            
            # Store active recommendations
            for rec in recommendations:
                train_id = rec['train_id']
                
                # Check if train already has too many active recommendations
                train_recs = [r for r in self.active_recommendations.values() 
                             if r['train_id'] == train_id]
                
                if len(train_recs) < self.max_recommendations_per_train:
                    self.active_recommendations[rec['recommendation_id']] = rec
                    self.performance_metrics['total_recommendations_generated'] += 1
            
            return recommendations
            
        except Exception as e:
            print(f"❌ Error generating recommendations: {e}")
            return []
    
    async def handle_recommendation_response(self, response: Dict) -> Dict:
        """Handle frontend response to recommendations"""
        try:
            action = response.get('action')
            recommendation_id = response.get('recommendation_id')
            train_id = response.get('train_id')
            
            if not recommendation_id or recommendation_id not in self.active_recommendations:
                return {
                    'success': False,
                    'error': 'Invalid or expired recommendation ID',
                    'timestamp': datetime.now().isoformat()
                }
            
            recommendation = self.active_recommendations[recommendation_id]
            
            result = {
                'success': True,
                'recommendation_id': recommendation_id,
                'train_id': train_id,
                'action_taken': action,
                'timestamp': datetime.now().isoformat()
            }
            
            if action == 'ACCEPT':
                # Mark recommendation as accepted
                recommendation['status'] = 'ACCEPTED'
                recommendation['accepted_at'] = datetime.now().isoformat()
                self.performance_metrics['recommendations_accepted'] += 1
                
                # Generate implementation details
                implementation = await self.implement_recommendation(recommendation)
                result['implementation'] = implementation
                
                print(f"✅ Recommendation {recommendation_id} accepted for train {train_id}")
                
            elif action == 'REJECT':
                # Mark recommendation as rejected
                recommendation['status'] = 'REJECTED'
                recommendation['rejected_at'] = datetime.now().isoformat()
                
                # Try to generate alternative recommendation
                alternative = await self.generate_alternative_recommendation(recommendation)
                if alternative:
                    result['alternative_recommendation'] = alternative
                
                print(f"❌ Recommendation {recommendation_id} rejected for train {train_id}")
                
            elif action == 'MODIFY':
                # Handle modification request
                modification_details = response.get('modification_details', {})
                modified_rec = await self.modify_recommendation(recommendation, modification_details)
                result['modified_recommendation'] = modified_rec
                
                print(f"🔄 Recommendation {recommendation_id} modified for train {train_id}")
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def implement_recommendation(self, recommendation: Dict) -> Dict:
        """Generate implementation details for accepted recommendation"""
        impl_details = {
            'implementation_id': f"IMPL_{recommendation['recommendation_id']}",
            'train_id': recommendation['train_id'],
            'action_type': recommendation['action'],
            'priority': recommendation['priority'],
            'estimated_start_time': (datetime.now() + timedelta(minutes=1)).isoformat(),
            'estimated_duration': recommendation['details'].get('duration_minutes', 10),
            'monitoring_required': True
        }
        
        # Add specific implementation steps based on recommendation type
        if recommendation['type'] == 'SPEED_REDUCTION':
            impl_details['steps'] = [
                'Notify train driver of speed reduction order',
                f"Reduce speed to {recommendation['details']['target_speed']} km/h",
                'Monitor compliance and adjust as needed',
                'Resume normal speed when conflict is resolved'
            ]
            
        elif recommendation['type'] == 'ARRIVAL_DELAY':
            impl_details['steps'] = [
                'Calculate optimal delay timing',
                'Notify station of delayed arrival',
                'Adjust train schedule in system',
                'Coordinate with connecting services'
            ]
            
        elif recommendation['type'] == 'PLATFORM_ASSIGNMENT':
            impl_details['steps'] = [
                'Check alternative platform availability',
                'Update platform assignment in system',
                'Notify station staff and passengers',
                'Guide train to assigned platform'
            ]
            
        elif recommendation['type'] == 'EMERGENCY_STOP':
            impl_details['steps'] = [
                'Issue immediate stop command',
                'Notify traffic control center',
                'Deploy emergency response if needed',
                'Investigate and resolve conflict before resuming'
            ]
            impl_details['priority'] = 'CRITICAL'
        
        return impl_details
    
    async def generate_alternative_recommendation(self, rejected_rec: Dict) -> Optional[Dict]:
        """Generate alternative recommendation when original is rejected"""
        try:
            # Create a modified version with different parameters
            alternative = rejected_rec.copy()
            alternative['recommendation_id'] = f"ALT_{rejected_rec['recommendation_id']}"
            alternative['type'] = f"ALTERNATIVE_{alternative['type']}"
            
            # Modify details based on original type
            if rejected_rec['type'] == 'SPEED_REDUCTION':
                # Less aggressive speed reduction
                original_target = rejected_rec['details']['target_speed']
                current_speed = rejected_rec['details']['current_speed']
                new_target = min(current_speed * 0.8, original_target * 1.3)
                
                alternative['details']['target_speed'] = new_target
                alternative['details']['duration_minutes'] = rejected_rec['details']['duration_minutes'] - 5
                alternative['reason'] = 'Alternative: Less aggressive speed reduction'
                
            elif rejected_rec['type'] == 'ARRIVAL_DELAY':
                # Shorter delay
                original_delay = rejected_rec['details'].get('recommended_delay_minutes', 10)
                new_delay = max(3, original_delay - 3)
                
                alternative['details']['recommended_delay_minutes'] = new_delay
                alternative['reason'] = 'Alternative: Reduced delay duration'
            
            return alternative
            
        except Exception as e:
            print(f"❌ Error generating alternative: {e}")
            return None
    
    async def modify_recommendation(self, original_rec: Dict, modifications: Dict) -> Dict:
        """Modify recommendation based on user input"""
        modified = original_rec.copy()
        modified['recommendation_id'] = f"MOD_{original_rec['recommendation_id']}"
        modified['modified_at'] = datetime.now().isoformat()
        modified['modifications_applied'] = modifications
        
        # Apply modifications to details
        for key, value in modifications.items():
            if key in modified['details']:
                modified['details'][key] = value
        
        # Store the modified recommendation
        self.active_recommendations[modified['recommendation_id']] = modified
        
        return modified
    
    async def cleanup_expired_recommendations(self):
        """Remove expired recommendations"""
        current_time = datetime.now()
        expired_ids = []
        
        for rec_id, rec in self.active_recommendations.items():
            expires_at = datetime.fromisoformat(rec['expires_at'])
            if current_time > expires_at:
                expired_ids.append(rec_id)
        
        for rec_id in expired_ids:
            del self.active_recommendations[rec_id]
        
        if expired_ids:
            print(f"🧹 Cleaned up {len(expired_ids)} expired recommendations")
    
    def get_system_status(self) -> Dict:
        """Get current AI system status and metrics"""
        active_trains = len(self.conflict_detector.active_trains)
        active_recs = len(self.active_recommendations)
        
        return {
            'system_status': 'ACTIVE',
            'timestamp': datetime.now().isoformat(),
            'active_trains': active_trains,
            'active_recommendations': active_recs,
            'performance_metrics': self.performance_metrics.copy(),
            'conflict_resolution_rate': (
                self.performance_metrics['recommendations_accepted'] / 
                max(self.performance_metrics['total_recommendations_generated'], 1) * 100
            ),
            'system_health': 'HEALTHY' if active_trains > 0 else 'IDLE'
        }
    
    async def emergency_override(self, train_id: str, action: str, reason: str) -> Dict:
        """Emergency override for critical situations"""
        emergency_rec = {
            'recommendation_id': f"EMERGENCY_{train_id}_{int(datetime.now().timestamp())}",
            'type': 'EMERGENCY_OVERRIDE',
            'priority': 'CRITICAL',
            'train_id': train_id,
            'action': action,
            'reason': f'Emergency override: {reason}',
            'details': {
                'override_issued_at': datetime.now().isoformat(),
                'issuing_system': 'AI_CONTROLLER',
                'requires_immediate_action': True
            },
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(minutes=60)).isoformat()
        }
        
        # Immediately store and return
        self.active_recommendations[emergency_rec['recommendation_id']] = emergency_rec
        
        print(f"🚨 Emergency override issued for train {train_id}: {action}")
        
        return {
            'emergency_issued': True,
            'recommendation': emergency_rec,
            'timestamp': datetime.now().isoformat()
        }

# Async background task runner
class AIControllerRunner:
    def __init__(self, ai_controller: AIController):
        self.ai_controller = ai_controller
        self.running = False
        self.websocket_callbacks = []
    
    def add_websocket_callback(self, callback):
        """Add callback to send data to websocket clients"""
        self.websocket_callbacks.append(callback)
    
    async def start_background_tasks(self):
        """Start background AI analysis tasks"""
        self.running = True
        print("🤖 AI Controller background tasks started")
        
        while self.running:
            try:
                # Run periodic analysis
                analysis_result = await self.ai_controller.run_periodic_analysis()
                
                # Send recommendations to connected clients
                if analysis_result.get('recommendations'):
                    for callback in self.websocket_callbacks:
                        try:
                            await callback({
                                'type': 'AI_RECOMMENDATIONS',
                                'data': analysis_result
                            })
                        except Exception as e:
                            print(f"❌ Error sending to websocket: {e}")
                
                # Wait before next analysis
                await asyncio.sleep(self.ai_controller.conflict_check_interval)
                
            except Exception as e:
                print(f"❌ Error in AI background task: {e}")
                await asyncio.sleep(10)  # Wait longer on error
    
    def stop(self):
        """Stop background tasks"""
        self.running = False
        print("🛑 AI Controller background tasks stopped")

if __name__ == "__main__":
    # Test AI Controller
    async def test_ai_controller():
        controller = AIController()
        
        # Simulate train event
        test_event = {
            'timestamp': datetime.now().isoformat(),
            'train_id': 'T001',
            'event_type': 'POSITION_UPDATE',
            'train_type': 'EXPRESS',
            'current_speed': 120,
            'position': {'latitude': 28.6436, 'longitude': 77.2088},
            'current_station': {'station_id': 1, 'name': 'New Delhi', 'short_code': 'NDLS'}
        }
        
        result = await controller.process_train_event(test_event)
        print(f"🤖 Event processing result: {result}")
        
        # Run analysis
        analysis = await controller.run_periodic_analysis()
        print(f"📊 Analysis result: {analysis}")
        
        # Get system status
        status = controller.get_system_status()
        print(f"📈 System status: {status}")
    
    asyncio.run(test_ai_controller())
