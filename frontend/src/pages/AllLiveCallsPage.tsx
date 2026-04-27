import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { agentService } from '@/services/agent.service';
import { useAuthStore } from '@/store/authStore';

export default function AllLiveCallsPage() {
  const navigate = useNavigate();
  const { user } = useAuthStore();

  const { data: agentsData, isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: agentService.list,
    refetchInterval: 3000, // Refresh every 3 seconds for live data
  });

  const agents = agentsData?.data?.agents || [];
  const runningAgents = agents.filter((agent: any) => agent.status === 'running');

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-red-50 text-red-700 text-sm font-medium rounded-full border border-red-200 mb-4">
            <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse"></div>
            Live Monitoring
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Live Calls Dashboard
          </h1>
          <p className="text-gray-600">
            Monitor all your active AI calling campaigns in real-time
          </p>
        </div>

        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="animate-pulse">
                <div className="h-24 bg-gray-200 rounded-xl"></div>
              </div>
            ))}
          </div>
        ) : runningAgents.length > 0 ? (
          <div className="space-y-4">
            {runningAgents.map((agent: any) => (
              <div
                key={agent._id}
                className="bg-white border border-gray-200 rounded-xl p-6 hover:shadow-md transition-all cursor-pointer"
                onClick={() => navigate(`/agents/${agent._id}/live`)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-gradient-to-br from-red-500 to-pink-500 rounded-xl flex items-center justify-center text-white text-xl">
                      📞
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900">
                        {agent.campaign_name || agent.name}
                      </h3>
                      <p className="text-sm text-gray-600">
                        Agent ID: {agent.agent_id} • {agent.leads_count || 0} leads
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <div className="text-sm font-medium text-gray-900">
                        {agent.interested_count || 0} interested
                      </div>
                      <div className="text-xs text-gray-500">
                        {Math.round(((agent.interested_count || 0) / (agent.leads_count || 1)) * 100)}% conversion
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium bg-red-100 text-red-700">
                      <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse"></div>
                      Live
                    </span>
                    <button className="text-gray-400 hover:text-gray-600">
                      →
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl">📞</span>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No active calls</h3>
            <p className="text-gray-600 mb-6">
              {agents.length > 0 
                ? 'Launch an agent to start making calls'
                : 'Create your first agent to get started'
              }
            </p>
            <button
              onClick={() => navigate(agents.length > 0 ? '/dashboard' : '/agents/new/step1')}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors"
            >
              {agents.length > 0 ? 'Go to Dashboard' : 'Create Agent'}
            </button>
          </div>
        )}
      </div>
    </ModernLayout>
  );
}