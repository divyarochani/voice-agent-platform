import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { agentService } from '@/services/agent.service';
import { useAuthStore } from '@/store/authStore';

export default function AllResultsPage() {
  const navigate = useNavigate();
  const { user } = useAuthStore();

  const { data: agentsData, isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: agentService.list,
    refetchInterval: 5000, // Refresh every 5 seconds to show updated statuses
  });

  const agents = agentsData?.data?.agents || [];
  const completedAgents = agents.filter((agent: any) => 
    agent.status === 'completed' || (agent.leads_count > 0 && agent.interested_count >= 0)
  );

  const totalStats = agents.reduce((acc, agent) => ({
    totalCalls: acc.totalCalls + (agent.leads_count || 0),
    interested: acc.interested + (agent.interested_count || 0),
    campaigns: acc.campaigns + 1
  }), { totalCalls: 0, interested: 0, campaigns: 0 });

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-green-50 text-green-700 text-sm font-medium rounded-full border border-green-200 mb-4">
            <span className="w-2 h-2 bg-green-500 rounded-full"></span>
            Campaign Results
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Results Dashboard
          </h1>
          <p className="text-gray-600">
            View performance metrics and outcomes from all your campaigns
          </p>
        </div>

        {/* Overall Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Calls</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">{totalStats.totalCalls}</p>
              </div>
              <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center">
                <span className="text-xl">📞</span>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Interested Leads</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">{totalStats.interested}</p>
              </div>
              <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center">
                <span className="text-xl">✅</span>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Conversion Rate</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {totalStats.totalCalls > 0 ? Math.round((totalStats.interested / totalStats.totalCalls) * 100) : 0}%
                </p>
              </div>
              <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center">
                <span className="text-xl">📊</span>
              </div>
            </div>
          </div>
        </div>

        {/* Agents Results */}
        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="animate-pulse">
                <div className="h-24 bg-gray-200 rounded-xl"></div>
              </div>
            ))}
          </div>
        ) : agents.length > 0 ? (
          <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-200">
              <h2 className="text-lg font-semibold text-gray-900">Campaign Performance</h2>
              <p className="text-sm text-gray-600">Detailed results for each agent</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Campaign
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Total Calls
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Interested
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Conversion
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {agents.map((agent: any) => (
                    <tr key={agent._id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center mr-3">
                            <span className="text-blue-600 font-medium">🤖</span>
                          </div>
                          <div>
                            <div className="text-sm font-medium text-gray-900">
                              {agent.campaign_name || agent.name}
                            </div>
                            <div className="text-sm text-gray-500">{agent.agent_id}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          agent.status === 'running' 
                            ? 'bg-green-100 text-green-800'
                            : agent.status === 'completed'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}>
                          {agent.status || 'ready'}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {agent.leads_count || 0}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {agent.interested_count || 0}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {agent.leads_count > 0 
                          ? Math.round(((agent.interested_count || 0) / agent.leads_count) * 100)
                          : 0
                        }%
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button
                          onClick={() => navigate(`/agents/${agent._id}/results`)}
                          className="text-blue-600 hover:text-blue-900"
                        >
                          View Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl">📊</span>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No results yet</h3>
            <p className="text-gray-600 mb-6">Create and launch your first agent to see results</p>
            <button
              onClick={() => navigate('/agents/new/step1')}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors"
            >
              Create Agent
            </button>
          </div>
        )}
      </div>
    </ModernLayout>
  );
}