import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { agentService } from '@/services/agent.service';
import { callService } from '@/services/call.service';
import { questionnaireService } from '@/services/questionnaire.service';
import { useAuthStore } from '@/store/authStore';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: string;
  trendUp?: boolean;
}

function StatCard({ title, value, subtitle, trend, trendUp }: StatCardProps) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-sm transition-shadow">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
          {subtitle && (
            <p className="text-sm text-gray-500 mt-1">{subtitle}</p>
          )}
        </div>
        {trend && (
          <div className={`text-sm font-medium ${trendUp ? 'text-green-600' : 'text-gray-500'}`}>
            {trend}
          </div>
        )}
      </div>
    </div>
  );
}

export function ModernDashboard() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: agentsData, isLoading: agentsLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: async () => {
      const response = await agentService.list();
      return response.data?.agents || [];
    },
    staleTime: 30000, // Consider data stale after 30 seconds
    refetchOnWindowFocus: true, // Refetch when window gets focus
    refetchInterval: 60000, // Refetch every minute
  });

  const { data: dashData, isLoading: dashLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: callService.dashboard
  });

  // Check if user has completed questionnaire
  const { data: questionnaireData } = useQuery({
    queryKey: ['user-questionnaire'],
    queryFn: questionnaireService.getUserQuestionnaire,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // Launch agent mutation
  const launchMutation = useMutation({
    mutationFn: (agentId: string) => agentService.launch(agentId),
    onSuccess: (response, agentId) => {
      const agent = agents.find(a => a._id === agentId);
      toast.success(`${agent?.campaign_name || 'Agent'} launched successfully!`);
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
    onError: (error: any, agentId) => {
      const agent = agents.find(a => a._id === agentId);
      toast.error(`Failed to launch ${agent?.campaign_name || 'agent'}: ${error?.response?.data?.message || error.message}`);
    }
  });

  // Pause/Resume agent mutation
  const pauseMutation = useMutation({
    mutationFn: (agentId: string) => agentService.pause(agentId),
    onSuccess: (response, agentId) => {
      const agent = agents.find(a => a._id === agentId);
      const action = agent?.status === 'running' ? 'paused' : 'resumed';
      toast.success(`${agent?.campaign_name || 'Agent'} ${action} successfully!`);
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
    onError: (error: any, agentId) => {
      const agent = agents.find(a => a._id === agentId);
      toast.error(`Failed to pause/resume ${agent?.campaign_name || 'agent'}: ${error?.response?.data?.message || error.message}`);
    }
  });

  const hasCompletedQuestionnaire = !!questionnaireData;

  const agents = agentsData || [];
  const stats = dashData?.data || { total_calls: 0, interested: 0, active_agents: 0, revenue: 0 };

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              Good afternoon, {user?.business_name || 'User'}
            </h1>
            <p className="text-gray-600 mt-1">
              Here's what's happening with your AI agents today.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/agents/new/step1')}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm rounded-lg transition-colors"
            >
              <span>+</span>
              Create Agent
            </button>
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <StatCard
          title="Active calls"
          value={stats.active_calls || 0}
          subtitle="Currently running"
        />
        <StatCard
          title="Total calls"
          value={stats.total_calls || 0}
          subtitle="This month"
          trend="↑ 12%"
          trendUp={true}
        />
        <StatCard
          title="Interested leads"
          value={stats.interested || 0}
          subtitle="Conversion rate"
        />
        <StatCard
          title="Active agents"
          value={agents.length}
          subtitle="Running campaigns"
        />
      </div>

      {/* Business Profile Prompt - Only show if questionnaire not completed */}
      {!hasCompletedQuestionnaire && (
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl border border-blue-200 p-6 mb-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900">Know Your Business Profile</h3>
                <p className="text-gray-600">
                  Help us create better AI agents by answering 10 quick questions about your business
                </p>
              </div>
            </div>
            <button
              onClick={() => navigate('/know-your-business')}
              className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm rounded-lg transition-colors"
            >
              Start Questionnaire
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* Agents Section */}
      <div className="bg-white rounded-xl border border-gray-200">
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-gray-900">Your Agents</h2>
              <p className="text-sm text-gray-600">Manage your AI calling agents</p>
            </div>
            <button
              onClick={() => navigate('/agents/new/step1')}
              className="text-blue-600 hover:text-blue-700 font-medium text-sm"
            >
              Create new agent
            </button>
          </div>
        </div>

        <div className="p-6">
          {agentsLoading ? (
            <div className="space-y-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="animate-pulse">
                  <div className="h-16 bg-gray-200 rounded-lg"></div>
                </div>
              ))}
            </div>
          ) : agents.length > 0 ? (
            <div className="space-y-4">
              {agents.map((agent: any) => (
                <div
                  key={agent._id}
                  className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                      <span className="text-blue-600 font-medium">🤖</span>
                    </div>
                    <div>
                      <h3 className="font-medium text-gray-900">{agent.campaign_name || agent.name}</h3>
                      <p className="text-sm text-gray-600">
                        {agent.leads_count || 0} leads • {agent.interested_count || 0} interested
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
                      agent.status === 'running' 
                        ? 'bg-green-100 text-green-700' 
                        : agent.status === 'paused'
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-gray-100 text-gray-600'
                    }`}>
                      <div className={`w-1.5 h-1.5 rounded-full ${
                        agent.status === 'running' 
                          ? 'bg-green-500' 
                          : agent.status === 'paused'
                          ? 'bg-yellow-500'
                          : 'bg-gray-400'
                      }`}></div>
                      {agent.status || 'ready'}
                    </span>
                    
                    {/* Action Buttons */}
                    <div className="flex items-center gap-2">
                      {(agent.status === 'ready' || agent.status === 'pending') && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            launchMutation.mutate(agent._id);
                          }}
                          disabled={launchMutation.isPending}
                          className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium rounded-md transition-colors disabled:opacity-50"
                        >
                          {launchMutation.isPending ? '...' : '▶ Launch'}
                        </button>
                      )}
                      
                      {agent.status === 'running' && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            pauseMutation.mutate(agent._id);
                          }}
                          disabled={pauseMutation.isPending}
                          className="inline-flex items-center gap-1 px-3 py-1.5 bg-yellow-600 hover:bg-yellow-700 text-white text-xs font-medium rounded-md transition-colors disabled:opacity-50"
                        >
                          {pauseMutation.isPending ? '...' : '⏸ Pause'}
                        </button>
                      )}
                      
                      {agent.status === 'paused' && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            pauseMutation.mutate(agent._id);
                          }}
                          disabled={pauseMutation.isPending}
                          className="inline-flex items-center gap-1 px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white text-xs font-medium rounded-md transition-colors disabled:opacity-50"
                        >
                          {pauseMutation.isPending ? '...' : '▶ Resume'}
                        </button>
                      )}
                      
                      <button 
                        onClick={() => navigate(`/agents/${agent._id}/live`)}
                        className="text-gray-400 hover:text-gray-600 p-1"
                      >
                        →
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <span className="text-2xl">🤖</span>
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No agents yet</h3>
              <p className="text-gray-600 mb-4">Create your first AI calling agent to get started.</p>
              <button
                onClick={() => navigate('/agents/new/step1')}
                className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm rounded-lg transition-colors"
              >
                <span>+</span>
                Create Agent
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}