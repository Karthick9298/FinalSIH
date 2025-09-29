import React, { useEffect, useRef } from 'react';
import { Timeline, DataSet } from 'vis-timeline/standalone';
import 'vis-timeline/styles/vis-timeline-graph2d.css';
import { useRailwayStore, TrainEvent } from '../store';
import { Clock, Train, MapPin } from 'lucide-react';
import { cn } from '../utils/cn';

interface TimelineViewProps {
  className?: string;
}

export const TimelineView: React.FC<TimelineViewProps> = ({ className }) => {
  const timelineRef = useRef<HTMLDivElement>(null);
  const timelineInstance = useRef<Timeline | null>(null);
  const trainEvents = useRailwayStore(state => state.trainEvents);
  const selectedTrain = useRailwayStore(state => state.selectedTrain);
  const selectTrain = useRailwayStore(state => state.selectTrain);

  useEffect(() => {
    if (!timelineRef.current) return;

    // Create timeline if it doesn't exist
    if (!timelineInstance.current) {
      const options = {
        width: '100%',
        height: '300px',
        margin: {
          item: 10,
          axis: 20,
        },
        orientation: 'top',
        stack: true,
        showCurrentTime: true,
        zoomable: true,
        moveable: true,
        selectable: true,
        multiselect: false,
        tooltip: {
          followMouse: true,
          overflowMethod: 'cap'
        },
        format: {
          minorLabels: {
            hour: 'HH:mm',
            day: 'DD'
          },
          majorLabels: {
            hour: 'ddd DD/MM',
            day: 'MMMM YYYY'
          }
        },
        groupOrder: (a: any, b: any) => {
          // Sort groups by train type priority
          const typePriority = { 'EXPRESS': 1, 'PASSENGER': 2, 'FREIGHT': 3 };
          const aPriority = typePriority[a.type as keyof typeof typePriority] || 4;
          const bPriority = typePriority[b.type as keyof typeof typePriority] || 4;
          
          if (aPriority !== bPriority) {
            return aPriority - bPriority;
          }
          
          return a.content.localeCompare(b.content);
        }
      };

      timelineInstance.current = new Timeline(timelineRef.current, new DataSet([]), options);

      // Add event listener for item selection
      timelineInstance.current.on('select', (event: any) => {
        const selected = event.items[0];
        if (selected) {
          const item = timelineInstance.current?.itemsData.get(selected);
          if (item?.trainId) {
            selectTrain(item.trainId);
          }
        }
      });
    }

    // Update timeline data
    if (timelineInstance.current && trainEvents.length > 0) {
      updateTimelineData();
    }

  }, [trainEvents, selectTrain]);

  const updateTimelineData = () => {
    if (!timelineInstance.current || trainEvents.length === 0) return;

    // Create groups (one per train)
    const trainGroups = new Map<string, { type: string; stations: Set<string> }>();
    trainEvents.forEach(event => {
      if (!trainGroups.has(event.train_id)) {
        trainGroups.set(event.train_id, {
          type: event.train_type,
          stations: new Set()
        });
      }
      trainGroups.get(event.train_id)!.stations.add(event.current_station.name);
    });

    const groups = Array.from(trainGroups.entries()).map(([trainId, info]) => ({
      id: trainId,
      content: `${trainId} (${info.type})`,
      type: info.type,
      className: getTrainTypeClass(info.type),
      title: `${trainId} - ${info.type} train\nStations: ${Array.from(info.stations).join(', ')}`
    }));

    // Create timeline items from events
    const items = trainEvents.map((event, index) => {
      const startTime = new Date(event.timestamp);
      const endTime = new Date(startTime.getTime() + (getEventDuration(event) * 60 * 1000));

      return {
        id: `${event.train_id}_${index}`,
        group: event.train_id,
        start: startTime,
        end: endTime,
        content: getEventContent(event),
        title: getEventTooltip(event),
        className: getEventClass(event),
        trainId: event.train_id,
        type: 'range'
      };
    });

    // Update the timeline
    timelineInstance.current.setGroups(new DataSet(groups));
    timelineInstance.current.setItems(new DataSet(items));

    // Focus on recent events
    const now = new Date();
    const oneHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
    const oneHourLater = new Date(now.getTime() + 60 * 60 * 1000);
    
    timelineInstance.current.setWindow(oneHourAgo, oneHourLater);
  };

  const getTrainTypeClass = (type: string): string => {
    switch (type) {
      case 'EXPRESS': return 'timeline-group-express';
      case 'PASSENGER': return 'timeline-group-passenger';
      case 'FREIGHT': return 'timeline-group-freight';
      default: return 'timeline-group-default';
    }
  };

  const getEventClass = (event: TrainEvent): string => {
    const baseClass = 'timeline-event';
    const typeClass = `timeline-event-${event.event_type.toLowerCase()}`;
    const delayClass = event.delay_minutes > 0 ? 'timeline-event-delayed' : '';
    const selectedClass = event.train_id === selectedTrain ? 'timeline-event-selected' : '';
    
    return [baseClass, typeClass, delayClass, selectedClass].filter(Boolean).join(' ');
  };

  const getEventContent = (event: TrainEvent): string => {
    const icon = getEventIcon(event.event_type);
    const station = event.current_station.short_code || event.current_station.name;
    const delay = event.delay_minutes > 0 ? ` (+${event.delay_minutes}m)` : '';
    
    return `${icon} ${station}${delay}`;
  };

  const getEventTooltip = (event: TrainEvent): string => {
    const time = new Date(event.timestamp).toLocaleTimeString();
    const delay = event.delay_minutes > 0 ? ` (Delayed by ${event.delay_minutes} minutes)` : '';
    
    return `${event.train_id} - ${event.event_type}
Station: ${event.current_station.name}
Time: ${time}${delay}
Speed: ${event.current_speed} km/h
${event.next_station ? `Next: ${event.next_station.name}` : ''}`;
  };

  const getEventIcon = (eventType: string): string => {
    switch (eventType) {
      case 'DEPARTURE': return '🚀';
      case 'ARRIVAL': return '🏁';
      case 'POSITION_UPDATE': return '📍';
      default: return '🚂';
    }
  };

  const getEventDuration = (event: TrainEvent): number => {
    // Duration in minutes based on event type
    switch (event.event_type) {
      case 'DEPARTURE': return event.stop_duration || 5;
      case 'ARRIVAL': return event.stop_duration || 10;
      case 'POSITION_UPDATE': return 2;
      default: return 5;
    }
  };

  // Get timeline statistics
  const getTimelineStats = () => {
    const now = new Date();
    const recentEvents = trainEvents.filter(event => {
      const eventTime = new Date(event.timestamp);
      return (now.getTime() - eventTime.getTime()) < (60 * 60 * 1000); // Last hour
    });

    const departures = recentEvents.filter(e => e.event_type === 'DEPARTURE').length;
    const arrivals = recentEvents.filter(e => e.event_type === 'ARRIVAL').length;
    const delays = recentEvents.filter(e => e.delay_minutes > 0).length;

    return { total: recentEvents.length, departures, arrivals, delays };
  };

  const stats = getTimelineStats();

  return (
    <div className={cn("bg-white rounded-lg shadow-lg", className)}>
      {/* Header */}
      <div className="bg-gradient-to-r from-purple-600 to-blue-600 text-white p-4 rounded-t-lg">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="w-5 h-5" />
            <h2 className="text-lg font-bold">Timeline View</h2>
          </div>
          
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 bg-green-400 rounded-full"></div>
              <span>Departures: {stats.departures}</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 bg-blue-400 rounded-full"></div>
              <span>Arrivals: {stats.arrivals}</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 bg-red-400 rounded-full"></div>
              <span>Delays: {stats.delays}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="p-4">
        {/* Timeline Container */}
        <div className="bg-gray-50 rounded-lg p-2 mb-4">
          <div 
            ref={timelineRef} 
            className="timeline-container"
            style={{ minHeight: '300px' }}
          />
        </div>

        {/* Timeline Controls */}
        <div className="flex items-center justify-between text-sm text-gray-600">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <Train className="w-4 h-4" />
              <span>Total Events: {trainEvents.length}</span>
            </div>
            <div className="flex items-center gap-2">
              <MapPin className="w-4 h-4" />
              <span>Recent (1h): {stats.total}</span>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                if (timelineInstance.current) {
                  const now = new Date();
                  const oneHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
                  const oneHourLater = new Date(now.getTime() + 60 * 60 * 1000);
                  timelineInstance.current.setWindow(oneHourAgo, oneHourLater);
                }
              }}
              className="px-3 py-1 bg-blue-600 text-white rounded text-xs hover:bg-blue-700 transition-colors"
            >
              Center on Now
            </button>
            
            <button
              onClick={() => {
                if (timelineInstance.current) {
                  timelineInstance.current.fit();
                }
              }}
              className="px-3 py-1 bg-gray-600 text-white rounded text-xs hover:bg-gray-700 transition-colors"
            >
              Fit All
            </button>
          </div>
        </div>

        {/* Legend */}
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <div className="text-sm font-medium text-gray-700 mb-2">Legend</div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span>🚀</span>
                <span>Departure</span>
              </div>
              <div className="flex items-center gap-2">
                <span>🏁</span>
                <span>Arrival</span>
              </div>
              <div className="flex items-center gap-2">
                <span>📍</span>
                <span>Position Update</span>
              </div>
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <div className="w-3 h-2 bg-red-500 rounded"></div>
                <span>Express</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-2 bg-blue-500 rounded"></div>
                <span>Passenger</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-2 bg-amber-500 rounded"></div>
                <span>Freight</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Custom Timeline Styles */}
      <style>{`
        .timeline-container .vis-panel.vis-background {
          background: #f8fafc;
        }
        
        .timeline-group-express {
          background-color: #fee2e2;
          border-left: 4px solid #ef4444;
        }
        
        .timeline-group-passenger {
          background-color: #dbeafe;
          border-left: 4px solid #3b82f6;
        }
        
        .timeline-group-freight {
          background-color: #fef3c7;
          border-left: 4px solid #f59e0b;
        }
        
        .timeline-event-departure {
          background-color: #10b981;
          border-color: #059669;
          color: white;
        }
        
        .timeline-event-arrival {
          background-color: #3b82f6;
          border-color: #2563eb;
          color: white;
        }
        
        .timeline-event-position_update {
          background-color: #8b5cf6;
          border-color: #7c3aed;
          color: white;
        }
        
        .timeline-event-delayed {
          background-color: #ef4444 !important;
          border-color: #dc2626 !important;
          animation: pulse 2s infinite;
        }
        
        .timeline-event-selected {
          box-shadow: 0 0 0 2px #3b82f6;
          transform: scale(1.05);
        }
        
        .vis-item.vis-range {
          border-radius: 4px;
        }
        
        .vis-item.vis-selected {
          border-color: #3b82f6 !important;
          box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.3);
        }
      `}</style>
    </div>
  );
};
