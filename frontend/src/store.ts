import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';

// Types
export interface TrainPosition {
  latitude: number;
  longitude: number;
}

export interface TrainEvent {
  timestamp: string;
  train_id: string;
  event_type: 'DEPARTURE' | 'ARRIVAL' | 'POSITION_UPDATE';
  train_type: 'EXPRESS' | 'PASSENGER' | 'FREIGHT';
  current_speed: number;
  max_speed: number;
  delay_minutes: number;
  position: TrainPosition;
  current_station: {
    station_id: number;
    name: string;
    short_code: string;
  };
  next_station?: {
    station_id: number;
    name: string;
    short_code: string;
  };
  progress?: number;
  platform?: number;
  is_final_destination?: boolean;
  is_scheduled_stop?: boolean;
  stop_duration?: number;
}

export interface TrainInfo {
  train_id: string;
  type: 'EXPRESS' | 'PASSENGER' | 'FREIGHT';
  current_speed: number;
  max_speed: number;
  delay_minutes: number;
  position: TrainPosition;
  last_update: string;
  status: string;
  current_station: string;
  next_station?: string;
  progress: number;
}

export interface Conflict {
  conflict_id: string;
  conflict_type: 'PROXIMITY' | 'STATION_TIMING' | 'BLOCK_OCCUPATION';
  severity: 'HIGH' | 'MEDIUM' | 'LOW';
  trains_involved: string[];
  detection_time: string;
  details: any;
}

export interface Recommendation {
  recommendation_id: string;
  type: string;
  priority: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  train_id: string;
  action: string;
  reason: string;
  details: any;
  conflict_id?: string;
  created_at: string;
  expires_at: string;
  status?: 'PENDING' | 'ACCEPTED' | 'REJECTED' | 'EXPIRED';
}

export interface SystemStatus {
  system_status: string;
  timestamp: string;
  active_trains: number;
  active_recommendations: number;
  performance_metrics: {
    total_conflicts_detected: number;
    total_recommendations_generated: number;
    recommendations_accepted: number;
    average_resolution_time: number;
  };
  conflict_resolution_rate: number;
  system_health: string;
}

export interface WebSocketMessage {
  type: string;
  data: any;
}

// Store interface
interface RailwayControlStore {
  // WebSocket connection
  websocket: WebSocket | null;
  connectionStatus: 'DISCONNECTED' | 'CONNECTING' | 'CONNECTED' | 'ERROR';
  
  // Train data
  trains: Map<string, TrainInfo>;
  trainEvents: TrainEvent[];
  selectedTrain: string | null;
  
  // Conflicts and recommendations
  conflicts: Conflict[];
  recommendations: Map<string, Recommendation>;
  
  // System status
  systemStatus: SystemStatus | null;
  
  // UI state
  mapCenter: [number, number];
  mapZoom: number;
  showRecommendations: boolean;
  selectedRecommendation: string | null;
  timelineRange: [Date, Date] | null;
  
  // Actions
  connectWebSocket: (url: string) => void;
  disconnectWebSocket: () => void;
  handleWebSocketMessage: (message: WebSocketMessage) => void;
  selectTrain: (trainId: string | null) => void;
  selectRecommendation: (recommendationId: string | null) => void;
  setMapView: (center: [number, number], zoom: number) => void;
  toggleRecommendations: () => void;
  acceptRecommendation: (recommendationId: string) => void;
  rejectRecommendation: (recommendationId: string) => void;
  sendEmergencyOverride: (trainId: string, action: string, reason: string) => void;
  clearOldEvents: (maxAge: number) => void;
}

export const useRailwayStore = create<RailwayControlStore>()(
  subscribeWithSelector((set, get) => ({
    // Initial state
    websocket: null,
    connectionStatus: 'DISCONNECTED',
    trains: new Map(),
    trainEvents: [],
    selectedTrain: null,
    conflicts: [],
    recommendations: new Map(),
    systemStatus: null,
    mapCenter: [16.4, 80.8], // Center of Vijayawada CTC Region
    mapZoom: 10,
    showRecommendations: true,
    selectedRecommendation: null,
    timelineRange: null,

    // WebSocket management
    connectWebSocket: (url: string) => {
      const state = get();
      
      if (state.websocket) {
        state.websocket.close();
      }

      set({ connectionStatus: 'CONNECTING' });

      try {
        const ws = new WebSocket(url);

        ws.onopen = () => {
          console.log('🔌 Connected to railway control server');
          set({ connectionStatus: 'CONNECTED' });
          
          // Request initial system status
          ws.send(JSON.stringify({
            type: 'REQUEST_SYSTEM_STATUS'
          }));
        };

        ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            get().handleWebSocketMessage(message);
          } catch (error) {
            console.error('❌ Error parsing WebSocket message:', error);
          }
        };

        ws.onclose = (event) => {
          console.log('🔌 Disconnected from railway control server', event.code, event.reason);
          set({ 
            websocket: null, 
            connectionStatus: 'DISCONNECTED' 
          });
          
          // Auto-reconnect after 5 seconds
          if (!event.wasClean) {
            setTimeout(() => {
              if (get().connectionStatus === 'DISCONNECTED') {
                console.log('🔄 Attempting to reconnect...');
                get().connectWebSocket(url);
              }
            }, 5000);
          }
        };

        ws.onerror = (error) => {
          console.error('❌ WebSocket error:', error);
          set({ connectionStatus: 'ERROR' });
        };

        set({ websocket: ws });

      } catch (error) {
        console.error('❌ Error creating WebSocket connection:', error);
        set({ connectionStatus: 'ERROR' });
      }
    },

    disconnectWebSocket: () => {
      const state = get();
      if (state.websocket) {
        state.websocket.close();
        set({ websocket: null, connectionStatus: 'DISCONNECTED' });
      }
    },

    handleWebSocketMessage: (message: WebSocketMessage) => {
      const { type, data } = message;

      switch (type) {
        case 'TRAIN_EVENT':
          {
            const event: TrainEvent = data;
            const trains = new Map(get().trains);
            
            // Update train info
            const trainInfo: TrainInfo = {
              train_id: event.train_id,
              type: event.train_type,
              current_speed: event.current_speed,
              max_speed: event.max_speed,
              delay_minutes: event.delay_minutes,
              position: event.position,
              last_update: event.timestamp,
              status: event.event_type,
              current_station: event.current_station.name,
              next_station: event.next_station?.name,
              progress: event.progress || 0
            };

            trains.set(event.train_id, trainInfo);

            // Add to events list (keep last 1000 events)
            const events = [...get().trainEvents, event].slice(-1000);

            set({ trains, trainEvents: events });
          }
          break;

        case 'AI_RECOMMENDATIONS':
          {
            const recommendations = new Map(get().recommendations);
            const newRecommendations = data.recommendations || [];
            
            newRecommendations.forEach((rec: Recommendation) => {
              rec.status = 'PENDING';
              recommendations.set(rec.recommendation_id, rec);
            });

            set({ recommendations });
          }
          break;

        case 'AI_IMMEDIATE_ACTIONS':
          {
            const immediateActions = data.immediate_actions || [];
            const recommendations = new Map(get().recommendations);
            
            immediateActions.forEach((action: Recommendation) => {
              action.status = 'PENDING';
              action.priority = 'CRITICAL';
              recommendations.set(action.recommendation_id, action);
            });

            set({ recommendations });
          }
          break;

        case 'SYSTEM_STATUS':
          set({ systemStatus: data });
          break;

        case 'RECOMMENDATION_STATUS_UPDATE':
          {
            const { recommendation_id, action_taken } = data;
            const recommendations = new Map(get().recommendations);
            
            if (recommendations.has(recommendation_id)) {
              const rec = recommendations.get(recommendation_id)!;
              rec.status = action_taken === 'ACCEPT' ? 'ACCEPTED' : 'REJECTED';
              recommendations.set(recommendation_id, rec);
              set({ recommendations });
            }
          }
          break;

        case 'EMERGENCY_OVERRIDE':
          console.log('🚨 Emergency override issued:', data);
          // Handle emergency override UI updates
          break;

        case 'ERROR':
          console.error('❌ Server error:', data);
          break;

        default:
          console.log('📨 Unknown message type:', type, data);
      }
    },

    // UI actions
    selectTrain: (trainId: string | null) => {
      set({ selectedTrain: trainId });
      
      if (trainId) {
        const train = get().trains.get(trainId);
        if (train) {
          // Center map on selected train
          get().setMapView([train.position.latitude, train.position.longitude], 10);
        }
      }
    },

    selectRecommendation: (recommendationId: string | null) => {
      set({ selectedRecommendation: recommendationId });
    },

    setMapView: (center: [number, number], zoom: number) => {
      set({ mapCenter: center, mapZoom: zoom });
    },

    toggleRecommendations: () => {
      set(state => ({ showRecommendations: !state.showRecommendations }));
    },

    // Recommendation actions
    acceptRecommendation: (recommendationId: string) => {
      const { websocket } = get();
      const rec = get().recommendations.get(recommendationId);
      
      if (websocket && rec) {
        websocket.send(JSON.stringify({
          type: 'RECOMMENDATION_RESPONSE',
          data: {
            action: 'ACCEPT',
            recommendation_id: recommendationId,
            train_id: rec.train_id
          }
        }));

        // Update local state
        const recommendations = new Map(get().recommendations);
        rec.status = 'ACCEPTED';
        recommendations.set(recommendationId, rec);
        set({ recommendations });
      }
    },

    rejectRecommendation: (recommendationId: string) => {
      const { websocket } = get();
      const rec = get().recommendations.get(recommendationId);
      
      if (websocket && rec) {
        websocket.send(JSON.stringify({
          type: 'RECOMMENDATION_RESPONSE',
          data: {
            action: 'REJECT',
            recommendation_id: recommendationId,
            train_id: rec.train_id
          }
        }));

        // Update local state
        const recommendations = new Map(get().recommendations);
        rec.status = 'REJECTED';
        recommendations.set(recommendationId, rec);
        set({ recommendations });
      }
    },

    sendEmergencyOverride: (trainId: string, action: string, reason: string) => {
      const { websocket } = get();
      
      if (websocket) {
        websocket.send(JSON.stringify({
          type: 'EMERGENCY_OVERRIDE',
          data: {
            train_id: trainId,
            action: action,
            reason: reason
          }
        }));
      }
    },

    clearOldEvents: (maxAge: number) => {
      const cutoffTime = new Date(Date.now() - maxAge).toISOString();
      const events = get().trainEvents.filter(event => event.timestamp > cutoffTime);
      set({ trainEvents: events });
    }
  }))
);

// Selectors for computed values
export const useActiveTrains = () => {
  return useRailwayStore(state => Array.from(state.trains.values()));
};

export const usePendingRecommendations = () => {
  return useRailwayStore(state => 
    Array.from(state.recommendations.values())
      .filter(rec => rec.status === 'PENDING')
      .sort((a, b) => {
        const priorityOrder = { 'CRITICAL': 4, 'HIGH': 3, 'MEDIUM': 2, 'LOW': 1 };
        return priorityOrder[b.priority] - priorityOrder[a.priority];
      })
  );
};

export const useTrainById = (trainId: string) => {
  return useRailwayStore(state => state.trains.get(trainId));
};

export const useConnectionStatus = () => {
  return useRailwayStore(state => state.connectionStatus);
};
