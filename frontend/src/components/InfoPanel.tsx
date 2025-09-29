import React from 'react';
import { Train, Clock, AlertTriangle, CheckCircle, Activity, Users } from 'lucide-react';
import { useRailwayStore, useActiveTrains, TrainInfo } from '../store';
import { cn } from '../utils/cn';

interface InfoPanelProps {
  className?: string;
}

export const InfoPanel: React.FC<InfoPanelProps> = ({ className }) => {
  const trains = useActiveTrains();
  const selectedTrain = useRailwayStore(state => state.selectedTrain);
  const systemStatus = useRailwayStore(state => state.systemStatus);
  const selectTrain = useRailwayStore(state => state.selectTrain);

  const selectedTrainData = selectedTrain ? trains.find(t => t.train_id === selectedTrain) : null;

  // Calculate statistics
  const stats = {
    total: trains.length,
    onTime: trains.filter(t => t.delay_minutes === 0).length,
    delayed: trains.filter(t => t.delay_minutes > 0).length,
    moving: trains.filter(t => t.current_speed > 0).length,
    stopped: trains.filter(t => t.current_speed === 0).length,
    express: trains.filter(t => t.type === 'EXPRESS').length,
    passenger: trains.filter(t => t.type === 'PASSENGER').length,
    freight: trains.filter(t => t.type === 'FREIGHT').length,
    avgSpeed: trains.length > 0 ? Math.round(trains.reduce((sum, t) => sum + t.current_speed, 0) / trains.length) : 0,
    avgDelay: trains.length > 0 ? Math.round(trains.reduce((sum, t) => sum + t.delay_minutes, 0) / trains.length) : 0
  };

  return (
    <div className={cn("bg-white rounded-lg shadow-lg", className)}>
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 rounded-t-lg">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5" />
          <h2 className="text-lg font-bold">System Overview</h2>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* System Status */}
        {systemStatus && (
          <div className="bg-gray-50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <h3 className="font-semibold text-gray-800">System Health</h3>
              <div className={cn(
                "px-2 py-1 rounded text-xs font-medium",
                systemStatus.system_health === 'HEALTHY' 
                  ? 'bg-green-100 text-green-800'
                  : systemStatus.system_health === 'IDLE'
                  ? 'bg-yellow-100 text-yellow-800'
                  : 'bg-red-100 text-red-800'
              )}>
                {systemStatus.system_health}
              </div>
            </div>
            
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div>
                <span className="text-gray-600">Conflicts Detected:</span>
                <div className="font-semibold text-red-600">
                  {systemStatus.performance_metrics.total_conflicts_detected}
                </div>
              </div>
              <div>
                <span className="text-gray-600">Recommendations:</span>
                <div className="font-semibold text-blue-600">
                  {systemStatus.performance_metrics.total_recommendations_generated}
                </div>
              </div>
              <div>
                <span className="text-gray-600">Acceptance Rate:</span>
                <div className="font-semibold text-green-600">
                  {Math.round(systemStatus.conflict_resolution_rate)}%
                </div>
              </div>
              <div>
                <span className="text-gray-600">Active Trains:</span>
                <div className="font-semibold text-purple-600">
                  {systemStatus.active_trains}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Quick Stats */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Train className="w-4 h-4 text-blue-600" />
              <span className="text-sm font-medium text-blue-800">Total Trains</span>
            </div>
            <div className="text-xl font-bold text-blue-600">{stats.total}</div>
          </div>

          <div className="bg-green-50 border border-green-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <CheckCircle className="w-4 h-4 text-green-600" />
              <span className="text-sm font-medium text-green-800">On Time</span>
            </div>
            <div className="text-xl font-bold text-green-600">{stats.onTime}</div>
          </div>

          <div className="bg-red-50 border border-red-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <AlertTriangle className="w-4 h-4 text-red-600" />
              <span className="text-sm font-medium text-red-800">Delayed</span>
            </div>
            <div className="text-xl font-bold text-red-600">{stats.delayed}</div>
          </div>

          <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Activity className="w-4 h-4 text-purple-600" />
              <span className="text-sm font-medium text-purple-800">Moving</span>
            </div>
            <div className="text-xl font-bold text-purple-600">{stats.moving}</div>
          </div>
        </div>

        {/* Train Types */}
        <div className="bg-gray-50 rounded-lg p-3">
          <h3 className="font-semibold text-gray-800 mb-2">Train Types</h3>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-red-500 rounded-full"></div>
                <span className="text-sm">Express</span>
              </div>
              <span className="font-medium">{stats.express}</span>
            </div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                <span className="text-sm">Passenger</span>
              </div>
              <span className="font-medium">{stats.passenger}</span>
            </div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-amber-500 rounded-full"></div>
                <span className="text-sm">Freight</span>
              </div>
              <span className="font-medium">{stats.freight}</span>
            </div>
          </div>
        </div>

        {/* Performance Metrics */}
        <div className="bg-gray-50 rounded-lg p-3">
          <h3 className="font-semibold text-gray-800 mb-2">Performance</h3>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <span className="text-gray-600">Avg Speed:</span>
              <div className="font-semibold">{stats.avgSpeed} km/h</div>
            </div>
            <div>
              <span className="text-gray-600">Avg Delay:</span>
              <div className={cn(
                "font-semibold",
                stats.avgDelay > 0 ? "text-red-600" : "text-green-600"
              )}>
                {stats.avgDelay > 0 ? `+${stats.avgDelay}` : stats.avgDelay} min
              </div>
            </div>
          </div>
        </div>

        {/* Selected Train Details */}
        {selectedTrainData && (
          <SelectedTrainDetails 
            train={selectedTrainData} 
            onClose={() => selectTrain(null)}
          />
        )}

        {/* Train List */}
        <div className="bg-gray-50 rounded-lg p-3">
          <div className="flex items-center justify-between mb-2">
            <h3 className="font-semibold text-gray-800">Active Trains</h3>
            <div className="text-xs text-gray-500">{trains.length} trains</div>
          </div>
          
          <div className="max-h-64 overflow-y-auto space-y-1">
            {trains
              .sort((a, b) => {
                // Sort by delay (delayed first), then by type priority
                if (a.delay_minutes !== b.delay_minutes) {
                  return b.delay_minutes - a.delay_minutes;
                }
                const typePriority = { EXPRESS: 3, PASSENGER: 2, FREIGHT: 1 };
                return typePriority[b.type] - typePriority[a.type];
              })
              .map(train => (
                <TrainListItem
                  key={train.train_id}
                  train={train}
                  isSelected={train.train_id === selectedTrain}
                  onClick={() => selectTrain(train.train_id)}
                />
              ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// Selected train details component
interface SelectedTrainDetailsProps {
  train: TrainInfo;
  onClose: () => void;
}

const SelectedTrainDetails: React.FC<SelectedTrainDetailsProps> = ({ train, onClose }) => {
  const getTypeColor = (type: string) => {
    switch (type) {
      case 'EXPRESS': return 'bg-red-100 text-red-800 border-red-200';
      case 'PASSENGER': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'FREIGHT': return 'bg-amber-100 text-amber-800 border-amber-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="font-semibold text-blue-800">Selected Train</h3>
        <button
          onClick={onClose}
          className="text-gray-500 hover:text-gray-700 text-xs"
        >
          Close
        </button>
      </div>
      
      <div className="space-y-2">
        <div className="flex items-center gap-2">
          <div className={cn("px-2 py-1 rounded text-xs font-medium border", getTypeColor(train.type))}>
            {train.type}
          </div>
          <span className="font-bold">{train.train_id}</span>
        </div>
        
        <div className="grid grid-cols-2 gap-2 text-sm">
          <div>
            <span className="text-gray-600">Speed:</span>
            <div className="font-semibold">{train.current_speed} km/h</div>
          </div>
          <div>
            <span className="text-gray-600">Max Speed:</span>
            <div className="font-semibold">{train.max_speed} km/h</div>
          </div>
          <div>
            <span className="text-gray-600">Status:</span>
            <div className="font-semibold">{train.status.replace('_', ' ')}</div>
          </div>
          <div>
            <span className="text-gray-600">Delay:</span>
            <div className={cn(
              "font-semibold",
              train.delay_minutes > 0 ? "text-red-600" : "text-green-600"
            )}>
              {train.delay_minutes > 0 ? `+${train.delay_minutes}min` : 'On Time'}
            </div>
          </div>
        </div>
        
        <div className="text-sm">
          <span className="text-gray-600">Current:</span>
          <div className="font-semibold">{train.current_station}</div>
        </div>
        
        {train.next_station && (
          <div className="text-sm">
            <span className="text-gray-600">Next:</span>
            <div className="font-semibold">
              {train.next_station}
              {train.progress > 0 && (
                <span className="text-gray-500 ml-1">
                  ({Math.round(train.progress * 100)}%)
                </span>
              )}
            </div>
          </div>
        )}
        
        <div className="text-xs text-gray-500">
          Last update: {new Date(train.last_update).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
};

// Train list item component
interface TrainListItemProps {
  train: TrainInfo;
  isSelected: boolean;
  onClick: () => void;
}

const TrainListItem: React.FC<TrainListItemProps> = ({ train, isSelected, onClick }) => {
  const getTypeColor = (type: string) => {
    switch (type) {
      case 'EXPRESS': return 'bg-red-500';
      case 'PASSENGER': return 'bg-blue-500';
      case 'FREIGHT': return 'bg-amber-500';
      default: return 'bg-gray-500';
    }
  };

  return (
    <div
      className={cn(
        "p-2 rounded cursor-pointer transition-colors border",
        isSelected 
          ? "bg-blue-100 border-blue-300" 
          : "bg-white border-gray-200 hover:bg-gray-50"
      )}
      onClick={onClick}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className={cn("w-2 h-2 rounded-full", getTypeColor(train.type))}></div>
          <span className="font-medium text-sm">{train.train_id}</span>
          {train.current_speed === 0 && (
            <div className="w-1 h-1 bg-gray-400 rounded-full animate-pulse"></div>
          )}
        </div>
        
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-600">{train.current_speed}km/h</span>
          {train.delay_minutes > 0 && (
            <div className="text-xs bg-red-100 text-red-600 px-1 rounded">
              +{train.delay_minutes}m
            </div>
          )}
        </div>
      </div>
      
      <div className="text-xs text-gray-600 mt-1 truncate">
        {train.current_station}
        {train.next_station && ` → ${train.next_station}`}
      </div>
    </div>
  );
};
