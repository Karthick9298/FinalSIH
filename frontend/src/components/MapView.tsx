import React, { useEffect, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap, Polygon } from 'react-leaflet';
import { Icon } from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Train, MapPin, Clock, Zap } from 'lucide-react';
import { useRailwayStore, useActiveTrains, TrainInfo } from '../store';
import { cn } from '../utils/cn';

// Custom train icons
const createTrainIcon = (type: string, speed: number, isSelected: boolean = false) => {
  const size = isSelected ? 32 : 24;
  const color = type === 'EXPRESS' ? '#ef4444' : type === 'PASSENGER' ? '#3b82f6' : '#f59e0b';
  const opacity = speed > 0 ? 1.0 : 0.6;
  
  return new Icon({
    iconUrl: `data:image/svg+xml;base64,${btoa(`
      <svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="10" fill="${color}" fill-opacity="${opacity}" stroke="white" stroke-width="2"/>
        <path d="M6 12h12M6 8h12M6 16h12" stroke="white" stroke-width="1.5" stroke-linecap="round"/>
        <circle cx="8" cy="12" r="1.5" fill="white"/>
        <circle cx="16" cy="12" r="1.5" fill="white"/>
      </svg>
    `)}`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  });
};

const stationIcon = new Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(`
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="3" y="6" width="18" height="12" fill="#64748b" rx="2"/>
      <rect x="5" y="8" width="4" height="2" fill="white"/>
      <rect x="15" y="8" width="4" height="2" fill="white"/>
      <rect x="5" y="14" width="4" height="2" fill="white"/>
      <rect x="15" y="14" width="4" height="2" fill="white"/>
      <circle cx="12" cy="12" r="2" fill="white"/>
    </svg>
  `)}`,
  iconSize: [20, 20],
  iconAnchor: [10, 10],
  popupAnchor: [0, -10],
});

// Component to update map view
const MapUpdater: React.FC = () => {
  const map = useMap();
  const mapCenter = useRailwayStore(state => state.mapCenter);
  const mapZoom = useRailwayStore(state => state.mapZoom);
  const prevCenter = useRef(mapCenter);
  const prevZoom = useRef(mapZoom);

  useEffect(() => {
    if (
      mapCenter[0] !== prevCenter.current[0] ||
      mapCenter[1] !== prevCenter.current[1] ||
      mapZoom !== prevZoom.current
    ) {
      map.setView(mapCenter, mapZoom);
      prevCenter.current = mapCenter;
      prevZoom.current = mapZoom;
    }
  }, [mapCenter, mapZoom, map]);

  return null;
};

// Train marker component
interface TrainMarkerProps {
  train: TrainInfo;
  isSelected: boolean;
  onSelect: (trainId: string) => void;
}

const TrainMarker: React.FC<TrainMarkerProps> = ({ train, isSelected, onSelect }) => {
  const icon = createTrainIcon(train.type, train.current_speed, isSelected);
  
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'DEPARTURE': return 'text-green-600';
      case 'ARRIVAL': return 'text-blue-600';
      case 'POSITION_UPDATE': return 'text-yellow-600';
      default: return 'text-gray-600';
    }
  };

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'EXPRESS': return 'bg-red-500';
      case 'PASSENGER': return 'bg-blue-500';
      case 'FREIGHT': return 'bg-amber-500';
      default: return 'bg-gray-500';
    }
  };

  return (
    <Marker
      position={[train.position.latitude, train.position.longitude]}
      icon={icon}
      eventHandlers={{
        click: () => onSelect(train.train_id)
      }}
    >
      <Popup className="train-popup">
        <div className="min-w-64 p-2">
          <div className="flex items-center gap-2 mb-3">
            <div className={cn("p-1 rounded text-white text-xs font-bold", getTypeColor(train.type))}>
              {train.type}
            </div>
            <span className="font-bold text-lg">{train.train_id}</span>
          </div>
          
          <div className="grid grid-cols-2 gap-2 text-sm mb-3">
            <div className="flex items-center gap-1">
              <Zap className="w-4 h-4 text-yellow-500" />
              <span>{train.current_speed} km/h</span>
            </div>
            <div className="flex items-center gap-1">
              <Clock className="w-4 h-4 text-blue-500" />
              <span className={train.delay_minutes > 0 ? 'text-red-600 font-semibold' : 'text-green-600'}>
                {train.delay_minutes > 0 ? `+${train.delay_minutes}min` : 'On Time'}
              </span>
            </div>
          </div>

          <div className="space-y-2 text-sm">
            <div>
              <div className="font-medium text-gray-700">Current Location</div>
              <div className="flex items-center gap-1">
                <MapPin className="w-3 h-3 text-red-500" />
                <span>{train.current_station}</span>
              </div>
            </div>
            
            {train.next_station && (
              <div>
                <div className="font-medium text-gray-700">Next Station</div>
                <div className="flex items-center gap-1">
                  <MapPin className="w-3 h-3 text-green-500" />
                  <span>{train.next_station}</span>
                  {train.progress > 0 && (
                    <span className="text-xs text-gray-500">
                      ({Math.round(train.progress * 100)}%)
                    </span>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="mt-3 pt-2 border-t">
            <div className={cn("text-xs font-medium", getStatusColor(train.status))}>
              Status: {train.status.replace('_', ' ')}
            </div>
            <div className="text-xs text-gray-500">
              Updated: {new Date(train.last_update).toLocaleTimeString()}
            </div>
          </div>
          
          <button
            onClick={(e) => {
              e.stopPropagation();
              onSelect(train.train_id);
            }}
            className="w-full mt-2 px-3 py-1 bg-blue-600 text-white rounded text-xs hover:bg-blue-700 transition-colors"
          >
            View Details
          </button>
        </div>
      </Popup>
    </Marker>
  );
};

// Main MapView component
export const MapView: React.FC = () => {
  const trains = useActiveTrains();
  const selectedTrain = useRailwayStore(state => state.selectedTrain);
  const selectTrain = useRailwayStore(state => state.selectTrain);
  const mapCenter = useRailwayStore(state => state.mapCenter);
  const mapZoom = useRailwayStore(state => state.mapZoom);

  // Vijayawada CTC Region stations
  const sampleStations = [
    { id: 1, name: 'Vijayawada Junction', position: [16.5062, 80.6480] as [number, number] },
    { id: 2, name: 'Guntur Junction', position: [16.2973, 80.4337] as [number, number] },
    { id: 3, name: 'Tenali Junction', position: [16.2387, 80.6441] as [number, number] },
    { id: 4, name: 'Eluru', position: [16.7107, 81.0947] as [number, number] },
    { id: 5, name: 'Repalle', position: [16.0200, 80.8300] as [number, number] },
    { id: 6, name: 'Machilipatnam', position: [16.1870, 81.1380] as [number, number] },
  ];

  return (
    <div className="relative h-full w-full bg-gray-900 rounded-lg overflow-hidden">
      <MapContainer
        center={mapCenter}
        zoom={mapZoom}
        className="h-full w-full"
        zoomControl={false}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png"
        />
        
        <MapUpdater />
        
        {/* Train markers */}
        {trains.map((train) => (
          <TrainMarker
            key={train.train_id}
            train={train}
            isSelected={train.train_id === selectedTrain}
            onSelect={selectTrain}
          />
        ))}
        
        {/* CTC Region Boundary */}
        <Polygon
          positions={[
            [16.8, 81.2],  // Northeast
            [16.8, 80.2],  // Northwest  
            [15.8, 80.2],  // Southwest
            [15.8, 81.2],  // Southeast
          ]}
          pathOptions={{
            color: '#3b82f6',
            weight: 3,
            opacity: 0.8,
            fillColor: '#3b82f6',
            fillOpacity: 0.1,
            dashArray: '10, 10'
          }}
        />

        {/* Station markers */}
        {sampleStations.map((station) => (
          <Marker
            key={station.id}
            position={station.position}
            icon={stationIcon}
          >
            <Popup>
              <div className="text-center">
                <div className="font-bold">{station.name}</div>
                <div className="text-sm text-gray-600">Railway Station</div>
                <div className="text-xs text-blue-600 mt-1">CTC Region</div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
      
      {/* Map controls overlay */}
      <div className="absolute top-4 right-4 z-[1000] space-y-2">
        <div className="bg-blue-50 border border-blue-200 rounded-lg shadow-lg p-2">
          <div className="text-xs font-bold text-blue-800 mb-1">🚂 CTC Region</div>
          <div className="text-xs text-blue-700">Vijayawada Control Zone</div>
          <div className="text-xs text-gray-600">6 Stations • 20 Blocks</div>
        </div>
        
        <div className="bg-white rounded-lg shadow-lg p-2">
          <div className="text-xs font-medium text-gray-700 mb-1">Active Trains</div>
          <div className="text-lg font-bold text-blue-600">{trains.length}</div>
        </div>
        
        <div className="bg-white rounded-lg shadow-lg p-2">
          <div className="text-xs font-medium text-gray-700 mb-1">Legend</div>
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-red-500 rounded-full"></div>
              <span className="text-xs">Express</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
              <span className="text-xs">Passenger</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-amber-500 rounded-full"></div>
              <span className="text-xs">Freight</span>
            </div>
          </div>
        </div>
      </div>
      
      {/* Connection status indicator */}
      <div className="absolute bottom-4 left-4 z-[1000]">
        <ConnectionStatus />
      </div>
    </div>
  );
};

// Connection status component
const ConnectionStatus: React.FC = () => {
  const connectionStatus = useRailwayStore(state => state.connectionStatus);
  
  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'CONNECTED':
        return { color: 'bg-green-500', text: 'Connected', pulse: false };
      case 'CONNECTING':
        return { color: 'bg-yellow-500', text: 'Connecting...', pulse: true };
      case 'DISCONNECTED':
        return { color: 'bg-red-500', text: 'Disconnected', pulse: false };
      case 'ERROR':
        return { color: 'bg-red-600', text: 'Error', pulse: true };
      default:
        return { color: 'bg-gray-500', text: 'Unknown', pulse: false };
    }
  };

  const config = getStatusConfig(connectionStatus);

  return (
    <div className="flex items-center gap-2 bg-white rounded-lg shadow-lg px-3 py-2">
      <div className={cn(
        "w-2 h-2 rounded-full",
        config.color,
        config.pulse && "animate-pulse"
      )}></div>
      <span className="text-sm font-medium text-gray-700">
        {config.text}
      </span>
    </div>
  );
};
