import React, { useEffect } from 'react';
import { MapView } from './components/MapView';
import { TimelineView } from './components/TimelineView';
import { InfoPanel } from './components/InfoPanel';
import { RecommendationPanel } from './components/RecommendationPanel';
import { useRailwayStore, useConnectionStatus } from './store';
import { Wifi, WifiOff, Settings, AlertTriangle, Activity } from 'lucide-react';
import { cn } from './utils/cn';

const WEBSOCKET_URL = 'ws://localhost:8000/ws';

function App() {
  const connectWebSocket = useRailwayStore(state => state.connectWebSocket);
  const disconnectWebSocket = useRailwayStore(state => state.disconnectWebSocket);
  const connectionStatus = useConnectionStatus();
  const systemStatus = useRailwayStore(state => state.systemStatus);

  // Connect to WebSocket on mount
  useEffect(() => {
    connectWebSocket(WEBSOCKET_URL);

    // Cleanup on unmount
    return () => {
      disconnectWebSocket();
    };
  }, [connectWebSocket, disconnectWebSocket]);

  // Auto-reconnect logic
  useEffect(() => {
    if (connectionStatus === 'DISCONNECTED') {
      const reconnectTimer = setTimeout(() => {
        console.log('🔄 Attempting to reconnect...');
        connectWebSocket(WEBSOCKET_URL);
      }, 5000);

      return () => clearTimeout(reconnectTimer);
    }
  }, [connectionStatus, connectWebSocket]);

  const getConnectionStatusInfo = () => {
    switch (connectionStatus) {
      case 'CONNECTED':
        return {
          icon: <Wifi className="w-4 h-4" />,
          text: 'Connected to Railway Control System',
          color: 'text-green-600',
          bgColor: 'bg-green-50',
          borderColor: 'border-green-200'
        };
      case 'CONNECTING':
        return {
          icon: <div className="w-4 h-4 border-2 border-yellow-600 border-t-transparent rounded-full animate-spin"></div>,
          text: 'Connecting to Railway Control System...',
          color: 'text-yellow-600',
          bgColor: 'bg-yellow-50',
          borderColor: 'border-yellow-200'
        };
      case 'DISCONNECTED':
        return {
          icon: <WifiOff className="w-4 h-4" />,
          text: 'Disconnected - Attempting to reconnect...',
          color: 'text-red-600',
          bgColor: 'bg-red-50',
          borderColor: 'border-red-200'
        };
      case 'ERROR':
        return {
          icon: <AlertTriangle className="w-4 h-4" />,
          text: 'Connection Error - Check server status',
          color: 'text-red-600',
          bgColor: 'bg-red-50',
          borderColor: 'border-red-200'
        };
      default:
        return {
          icon: <WifiOff className="w-4 h-4" />,
          text: 'Unknown connection status',
          color: 'text-gray-600',
          bgColor: 'bg-gray-50',
          borderColor: 'border-gray-200'
        };
    }
  };

  const statusInfo = getConnectionStatusInfo();

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-100 to-gray-200">
      {/* Header */}
      <header className="bg-white shadow-lg border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-600 rounded-lg text-white">
                <Activity className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">
                  Railway Traffic Control System
                </h1>
                <p className="text-sm text-gray-600">
                  AI-Powered Railway Traffic Management & Optimization
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              {/* System Status */}
              {systemStatus && (
                <div className="text-right">
                  <div className="text-sm font-medium text-gray-900">
                    System: {systemStatus.system_health}
                  </div>
                  <div className="text-xs text-gray-600">
                    {systemStatus.active_trains} Active Trains
                  </div>
                </div>
              )}

              {/* Connection Status */}
              <div className={cn(
                "flex items-center gap-2 px-3 py-2 rounded-lg border",
                statusInfo.bgColor,
                statusInfo.borderColor
              )}>
                <div className={statusInfo.color}>
                  {statusInfo.icon}
                </div>
                <span className={cn("text-sm font-medium", statusInfo.color)}>
                  {statusInfo.text}
                </span>
              </div>

              {/* Settings Button */}
              <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
                <Settings className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid grid-cols-12 gap-6 h-[calc(100vh-140px)]">
          {/* Map View - Large center panel */}
          <div className="col-span-12 lg:col-span-6 xl:col-span-7">
            <MapView className="h-full" />
          </div>

          {/* Right Sidebar */}
          <div className="col-span-12 lg:col-span-6 xl:col-span-5 space-y-6">
            {/* Info Panel */}
            <div className="h-1/2">
              <InfoPanel className="h-full overflow-y-auto" />
            </div>

            {/* Recommendations Panel */}
            <div className="h-1/2">
              <RecommendationPanel className="h-full overflow-y-auto" />
            </div>
          </div>

          {/* Timeline View - Bottom panel */}
          <div className="col-span-12">
            <TimelineView className="h-80" />
          </div>
        </div>
      </main>

      {/* Floating Action Button for Emergency */}
      <div className="fixed bottom-6 right-6 z-50">
        <EmergencyButton />
      </div>

      {/* Loading Overlay */}
      {connectionStatus === 'CONNECTING' && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-sm mx-4">
            <div className="flex items-center gap-3">
              <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
              <div>
                <div className="font-medium text-gray-900">Connecting...</div>
                <div className="text-sm text-gray-600">
                  Establishing connection to railway control system
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// Emergency Button Component
const EmergencyButton: React.FC = () => {
  const [showEmergencyPanel, setShowEmergencyPanel] = React.useState(false);
  const sendEmergencyOverride = useRailwayStore(state => state.sendEmergencyOverride);
  const [emergencyForm, setEmergencyForm] = React.useState({
    trainId: '',
    action: 'EMERGENCY_STOP',
    reason: ''
  });

  const handleEmergencySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (emergencyForm.trainId && emergencyForm.reason) {
      sendEmergencyOverride(
        emergencyForm.trainId,
        emergencyForm.action,
        emergencyForm.reason
      );
      setEmergencyForm({ trainId: '', action: 'EMERGENCY_STOP', reason: '' });
      setShowEmergencyPanel(false);
    }
  };

  return (
    <>
      <button
        onClick={() => setShowEmergencyPanel(true)}
        className="bg-red-600 hover:bg-red-700 text-white p-4 rounded-full shadow-lg transition-all hover:scale-105 focus:outline-none focus:ring-4 focus:ring-red-300"
        title="Emergency Override"
      >
        <AlertTriangle className="w-6 h-6" />
      </button>

      {showEmergencyPanel && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg p-6 max-w-md w-full">
            <div className="flex items-center gap-2 mb-4">
              <AlertTriangle className="w-5 h-5 text-red-600" />
              <h2 className="text-lg font-bold text-gray-900">Emergency Override</h2>
            </div>

            <form onSubmit={handleEmergencySubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Train ID
                </label>
                <input
                  type="text"
                  value={emergencyForm.trainId}
                  onChange={(e) => setEmergencyForm(prev => ({
                    ...prev,
                    trainId: e.target.value
                  }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                  placeholder="e.g., T001"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Action
                </label>
                <select
                  value={emergencyForm.action}
                  onChange={(e) => setEmergencyForm(prev => ({
                    ...prev,
                    action: e.target.value
                  }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                >
                  <option value="EMERGENCY_STOP">Emergency Stop</option>
                  <option value="SLOW_DOWN">Reduce Speed</option>
                  <option value="HOLD_POSITION">Hold Position</option>
                  <option value="PRIORITY_CLEARANCE">Priority Clearance</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Reason
                </label>
                <textarea
                  value={emergencyForm.reason}
                  onChange={(e) => setEmergencyForm(prev => ({
                    ...prev,
                    reason: e.target.value
                  }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                  rows={3}
                  placeholder="Describe the emergency situation..."
                  required
                />
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  type="submit"
                  className="flex-1 bg-red-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-red-700 transition-colors"
                >
                  Execute Emergency Override
                </button>
                <button
                  type="button"
                  onClick={() => setShowEmergencyPanel(false)}
                  className="flex-1 bg-gray-300 text-gray-700 py-2 px-4 rounded-lg font-medium hover:bg-gray-400 transition-colors"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
};

export default App;
