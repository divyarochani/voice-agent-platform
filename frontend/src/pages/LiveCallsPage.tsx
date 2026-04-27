import React, { useState, useEffect } from 'react';
import { useParams, useLocation, useNavigate } from 'react-router-dom';
import LiveCallQueue from '@/components/calls/LiveCallQueue';
import api from '@/services/api';

interface RealtimeUpdate {
  id: string;
  timestamp: string;
  type: 'interested' | 'not_interested' | 'hung_up' | 'callback_requested' | 'answered' | 'no_answer';
  customerName: string;
  phone: string;
  message: string;
  agentName: string;
}

const LiveCallsPage: React.FC = () => {
  const [leadsCount, setLeadsCount] = useState<number>(0);
  const [agentInfo, setAgentInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [realtimeUpdates, setRealtimeUpdates] = useState<RealtimeUpdate[]>([]);
  
  // Get agent ID from URL params or query string
  const params = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const searchParams = new URLSearchParams(location.search);
  
  // Try different parameter names: id (from route), agent_id, agentId
  const agentId = params.id || params.agentId || searchParams.get('agent_id') || searchParams.get('agentId');

  console.log('🔍 URL Debug Info:');
  console.log('  Route params:', params);
  console.log('  Search params:', Object.fromEntries(searchParams.entries()));
  console.log('  Extracted agentId:', agentId);

  // Add real-time update to the list
  const addRealtimeUpdate = (update: Omit<RealtimeUpdate, 'id' | 'timestamp'>) => {
    const newUpdate: RealtimeUpdate = {
      ...update,
      id: `update_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date().toLocaleTimeString()
    };
    
    setRealtimeUpdates(prev => [newUpdate, ...prev.slice(0, 19)]); // Keep last 20 updates
    
    // Show browser notification for important updates
    if ('Notification' in window && Notification.permission === 'granted') {
      const emoji = update.type === 'interested' ? '✅' : 
                   update.type === 'not_interested' ? '🚫' : 
                   update.type === 'hung_up' ? '📴' : 
                   update.type === 'callback_requested' ? '📞' : '📞';
      
      new Notification(`${emoji} ${update.customerName}`, {
        body: update.message,
        icon: '/favicon.ico'
      });
    }
  };

  // Request notification permission
  useEffect(() => {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  }, []);

  // Load agent-specific leads count
  useEffect(() => {
    const loadAgentLeadsCount = async () => {
      setLoading(true);
      try {
        if (agentId) {
          console.log('🔍 Loading leads for agent:', agentId);
          
          // First get agent info - check if agentId is ObjectId or agent_id
          let actualAgentId = agentId;
          try {
            const agentResponse = await api.get('/api/live-calls/agents-for-testing');
            if (agentResponse.data && agentResponse.data.agents) {
              // Try to find agent by agent_id first
              let agent = agentResponse.data.agents.find((a: any) => a.agent_id === agentId);
              
              // If not found, try to find by MongoDB ObjectId (this is likely the case)
              if (!agent) {
                console.log('🔍 Agent not found by agent_id, trying to find by ObjectId...');
                // Use the new public endpoint to get agent by MongoDB ObjectId
                try {
                  const singleAgentResponse = await api.get(`/api/live-calls/agent-by-id/${agentId}`);
                  if (singleAgentResponse.data && singleAgentResponse.data.agent) {
                    agent = singleAgentResponse.data.agent;
                    actualAgentId = agent.agent_id; // Use the actual agent_id for leads filtering
                    console.log('✅ Found agent by ObjectId:', agent.campaign_name, 'Agent ID:', actualAgentId);
                  }
                } catch (error) {
                  console.log('⚠️ Could not fetch agent by ObjectId:', error);
                }
              }
              
              if (agent) {
                setAgentInfo(agent);
                console.log('✅ Found agent:', agent.name || agent.campaign_name);
              } else {
                console.log('⚠️ Agent not found in any way');
              }
            }
          } catch (error) {
            console.error('❌ Error loading agent info:', error);
          }
          
          // Get leads for this specific agent using the actual agent_id
          const leadsResponse = await api.get(`/api/live-calls/leads-for-testing${actualAgentId ? `?agent_id=${actualAgentId}` : ''}`);
          if (leadsResponse.data) {
            const { total_count, filtered, agent_id: responseAgentId } = leadsResponse.data;
            
            setLeadsCount(total_count || 0);
            console.log(`✅ ${filtered ? `Agent ${responseAgentId}` : 'Total'} has ${total_count} leads`);
            
            if (leadsResponse.data.leads && leadsResponse.data.leads.length > 0) {
              console.log('Sample leads:', leadsResponse.data.leads.slice(0, 3).map((l: any) => ({ 
                name: l.name, 
                agent_id: l.agent_id 
              })));
            }
          } else {
            console.log('⚠️ No leads data in response');
            setLeadsCount(0);
          }
        } else {
          // No agent ID - show total leads count
          console.log('⚠️ No agent ID found in URL, showing total leads');
          const response = await api.get('/api/live-calls/leads-for-testing');
          if (response.data) {
            const { total_count } = response.data;
            setLeadsCount(total_count || 0);
            console.log('✅ Total leads count:', total_count);
          } else {
            setLeadsCount(0);
          }
        }
      } catch (error) {
        console.error('❌ Error loading leads count:', error);
        setLeadsCount(0);
      } finally {
        setLoading(false);
      }
    };

    loadAgentLeadsCount();
  }, [agentId]);

  const getUpdateIcon = (type: string) => {
    switch (type) {
      case 'interested': return '✅';
      case 'not_interested': return '🚫';
      case 'hung_up': return '📴';
      case 'callback_requested': return '📞';
      case 'answered': return '📞';
      case 'no_answer': return '🔇';
      default: return '📞';
    }
  };

  const getUpdateColor = (type: string) => {
    switch (type) {
      case 'interested': return 'bg-green-50 border-green-200 text-green-800';
      case 'not_interested': return 'bg-red-50 border-red-200 text-red-800';
      case 'hung_up': return 'bg-orange-50 border-orange-200 text-orange-800';
      case 'callback_requested': return 'bg-blue-50 border-blue-200 text-blue-800';
      case 'answered': return 'bg-green-50 border-green-200 text-green-800';
      case 'no_answer': return 'bg-gray-50 border-gray-200 text-gray-800';
      default: return 'bg-gray-50 border-gray-200 text-gray-800';
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back Button */}
        <div className="mb-6">
          <button
            onClick={() => navigate(-1)}
            className="inline-flex items-center px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            Back
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Agent Info & Live Updates */}
          <div className="lg:col-span-1 space-y-6">
            {/* Agent-specific Leads Info */}
            <div className="bg-white rounded-lg border p-6">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-lg font-semibold text-gray-900">Available Leads</h3>
                {agentInfo && (
                  <div className="text-sm text-gray-500">
                    Agent: {agentInfo.name}
                  </div>
                )}
              </div>
              
              {loading ? (
                <div className="text-2xl font-bold text-gray-400">Loading...</div>
              ) : (
                <div className="text-3xl font-bold text-blue-600">{leadsCount}</div>
              )}
              
              <div className="text-sm text-gray-600">
                {agentId ? `leads assigned to this agent` : 'total leads available for calling'}
              </div>
            </div>

            {/* Real-time Updates Feed */}
            <div className="bg-white rounded-lg border">
              <div className="p-4 border-b">
                <h3 className="text-lg font-semibold text-gray-900">Live Updates</h3>
                <p className="text-sm text-gray-600">Real-time call outcomes</p>
              </div>
              <div className="p-4 max-h-96 overflow-y-auto">
                {realtimeUpdates.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">
                    <div className="text-4xl mb-2">📡</div>
                    <p>Waiting for live updates...</p>
                    <p className="text-xs mt-1">Start some calls to see real-time outcomes</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {realtimeUpdates.map((update) => (
                      <div
                        key={update.id}
                        className={`p-3 rounded-lg border ${getUpdateColor(update.type)}`}
                      >
                        <div className="flex items-start space-x-3">
                          <div className="text-lg">{getUpdateIcon(update.type)}</div>
                          <div className="flex-1 min-w-0">
                            <div className="font-medium text-sm">
                              {update.customerName}
                            </div>
                            <div className="text-xs text-gray-600 mb-1">
                              {update.phone} • {update.agentName}
                            </div>
                            <div className="text-sm">
                              {update.message}
                            </div>
                            <div className="text-xs text-gray-500 mt-1">
                              {update.timestamp}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Right Column - Live Call Queue */}
          <div className="lg:col-span-2">
            <LiveCallQueue 
              onRealtimeUpdate={addRealtimeUpdate} 
              agentId={agentInfo?.agent_id}  // Pass agent_id to join room
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default LiveCallsPage;