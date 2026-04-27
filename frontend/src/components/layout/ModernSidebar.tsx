import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { useAgentStore } from '@/store/agentStore';
import { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { useQuery } from '@tanstack/react-query';
import { agentService } from '@/services/agent.service';
import { leadService } from '@/services/lead.service';
import { businessService } from '@/services/business.service';
import type { BusinessProfile } from '@/types/business.types';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z" />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5a2 2 0 012-2h4a2 2 0 012 2v6H8V5z" />
    </svg>
  )},
  { name: 'Live Calls', href: '/live-calls', icon: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z" />
    </svg>
  )},
  { name: 'Results', href: '/results', icon: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  )},
  { name: 'Settings', href: '/settings', icon: (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
    </svg>
  )},
];

const agentSteps = [
  { 
    name: 'Step 1: Campaign Goal', 
    href: '/agents/new/step1', 
    step: 1,
    description: 'Define goal & generate script'
  },
  { 
    name: 'Step 2: Add Leads', 
    href: '/agents/new/step2', 
    step: 2,
    description: 'Upload contacts & leads'
  },
  { 
    name: 'Step 3: Launch Agent', 
    href: '/agents/new/step3', 
    step: 3,
    description: 'Build & deploy agent'
  },
];

export function ModernSidebar() {
  const { user, logout } = useAuthStore();
  const { draftCampaign } = useAgentStore();
  const navigate = useNavigate();
  const location = useLocation();
  
  // Check if we're on any agent creation page
  const isOnAgentCreation = location.pathname.startsWith('/agents/new');
  const [showAgentSteps, setShowAgentSteps] = useState(true); // Always show by default
  const [showLeads, setShowLeads] = useState(false);
  
  // Fetch agents and their leads
  const { data: agentsData, refetch: refetchAgents, error: agentsError, isLoading: agentsLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: async () => {
      console.log('DEBUG - Fetching agents...');
      try {
        const response = await agentService.list();
        console.log('DEBUG - Raw agents response:', response);
        console.log('DEBUG - Response data:', response.data);
        // Backend returns {agents: [...]} so we need response.data.agents
        return response.data?.agents || [];
      } catch (error) {
        console.error('DEBUG - Agents fetch error:', error);
        throw error;
      }
    },
    staleTime: 30000, // Consider data stale after 30 seconds
    refetchOnWindowFocus: true, // Refetch when window gets focus
    refetchInterval: 60000, // Refetch every minute
  });

  // Fetch business profile for logo
  const { data: businessProfile } = useQuery({
    queryKey: ['business-profile'],
    queryFn: async () => {
      try {
        console.log('DEBUG - Fetching business profile...');
        const response = await businessService.get();
        console.log('DEBUG - Business profile response:', response);
        console.log('DEBUG - Business profile data:', response.data);
        console.log('DEBUG - Full business profile object:', JSON.stringify(response.data, null, 2));
        return response.data as BusinessProfile;
      } catch (error) {
        console.log('DEBUG - No business profile found:', error);
        return null;
      }
    },
    staleTime: 300000, // 5 minutes
  });

  // Debug business profile
  useEffect(() => {
    console.log('DEBUG - Business profile state:', businessProfile);
    console.log('DEBUG - Logo URL:', businessProfile?.logo_url);
    console.log('DEBUG - Is placeholder?', businessProfile?.logo_url?.includes('placeholder'));
  }, [businessProfile]);

  // Auto-expand leads section if there are agents
  useEffect(() => {
    console.log('DEBUG - Agents data changed:', {
      agentsData,
      length: agentsData?.length,
      isArray: Array.isArray(agentsData),
      agentsError,
      agentsLoading
    });
    
    if (agentsData && agentsData.length > 0) {
      setShowLeads(true);
      console.log('DEBUG - Agents data in sidebar:', agentsData);
    } else {
      console.log('DEBUG - No agents data:', agentsData);
    }
  }, [agentsData, agentsError, agentsLoading]);
  
  // Auto-expand when navigating to agent creation pages
  useEffect(() => {
    if (isOnAgentCreation) {
      setShowAgentSteps(true);
    }
  }, [isOnAgentCreation]);
  
  // Refetch agents when location changes to ensure fresh data
  useEffect(() => {
    refetchAgents();
  }, [location.pathname, refetchAgents]);
  
  // Get current step number
  const getCurrentStep = () => {
    if (location.pathname.includes('step1')) return 1;
    if (location.pathname.includes('step2')) return 2;
    if (location.pathname.includes('step3')) return 3;
    // If we're on live calls or other agent pages, and we have completed steps, show step 3 as current
    if (location.pathname.includes('/agents/') && agentsData && agentsData.length > 0) {
      return 3;
    }
    return 0;
  };
  
  // Check if steps are actually completed based on data, not just URL
  const isStepCompleted = (stepNumber: number) => {
    // Check actual data completion, not just URL navigation
    if (stepNumber === 1) {
      // Step 1 is completed if we have campaign name and goal text
      return !!(draftCampaign.campaign_name && draftCampaign.goal_text);
    }
    
    if (stepNumber === 2) {
      // Step 2 is completed if we have leads data AND step 1 is completed
      const hasStep1Data = !!(draftCampaign.campaign_name && draftCampaign.goal_text);
      const hasStep2Data = !!(draftCampaign.leads_count && draftCampaign.leads_source);
      return hasStep1Data && hasStep2Data;
    }
    
    if (stepNumber === 3) {
      // Step 3 is completed if we have agents created (successful launch)
      const hasStep1Data = !!(draftCampaign.campaign_name && draftCampaign.goal_text);
      const hasStep2Data = !!(draftCampaign.leads_count && draftCampaign.leads_source);
      const hasAgents = !!(agentsData && agentsData.length > 0);
      return hasStep1Data && hasStep2Data && hasAgents;
    }
    
    return false;
  };

  // Check if a step can be accessed (previous steps must be completed)
  const canAccessStep = (stepNumber: number) => {
    if (stepNumber === 1) return true; // Step 1 is always accessible
    if (stepNumber === 2) return isStepCompleted(1); // Step 2 requires step 1 completion
    if (stepNumber === 3) return isStepCompleted(1) && isStepCompleted(2); // Step 3 requires both previous steps
    return false;
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="flex h-screen w-64 flex-col bg-gray-50 border-r border-gray-200">
      {/* Logo */}
      <div className="flex h-16 items-center px-4 border-b border-gray-200 bg-white">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-purple-600 rounded-lg flex items-center justify-center shadow-sm">
            <span className="text-white font-bold text-sm">KA</span>
          </div>
          <span className="text-lg font-bold text-gray-900">Kainskep Agent</span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-6 space-y-2">
        {/* Dashboard */}
        <NavLink
          to="/dashboard"
          className={({ isActive }) =>
            `group flex items-center gap-3 px-3 py-2.5 text-sm font-medium rounded-lg transition-all duration-200 ${
              isActive
                ? 'bg-white text-blue-700 shadow-sm border border-blue-100'
                : 'text-gray-700 hover:text-gray-900 hover:bg-white/60'
            }`
          }
        >
          {({ isActive }) => (
            <>
              <span className={`flex-shrink-0 transition-colors ${isActive ? 'text-blue-600' : 'text-gray-500 group-hover:text-gray-700'}`}>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 5a2 2 0 012-2h4a2 2 0 012 2v6H8V5z" />
                </svg>
              </span>
              Dashboard
            </>
          )}
        </NavLink>
        
        {/* Create Agent Section - Right after Dashboard */}
        <div>
          <button
            onClick={() => setShowAgentSteps(!showAgentSteps)}
            className={`group flex items-center justify-between w-full px-3 py-2.5 text-sm font-medium rounded-lg transition-all duration-200 ${
              isOnAgentCreation
                ? 'bg-white text-blue-700 shadow-sm border border-blue-100'
                : 'text-gray-700 hover:text-gray-900 hover:bg-white/60'
            }`}
          >
            <div className="flex items-center gap-3">
              <span className={`flex-shrink-0 transition-colors ${isOnAgentCreation ? 'text-blue-600' : 'text-gray-500 group-hover:text-gray-700'}`}>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                </svg>
              </span>
              Create Agent
            </div>
            <svg 
              className={`w-4 h-4 transition-transform duration-200 ${showAgentSteps ? 'rotate-90' : ''} ${isOnAgentCreation ? 'text-blue-600' : 'text-gray-400'}`} 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </button>
          
          {/* Agent Creation Steps */}
          {showAgentSteps && (
            <div className="mt-2 ml-6 space-y-1">
              {agentSteps.map((step) => {
                const isCurrentStep = getCurrentStep() === step.step;
                const isCompleted = isStepCompleted(step.step);
                const canAccess = canAccessStep(step.step);
                
                const handleStepClick = (e: React.MouseEvent) => {
                  if (!canAccess) {
                    e.preventDefault();
                    if (step.step === 2) {
                      toast.error('Please complete Step 1 first');
                    } else if (step.step === 3) {
                      toast.error('Please complete Steps 1 and 2 first');
                    }
                    return;
                  }
                };
                
                return (
                  <NavLink
                    key={step.href}
                    to={step.href}
                    onClick={handleStepClick}
                    className={`group flex items-center gap-3 px-3 py-2 text-xs rounded-md transition-all duration-200 ${
                      !canAccess
                        ? 'text-gray-400 cursor-not-allowed opacity-60'
                        : isCurrentStep
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : isCompleted
                        ? 'text-green-600 hover:bg-green-50'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                    }`}
                  >
                    <div className={`w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${
                      !canAccess
                        ? 'bg-gray-200 text-gray-400'
                        : isCurrentStep
                        ? 'bg-blue-500 text-white'
                        : isCompleted
                        ? 'bg-green-500 text-white'
                        : 'bg-gray-200 text-gray-500'
                    }`}>
                      {isCompleted ? '✓' : step.step}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium truncate">{step.name.replace('Step ' + step.step + ': ', '')}</div>
                      <div className="text-xs opacity-75 truncate">{step.description}</div>
                    </div>
                  </NavLink>
                );
              })}
            </div>
          )}
        </div>
        
        {/* Leads Section */}
        <div>
          <button
            onClick={() => setShowLeads(!showLeads)}
            className="group flex items-center justify-between w-full px-3 py-2.5 text-sm font-medium rounded-lg transition-all duration-200 text-gray-700 hover:text-gray-900 hover:bg-white/60"
          >
            <div className="flex items-center gap-3">
              <span className="flex-shrink-0 transition-colors text-gray-500 group-hover:text-gray-700">
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </span>
              Leads & Campaigns
              {/* Debug refresh button - remove after testing */}
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  console.log('Manual refresh clicked');
                  refetchAgents().then(result => {
                    console.log('Refetch result:', result);
                    const agents = result.data || [];
                    toast.success(`Refreshed: ${agents.length} agents found`);
                  }).catch(error => {
                    console.error('Refetch error:', error);
                    toast.error(`Refresh error: ${error.message}`);
                  });
                }}
                className="text-xs text-blue-600 hover:text-blue-700 ml-1"
                title="Refresh agents list"
              >
                🔄
              </button>
            </div>
            <div className="flex items-center gap-2">
              {agentsData && agentsData.length > 0 && (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-600">
                  {agentsData.length}
                </span>
              )}
              <svg 
                className={`w-4 h-4 transition-transform duration-200 ${showLeads ? 'rotate-90' : ''} text-gray-400`} 
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </div>
          </button>
          
          {/* Leads and Campaigns List */}
          {showLeads && (
            <div className="mt-2 ml-6 space-y-1 max-h-64 overflow-y-auto">
              {agentsData && agentsData.length > 0 ? (
                agentsData.map((agent: any) => (
                  <div key={agent._id} className="space-y-1">
                    <div className="flex items-center gap-2 px-3 py-2 text-xs rounded-md bg-gray-50 border border-gray-200">
                      <div className={`w-2 h-2 rounded-full flex-shrink-0 ${
                        agent.status === 'running' ? 'bg-green-500' :
                        agent.status === 'ready' ? 'bg-blue-500' :
                        agent.status === 'paused' ? 'bg-yellow-500' :
                        agent.status === 'completed' ? 'bg-gray-500' :
                        'bg-gray-300'
                      }`} />
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-gray-900 truncate">{agent.campaign_name}</div>
                        <div className="text-xs text-gray-500 truncate">
                          {agent.agent_id} • {agent.leads_count || 0} leads
                        </div>
                      </div>
                      <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium ${
                        agent.status === 'running' ? 'bg-green-100 text-green-700' :
                        agent.status === 'ready' ? 'bg-blue-100 text-blue-700' :
                        agent.status === 'paused' ? 'bg-yellow-100 text-yellow-700' :
                        agent.status === 'completed' ? 'bg-gray-100 text-gray-700' :
                        'bg-gray-100 text-gray-600'
                      }`}>
                        {agent.status}
                      </span>
                    </div>
                    
                    {/* Quick Actions for each campaign */}
                    <div className="ml-4 flex gap-1">
                      <button
                        onClick={() => navigate(`/agents/${agent._id}/leads`)}
                        className="flex-1 px-2 py-1 text-xs text-gray-600 hover:text-blue-600 hover:bg-blue-50 rounded transition-colors"
                      >
                        📋 View Leads
                      </button>
                      <button
                        onClick={() => navigate(`/agents/${agent._id}/live`)}
                        className="flex-1 px-2 py-1 text-xs text-gray-600 hover:text-green-600 hover:bg-green-50 rounded transition-colors"
                      >
                        📞 Live Calls
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="px-3 py-4 text-center">
                  <div className="text-gray-400 text-xs">
                    <div className="w-8 h-8 mx-auto mb-2 rounded-full bg-gray-100 flex items-center justify-center">
                      📋
                    </div>
                    No campaigns yet
                    <div className="mt-1">
                      <button
                        onClick={() => navigate('/agents/new/step1')}
                        className="text-blue-600 hover:text-blue-700 font-medium"
                      >
                        Create your first agent
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
        
        {/* Rest of Navigation Items */}
        {navigation.slice(1).map((item) => (
          <NavLink
            key={item.name}
            to={item.href}
            className={({ isActive }) =>
              `group flex items-center gap-3 px-3 py-2.5 text-sm font-medium rounded-lg transition-all duration-200 ${
                isActive
                  ? 'bg-white text-blue-700 shadow-sm border border-blue-100'
                  : 'text-gray-700 hover:text-gray-900 hover:bg-white/60'
              }`
            }
          >
            {({ isActive }) => (
              <>
                <span className={`flex-shrink-0 transition-colors ${isActive ? 'text-blue-600' : 'text-gray-500 group-hover:text-gray-700'}`}>
                  {item.icon}
                </span>
                {item.name}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User Profile */}
      <div className="border-t border-gray-200 bg-white p-3">
        <div className="flex items-center gap-3 p-2 rounded-md hover:bg-gray-50 transition-colors">
          {businessProfile?.logo_url && !businessProfile.logo_url.includes('placeholder') ? (
            <img 
              src={businessProfile.logo_url} 
              alt="Business Logo"
              className="w-8 h-8 rounded-full object-cover border border-gray-200"
              onError={(e) => {
                console.log('Business logo failed to load:', businessProfile.logo_url);
                // Fallback to initials if image fails to load
                e.currentTarget.style.display = 'none';
                e.currentTarget.nextElementSibling?.classList.remove('hidden');
              }}
              onLoad={() => {
                console.log('Business logo loaded successfully:', businessProfile.logo_url);
              }}
            />
          ) : null}
          <div className={`w-8 h-8 bg-gradient-to-br from-gray-200 to-gray-300 rounded-full flex items-center justify-center ${businessProfile?.logo_url && !businessProfile.logo_url.includes('placeholder') ? 'hidden' : ''}`}>
            <span className="text-sm font-semibold text-gray-700">
              {user?.business_name?.charAt(0)?.toUpperCase() || 'U'}
            </span>
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">
              {user?.business_name || 'User'}
            </p>
            <p className="text-xs text-gray-500 truncate">{user?.email}</p>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full mt-2 flex items-center gap-2 px-3 py-2 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-50 rounded-md transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
          Sign out
        </button>
      </div>
    </div>
  );
}