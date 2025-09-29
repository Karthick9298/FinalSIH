import React, { useState } from 'react';
import { AlertCircle, CheckCircle, XCircle, Clock, Zap, ArrowRight, Eye, EyeOff } from 'lucide-react';
import { useRailwayStore, usePendingRecommendations, Recommendation } from '../store';
import { cn } from '../utils/cn';

interface RecommendationPanelProps {
  className?: string;
}

export const RecommendationPanel: React.FC<RecommendationPanelProps> = ({ className }) => {
  const recommendations = usePendingRecommendations();
  const showRecommendations = useRailwayStore(state => state.showRecommendations);
  const toggleRecommendations = useRailwayStore(state => state.toggleRecommendations);
  const selectedRecommendation = useRailwayStore(state => state.selectedRecommendation);
  const selectRecommendation = useRailwayStore(state => state.selectRecommendation);

  const [expandedCard, setExpandedCard] = useState<string | null>(null);

  const criticalRecommendations = recommendations.filter(r => r.priority === 'CRITICAL');
  const highRecommendations = recommendations.filter(r => r.priority === 'HIGH');
  const otherRecommendations = recommendations.filter(r => !['CRITICAL', 'HIGH'].includes(r.priority));

  return (
    <div className={cn("bg-white rounded-lg shadow-lg", className)}>
      {/* Header */}
      <div className="bg-gradient-to-r from-orange-600 to-red-600 text-white p-4 rounded-t-lg">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5" />
            <h2 className="text-lg font-bold">AI Recommendations</h2>
            {recommendations.length > 0 && (
              <div className="bg-white text-red-600 rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">
                {recommendations.length}
              </div>
            )}
          </div>
          
          <button
            onClick={toggleRecommendations}
            className="p-1 hover:bg-white hover:bg-opacity-20 rounded"
          >
            {showRecommendations ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {showRecommendations && (
        <div className="p-4 space-y-4">
          {recommendations.length === 0 ? (
            <div className="text-center py-8">
              <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-3" />
              <div className="text-gray-600">No active recommendations</div>
              <div className="text-sm text-gray-500 mt-1">All trains are operating normally</div>
            </div>
          ) : (
            <>
              {/* Critical Recommendations */}
              {criticalRecommendations.length > 0 && (
                <RecommendationSection
                  title="Critical Actions Required"
                  recommendations={criticalRecommendations}
                  priority="CRITICAL"
                  expandedCard={expandedCard}
                  setExpandedCard={setExpandedCard}
                  selectedRecommendation={selectedRecommendation}
                  selectRecommendation={selectRecommendation}
                />
              )}

              {/* High Priority Recommendations */}
              {highRecommendations.length > 0 && (
                <RecommendationSection
                  title="High Priority"
                  recommendations={highRecommendations}
                  priority="HIGH"
                  expandedCard={expandedCard}
                  setExpandedCard={setExpandedCard}
                  selectedRecommendation={selectedRecommendation}
                  selectRecommendation={selectRecommendation}
                />
              )}

              {/* Other Recommendations */}
              {otherRecommendations.length > 0 && (
                <RecommendationSection
                  title="Standard Recommendations"
                  recommendations={otherRecommendations}
                  priority="MEDIUM"
                  expandedCard={expandedCard}
                  setExpandedCard={setExpandedCard}
                  selectedRecommendation={selectedRecommendation}
                  selectRecommendation={selectRecommendation}
                />
              )}

              {/* Summary Stats */}
              <div className="bg-gray-50 rounded-lg p-3 mt-4">
                <div className="text-sm text-gray-600 mb-2">Recommendation Summary</div>
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div>
                    <div className="text-lg font-bold text-red-600">{criticalRecommendations.length}</div>
                    <div className="text-xs text-gray-500">Critical</div>
                  </div>
                  <div>
                    <div className="text-lg font-bold text-orange-600">{highRecommendations.length}</div>
                    <div className="text-xs text-gray-500">High Priority</div>
                  </div>
                  <div>
                    <div className="text-lg font-bold text-blue-600">{otherRecommendations.length}</div>
                    <div className="text-xs text-gray-500">Standard</div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};

// Recommendation Section Component
interface RecommendationSectionProps {
  title: string;
  recommendations: Recommendation[];
  priority: string;
  expandedCard: string | null;
  setExpandedCard: (id: string | null) => void;
  selectedRecommendation: string | null;
  selectRecommendation: (id: string | null) => void;
}

const RecommendationSection: React.FC<RecommendationSectionProps> = ({
  title,
  recommendations,
  priority,
  expandedCard,
  setExpandedCard,
  selectedRecommendation,
  selectRecommendation
}) => {
  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'CRITICAL': return 'border-red-500 bg-red-50';
      case 'HIGH': return 'border-orange-500 bg-orange-50';
      case 'MEDIUM': return 'border-blue-500 bg-blue-50';
      case 'LOW': return 'border-gray-500 bg-gray-50';
      default: return 'border-gray-300 bg-gray-50';
    }
  };

  return (
    <div className="space-y-2">
      <h3 className="font-semibold text-gray-800 flex items-center gap-2">
        {title}
        <span className="text-sm bg-gray-200 text-gray-700 px-2 py-1 rounded-full">
          {recommendations.length}
        </span>
      </h3>
      
      <div className="space-y-2 max-h-64 overflow-y-auto">
        {recommendations.map(rec => (
          <RecommendationCard
            key={rec.recommendation_id}
            recommendation={rec}
            isExpanded={expandedCard === rec.recommendation_id}
            isSelected={selectedRecommendation === rec.recommendation_id}
            onExpand={() => setExpandedCard(
              expandedCard === rec.recommendation_id ? null : rec.recommendation_id
            )}
            onSelect={() => selectRecommendation(rec.recommendation_id)}
            className={getPriorityColor(priority)}
          />
        ))}
      </div>
    </div>
  );
};

// Individual Recommendation Card
interface RecommendationCardProps {
  recommendation: Recommendation;
  isExpanded: boolean;
  isSelected: boolean;
  onExpand: () => void;
  onSelect: () => void;
  className?: string;
}

const RecommendationCard: React.FC<RecommendationCardProps> = ({
  recommendation,
  isExpanded,
  isSelected,
  onExpand,
  onSelect,
  className
}) => {
  const acceptRecommendation = useRailwayStore(state => state.acceptRecommendation);
  const rejectRecommendation = useRailwayStore(state => state.rejectRecommendation);

  const handleAccept = (e: React.MouseEvent) => {
    e.stopPropagation();
    acceptRecommendation(recommendation.recommendation_id);
  };

  const handleReject = (e: React.MouseEvent) => {
    e.stopPropagation();
    rejectRecommendation(recommendation.recommendation_id);
  };

  const getPriorityIcon = (priority: string) => {
    switch (priority) {
      case 'CRITICAL': return <AlertCircle className="w-4 h-4 text-red-600" />;
      case 'HIGH': return <Zap className="w-4 h-4 text-orange-600" />;
      case 'MEDIUM': return <Clock className="w-4 h-4 text-blue-600" />;
      case 'LOW': return <ArrowRight className="w-4 h-4 text-gray-600" />;
      default: return <Clock className="w-4 h-4 text-gray-600" />;
    }
  };

  const getActionIcon = (action: string) => {
    switch (action.toLowerCase()) {
      case 'stop': return '🛑';
      case 'reduce_speed': return '⚡';
      case 'delay_arrival': return '⏰';
      case 'assign_platform': return '🚉';
      case 'wait_for_block': return '⏸️';
      case 'alternative_route': return '🔄';
      default: return '⚠️';
    }
  };

  const isExpiring = () => {
    const expiresAt = new Date(recommendation.expires_at);
    const now = new Date();
    const minutesLeft = (expiresAt.getTime() - now.getTime()) / (1000 * 60);
    return minutesLeft < 5; // Expiring in less than 5 minutes
  };

  return (
    <div
      className={cn(
        "border rounded-lg p-3 cursor-pointer transition-all",
        className,
        isSelected && "ring-2 ring-blue-500",
        isExpiring() && "animate-pulse"
      )}
      onClick={onSelect}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            {getPriorityIcon(recommendation.priority)}
            <span className="font-semibold text-sm">
              {recommendation.train_id}
            </span>
            <span className="text-xs bg-gray-200 text-gray-700 px-2 py-1 rounded">
              {recommendation.type.replace('_', ' ')}
            </span>
            <span className="text-lg">
              {getActionIcon(recommendation.action)}
            </span>
          </div>
          
          <p className="text-sm text-gray-700 mb-2 line-clamp-2">
            {recommendation.reason}
          </p>
          
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>
              Created: {new Date(recommendation.created_at).toLocaleTimeString()}
            </span>
            <span>
              Expires: {new Date(recommendation.expires_at).toLocaleTimeString()}
            </span>
          </div>
        </div>
        
        <button
          onClick={(e) => {
            e.stopPropagation();
            onExpand();
          }}
          className="ml-2 text-gray-400 hover:text-gray-600"
        >
          <ArrowRight className={cn(
            "w-4 h-4 transition-transform",
            isExpanded && "rotate-90"
          )} />
        </button>
      </div>

      {isExpanded && (
        <div className="mt-3 pt-3 border-t space-y-3">
          {/* Detailed Information */}
          <div className="space-y-2 text-sm">
            <div>
              <span className="font-medium text-gray-700">Action Required:</span>
              <div className="bg-white rounded p-2 mt-1 border">
                {recommendation.action.replace('_', ' ').toUpperCase()}
              </div>
            </div>
            
            {recommendation.details && (
              <div>
                <span className="font-medium text-gray-700">Details:</span>
                <div className="bg-white rounded p-2 mt-1 border space-y-1">
                  {Object.entries(recommendation.details).map(([key, value]) => (
                    <div key={key} className="flex justify-between">
                      <span className="text-gray-600 capitalize">
                        {key.replace('_', ' ')}:
                      </span>
                      <span className="font-medium">
                        {typeof value === 'number' ? value : String(value)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="flex gap-2 pt-2">
            <button
              onClick={handleAccept}
              className="flex-1 bg-green-600 text-white py-2 px-3 rounded text-sm font-medium hover:bg-green-700 transition-colors flex items-center justify-center gap-1"
            >
              <CheckCircle className="w-4 h-4" />
              Accept
            </button>
            
            <button
              onClick={handleReject}
              className="flex-1 bg-red-600 text-white py-2 px-3 rounded text-sm font-medium hover:bg-red-700 transition-colors flex items-center justify-center gap-1"
            >
              <XCircle className="w-4 h-4" />
              Reject
            </button>
          </div>

          {/* Recommendation Status */}
          {recommendation.status && recommendation.status !== 'PENDING' && (
            <div className={cn(
              "text-xs text-center py-1 px-2 rounded",
              recommendation.status === 'ACCEPTED' 
                ? "bg-green-100 text-green-700"
                : recommendation.status === 'REJECTED'
                ? "bg-red-100 text-red-700"
                : "bg-gray-100 text-gray-700"
            )}>
              Status: {recommendation.status}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
