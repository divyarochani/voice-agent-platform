import React from 'react';
import { Card } from '../components/ui/Card';

// Test component to verify display logic works with hardcoded data
export const TestAnalysisDisplay: React.FC = () => {
  // Hardcoded test data to verify display logic
  const testAnalysisResult = {
    id: "test123",
    userId: "user123", 
    answers: [],
    completedAt: "2024-01-01T00:00:00",
    createdAt: "2024-01-01T00:00:00",
    
    // Test analysis data
    industryCategory: "retail",
    businessSizeEstimate: "small",
    salesMaturity: "developing",
    automationReadiness: "medium",
    recommendedAgentTypes: ["lead_qualification", "follow_up_nurturing"],
    keyChallenges: ["Lead generation", "Customer acquisition", "Sales process optimization"],
    keyValuePropositions: ["Improved response time", "24/7 availability"],
    targetMarketSummary: "Students and young professionals looking for convenient food options"
  };

  console.log('TEST - Rendering with test data:', testAnalysisResult);

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-4xl mx-auto px-4">
        <h1 className="text-2xl font-bold mb-6">Test Analysis Display</h1>
        
        {/* Test the exact same display logic */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Business Analysis</h3>
            <div className="space-y-3">
              <div>
                <span className="text-sm font-medium text-gray-500">Industry:</span>
                <p className="text-gray-900 capitalize">{testAnalysisResult.industryCategory}</p>
              </div>
              <div>
                <span className="text-sm font-medium text-gray-500">Business Size:</span>
                <p className="text-gray-900 capitalize">{testAnalysisResult.businessSizeEstimate}</p>
              </div>
              <div>
                <span className="text-sm font-medium text-gray-500">Sales Maturity:</span>
                <p className="text-gray-900 capitalize">{testAnalysisResult.salesMaturity}</p>
              </div>
              <div>
                <span className="text-sm font-medium text-gray-500">Automation Readiness:</span>
                <p className="text-gray-900 capitalize">{testAnalysisResult.automationReadiness}</p>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Recommended Agents</h3>
            <div className="space-y-2">
              {testAnalysisResult.recommendedAgentTypes?.map((agentType, index) => (
                <div key={index} className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-blue-600 rounded-full"></div>
                  <span className="text-gray-900">{agentType}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Key Challenges</h3>
            <div className="space-y-2">
              {testAnalysisResult.keyChallenges?.map((challenge, index) => (
                <div key={index} className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                  <span className="text-gray-900">{challenge}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Value Propositions</h3>
            <div className="space-y-2">
              {testAnalysisResult.keyValuePropositions?.map((value, index) => (
                <div key={index} className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span className="text-gray-900">{value}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {testAnalysisResult.targetMarketSummary && (
          <Card className="p-6 mt-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Target Market Summary</h3>
            <p className="text-gray-700">{testAnalysisResult.targetMarketSummary}</p>
          </Card>
        )}
      </div>
    </div>
  );
};