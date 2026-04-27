import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { Button } from '@/components/ui/Button';
import { Table } from '@/components/ui/Table';
import { agentService } from '@/services/agent.service';
import { leadService } from '@/services/lead.service';
import { whatsappService } from '@/services/whatsapp.service';
import { smsService } from '@/services/sms.service';
import { emailService } from '@/services/email.service';
import { surveyService } from '@/services/survey.service';
import type { Lead } from '@/types/lead.types';
import type { Agent } from '@/types/agent.types';

export default function AgentLeadsPage() {
  const { agentId } = useParams<{ agentId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Fetch agent details
  const { data: agent, isLoading: agentLoading } = useQuery({
    queryKey: ['agent', agentId],
    queryFn: () => agentService.get(agentId!),
    select: (response) => response.data as Agent,
    enabled: !!agentId
  });

  // Fetch leads for this agent
  const { data: leads, isLoading: leadsLoading, refetch } = useQuery({
    queryKey: ['leads', agent?.agent_id],
    queryFn: () => leadService.byAgent(agent!.agent_id),
    select: (response) => response.data?.leads || [],
    enabled: !!agent?.agent_id,
    refetchInterval: 5000, // Refresh every 5 seconds for real-time updates
  });

  // Fetch WhatsApp callback status
  const { data: whatsappStatus, refetch: refetchWhatsApp } = useQuery({
    queryKey: ['whatsapp-callback-status', agentId],
    queryFn: () => whatsappService.getCallbackStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Fetch SMS status
  const { data: smsStatus, refetch: refetchSms } = useQuery({
    queryKey: ['sms-status', agentId],
    queryFn: () => smsService.getStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Fetch email status
  const { data: emailStatus, refetch: refetchEmail } = useQuery({
    queryKey: ['email-status', agentId],
    queryFn: () => emailService.getStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Fetch survey status
  const { data: surveyStatus, refetch: refetchSurvey } = useQuery({
    queryKey: ['survey-status', agentId],
    queryFn: () => surveyService.getStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Launch agent mutation
  const launchMutation = useMutation({
    mutationFn: () => agentService.launch(agentId!),
    onSuccess: () => {
      toast.success(`${agent?.campaign_name || 'Agent'} launched successfully!`);
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] });
    },
    onError: (error: any) => {
      toast.error(`Failed to launch agent: ${error?.response?.data?.message || error.message}`);
    }
  });

  // Pause/Resume agent mutation
  const pauseMutation = useMutation({
    mutationFn: () => agentService.pause(agentId!),
    onSuccess: () => {
      const action = agent?.status === 'running' ? 'paused' : 'resumed';
      toast.success(`${agent?.campaign_name || 'Agent'} ${action} successfully!`);
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] });
    },
    onError: (error: any) => {
      toast.error(`Failed to pause/resume agent: ${error?.response?.data?.message || error.message}`);
    }
  });

  // Send WhatsApp callback templates mutation
  const sendCallbackTemplatesMutation = useMutation({
    mutationFn: () => whatsappService.sendCallbackTemplates(agentId!),
    onSuccess: (response) => {
      const sentCount = response.data.sent || 0;
      if (sentCount > 0) {
        toast.success(response.data.message || `WhatsApp templates sent to ${sentCount} leads!`);
      }
      refetchWhatsApp();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send WhatsApp templates');
    }
  });

  // Send to failed leads mutation
  const sendToFailedMutation = useMutation({
    mutationFn: () => whatsappService.sendToFailed(agentId!),
    onSuccess: (response) => {
      const sentCount = response.data.sent || 0;
      if (sentCount > 0) {
        toast.success(response.data.message || `WhatsApp templates resent to ${sentCount} failed leads!`);
      }
      refetchWhatsApp();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to resend to failed leads');
    }
  });

  // Send SMS follow-up mutation
  const sendSmsMutation = useMutation({
    mutationFn: () => smsService.sendFollowUp(agentId!),
    onSuccess: (response) => {
      const sentCount = response.data.sent || 0;
      if (sentCount > 0) {
        toast.success(response.data.message || `SMS follow-up sent to ${sentCount} leads!`);
      }
      // Always refresh data but don't show toast if no SMS were sent
      refetchSms();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send SMS messages');
    }
  });

  // Send hybrid WhatsApp + SMS mutation
  const sendHybridMutation = useMutation({
    mutationFn: () => smsService.sendHybridFollowUp(agentId!),
    onSuccess: (response) => {
      const totalSent = response.data.total_sent || 0;
      if (totalSent > 0) {
        toast.success(response.data.message || `Hybrid messaging sent to ${totalSent} leads!`);
      }
      refetchWhatsApp();
      refetchSms();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send hybrid messages');
    }
  });

  // Send email follow-up mutation
  const sendEmailMutation = useMutation({
    mutationFn: () => emailService.sendFollowUp(agentId!),
    onSuccess: (response) => {
      const sentCount = response.data.sent || 0;
      if (sentCount > 0) {
        toast.success(response.data.message || `Email follow-up sent to ${sentCount} leads!`);
      }
      refetchEmail();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send email messages');
    }
  });

  // Generate survey mutation
  const generateSurveyMutation = useMutation({
    mutationFn: () => surveyService.generate(agentId!),
    onSuccess: (response) => {
      toast.success(response.data.message || 'Survey generated successfully!');
      refetchSurvey();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to generate survey');
    }
  });

  // Send survey mutation
  const sendSurveyMutation = useMutation({
    mutationFn: () => surveyService.sendToLeads(agentId!),
    onSuccess: (response) => {
      const sentCount = response.data.sent || 0;
      if (sentCount > 0) {
        toast.success(response.data.message || `Survey sent to ${sentCount} interested leads!`);
      }
      refetchSurvey();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send surveys');
    }
  });

  // Call again mutation - to call all leads again
  const callAgainMutation = useMutation({
    mutationFn: () => leadService.callAgain(agentId!),
    onSuccess: (response) => {
      const data = response.data;
      if (data.queued > 0) {
        toast.success(`Reset ${data.reset} leads and started calling ${data.queued} leads again!`);
      } else {
        toast.success(`Reset ${data.reset} leads. Ready to call again!`);
      }
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to initiate calls');
    }
  });

  // Fix calling status mutation
  const fixStatusMutation = useMutation({
    mutationFn: leadService.fixCallingStatus,
    onSuccess: (response) => {
      const fixedCount = response.data.fixed || 0;
      if (fixedCount > 0) {
        toast.success(response.data.message || `Fixed ${fixedCount} leads stuck in calling status`);
      }
      // Always refresh data after fix attempt
      queryClient.invalidateQueries({ queryKey: ['leads', agent?.agent_id] });
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to fix status');
    }
  });

  const getStatusBadge = (status: string) => {
    const variants = {
      'queued': 'bg-gray-100 text-gray-700',
      'calling': 'bg-blue-100 text-blue-700',
      'done': 'bg-green-100 text-green-700',
      'failed': 'bg-red-100 text-red-700'
    };
    return variants[status as keyof typeof variants] || 'bg-gray-100 text-gray-700';
  };

  const getOutcomeBadge = (outcome?: string) => {
    if (!outcome) return null;
    const variants = {
      'interested': 'bg-green-100 text-green-700',
      'not_interested': 'bg-red-100 text-red-700',
      'callback': 'bg-yellow-100 text-yellow-700',
      'no_answer': 'bg-gray-100 text-gray-700',
      'voicemail': 'bg-purple-100 text-purple-700'
    };
    return variants[outcome as keyof typeof variants] || 'bg-gray-100 text-gray-700';
  };

  const tableRows = (leads || []).map((lead: Lead & { email?: string }, i: number) => ({
    '#': <span className="text-gray-500 font-medium">{i + 1}</span>,
    'Name': <span className="font-semibold text-gray-900">{lead.name}</span>,
    'Phone': <span className="font-mono text-sm text-gray-600">{lead.phone}</span>,
    'City': lead.city || <span className="text-gray-400">-</span>,
    'Email': lead.email ? (
      <span className="font-mono text-sm text-blue-600">{lead.email}</span>
    ) : (
      <span className="text-gray-400">-</span>
    ),
    'Status': (
      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getStatusBadge(lead.status)}`}>
        {lead.status}
      </span>
    ),
    'Outcome': lead.outcome ? (
      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getOutcomeBadge(lead.outcome)}`}>
        {lead.outcome.replace('_', ' ')}
      </span>
    ) : (
      <span className="text-gray-400">-</span>
    ),
    'Duration': lead.call_duration || <span className="text-gray-400">-</span>,
    'Called At': lead.called_at ? 
      new Date(lead.called_at).toLocaleDateString('en-IN', { 
        day: '2-digit', 
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
      }) : 
      <span className="text-gray-400">Not called</span>
  })) || [];

  const stats = leads?.reduce((acc: any, lead: Lead) => {
    acc.total++;
    if (lead.status === 'done') acc.completed++;
    if (lead.outcome === 'interested') acc.interested++;
    if (lead.outcome === 'not_interested') acc.notInterested++;
    if (lead.outcome === 'callback') acc.callback++;
    if (lead.outcome === 'no_answer') acc.noAnswer++;
    return acc;
  }, {
    total: 0,
    completed: 0,
    interested: 0,
    notInterested: 0,
    callback: 0,
    noAnswer: 0
  });

  if (agentLoading || leadsLoading) {
    return (
      <ModernLayout>
        <div className="p-8 max-w-7xl mx-auto">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 rounded w-1/3 mb-4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/2 mb-8"></div>
            <div className="space-y-4">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-16 bg-gray-200 rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </ModernLayout>
    );
  }

  if (!agent) {
    return (
      <ModernLayout>
        <div className="p-8 max-w-7xl mx-auto text-center">
          <div className="text-gray-500">Agent not found</div>
          <Button onClick={() => navigate('/dashboard')} className="mt-4">
            Back to Dashboard
          </Button>
        </div>
      </ModernLayout>
    );
  }

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-2 mb-4">
            <button
              onClick={() => navigate('/dashboard')}
              className="text-gray-500 hover:text-gray-700"
            >
              ← Back
            </button>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-blue-50 text-blue-700 text-sm font-medium rounded-full border border-blue-200">
              <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
              Campaign Leads
            </div>
          </div>
          
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">
                {agent.campaign_name} <span className="text-blue-600">Leads</span>
              </h1>
              <div className="flex items-center gap-4">
                <p className="text-gray-600">
                  {agent.agent_id} • {stats?.total || 0} total leads
                </p>
                
                {/* Agent Status Badge */}
                <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium ${
                  agent.status === 'running' 
                    ? 'bg-green-100 text-green-700' 
                    : agent.status === 'paused'
                    ? 'bg-yellow-100 text-yellow-700'
                    : agent.status === 'ready'
                    ? 'bg-blue-100 text-blue-700'
                    : 'bg-gray-100 text-gray-600'
                }`}>
                  <div className={`w-2 h-2 rounded-full ${
                    agent.status === 'running' 
                      ? 'bg-green-500' 
                      : agent.status === 'paused'
                      ? 'bg-yellow-500'
                      : agent.status === 'ready'
                      ? 'bg-blue-500'
                      : 'bg-gray-400'
                  }`}></div>
                  {agent.status === 'running' ? 'Running' : 
                   agent.status === 'paused' ? 'Paused' :
                   agent.status === 'ready' ? 'Ready' : 
                   agent.status?.charAt(0).toUpperCase() + agent.status?.slice(1)}
                </span>
              </div>
            </div>
            
            {/* Agent Control Buttons */}
            <div className="flex items-center gap-3">
              {(agent.status === 'ready' || agent.status === 'pending') && (
                <Button
                  onClick={() => launchMutation.mutate()}
                  disabled={launchMutation.isPending}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                >
                  {launchMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Launching...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      ▶ Launch Agent
                    </span>
                  )}
                </Button>
              )}
              
              {agent.status === 'running' && (
                <Button
                  onClick={() => pauseMutation.mutate()}
                  disabled={pauseMutation.isPending}
                  variant="warning"
                >
                  {pauseMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Pausing...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      ⏸ Pause Agent
                    </span>
                  )}
                </Button>
              )}
              
              {agent.status === 'paused' && (
                <Button
                  onClick={() => pauseMutation.mutate()}
                  disabled={pauseMutation.isPending}
                  className="bg-green-600 hover:bg-green-700 text-white"
                >
                  {pauseMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Resuming...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      ▶ Resume Agent
                    </span>
                  )}
                </Button>
              )}
              
              <Button
                onClick={() => navigate(`/agents/${agentId}/live`)}
                variant="ghost"
                className="border-gray-300"
              >
                📊 Live View
              </Button>
            </div>
          </div>
        </div>

        {/* Call Again Section */}
        {stats && stats.total > 0 && (
          <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-6 mb-8">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📞</span>
                  <h3 className="font-semibold text-gray-900">Call All Leads Again</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                    Multiple Attempts
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Reset all {stats.total} leads to "queued" status and start calling them again immediately. 
                  This will clear previous call outcomes and WhatsApp status, then begin the calling campaign.
                </p>
                
                {/* Call Again Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-gray-900">{stats.total}</div>
                    <div className="text-xs text-gray-600">Total Leads</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-green-600">{stats.completed}</div>
                    <div className="text-xs text-gray-600">Previously Called</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-blue-600">{stats.interested}</div>
                    <div className="text-xs text-gray-600">Were Interested</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-orange-600">{stats.noAnswer}</div>
                    <div className="text-xs text-gray-600">Didn't Answer</div>
                  </div>
                </div>
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                <Button
                  onClick={() => callAgainMutation.mutate()}
                  disabled={callAgainMutation.isPending}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                  size="sm"
                >
                  {callAgainMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Resetting...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      📞 Start Calling Again
                      <span className="bg-white text-blue-600 px-2 py-0.5 rounded-full text-xs font-bold">
                        {stats.total}
                      </span>
                    </span>
                  )}
                </Button>
                
                <Button
                  onClick={async () => {
                    console.log('All Leads refresh clicked');
                    const result = await refetch();
                    console.log('All Leads refresh result:', result);
                    toast.success('Leads refreshed!');
                  }}
                  variant="ghost"
                  size="sm"
                  className="text-gray-600 hover:text-gray-800 hover:bg-gray-100"
                >
                  🔄 Refresh Status
                </Button>
              </div>
            </div>
            
            {/* Warning Message */}
            <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
              <div className="text-sm font-medium text-yellow-800 mb-1">⚠️ Important:</div>
              <div className="text-sm text-yellow-700">
                This will reset all call outcomes and WhatsApp status, then immediately start calling all leads again. 
                Use this to run multiple calling campaigns on the same leads.
              </div>
            </div>
          </div>
        )}

        {/* WhatsApp Callback Section */}
        {stats && stats.total > 0 && (
          <div className="bg-gradient-to-r from-green-50 to-emerald-50 border border-green-200 rounded-xl p-6 mb-8">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📱</span>
                  <h3 className="font-semibold text-gray-900">WhatsApp Callback Templates</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    Smart Follow-up
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send WhatsApp templates to leads who didn't answer calls. 
                  Users can reply "CALL ME" for instant callback or "YES" for course details.
                </p>
                
                {/* WhatsApp Stats */}
                {whatsappStatus && (
                  <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-4">
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-gray-900">{whatsappStatus.templates_sent}</div>
                      <div className="text-xs text-gray-600">Templates Sent</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-blue-600">{whatsappStatus.callback_requested}</div>
                      <div className="text-xs text-gray-600">Callback Requests</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-green-600">{whatsappStatus.callbacks_completed}</div>
                      <div className="text-xs text-gray-600">Callbacks Made</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-purple-600">{whatsappStatus.callback_rate}%</div>
                      <div className="text-xs text-gray-600">Callback Rate</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-orange-600">{whatsappStatus.pending}</div>
                      <div className="text-xs text-gray-600">Pending</div>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                {/* Primary Send Templates Button */}
                <Button
                  onClick={() => sendCallbackTemplatesMutation.mutate()}
                  disabled={sendCallbackTemplatesMutation.isPending}
                  className="bg-green-600 hover:bg-green-700 text-white"
                  size="sm"
                >
                  {sendCallbackTemplatesMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      📱 Send Templates
                      {whatsappStatus?.pending > 0 && (
                        <span className="bg-white text-green-600 px-2 py-0.5 rounded-full text-xs font-bold">
                          {whatsappStatus.pending}
                        </span>
                      )}
                    </span>
                  )}
                </Button>
                
                {/* Secondary Action Buttons */}
                <div className="flex gap-2">
                  {/* Send Again Button */}
                  {whatsappStatus && whatsappStatus.templates_sent > 0 && (
                    <Button
                      onClick={() => sendCallbackTemplatesMutation.mutate()}
                      disabled={sendCallbackTemplatesMutation.isPending}
                      variant="ghost"
                      size="sm"
                      className="border-green-600 text-green-600 hover:bg-green-50 flex-1"
                    >
                      {sendCallbackTemplatesMutation.isPending ? (
                        <span className="flex items-center gap-1">
                          <div className="w-3 h-3 border-2 border-green-600 border-t-transparent rounded-full animate-spin"></div>
                          Resending...
                        </span>
                      ) : (
                        <span className="flex items-center gap-1">
                          🔄 Send Again
                        </span>
                      )}
                    </Button>
                  )}
                  
                  {/* Refresh Status Button */}
                  <Button
                    onClick={async () => {
                      console.log('WhatsApp refresh clicked');
                      const result = await refetchWhatsApp();
                      console.log('WhatsApp refresh result:', result);
                      toast.success('WhatsApp status refreshed!');
                    }}
                    variant="ghost"
                    size="sm"
                    className="text-gray-600 hover:text-gray-800 hover:bg-gray-100 flex-1"
                  >
                    <span className="flex items-center gap-1">
                      🔄 Refresh
                    </span>
                  </Button>
                </div>
                
                {/* Send to Failed Button - only show if there are failed sends */}
                {whatsappStatus && whatsappStatus.templates_sent > whatsappStatus.callback_requested && (
                  <Button
                    onClick={() => sendToFailedMutation.mutate()}
                    disabled={sendToFailedMutation.isPending}
                    variant="ghost"
                    size="sm"
                    className="border-orange-500 text-orange-600 hover:bg-orange-50"
                  >
                    {sendToFailedMutation.isPending ? (
                      <span className="flex items-center gap-2">
                        <div className="w-4 h-4 border-2 border-orange-500 border-t-transparent rounded-full animate-spin"></div>
                        Retrying Failed...
                      </span>
                    ) : (
                      <span className="flex items-center gap-2">
                        ⚠️ Retry Failed
                        <span className="bg-orange-500 text-white px-2 py-0.5 rounded-full text-xs font-bold">
                          {whatsappStatus.templates_sent - whatsappStatus.callback_requested}
                        </span>
                      </span>
                    )}
                  </Button>
                )}
              </div>
            </div>
            
            {/* Template Preview */}
            <div className="mt-4 p-4 bg-white border border-gray-200 rounded-lg">
              <div className="text-sm font-medium text-gray-700 mb-2">📝 Template Message Preview:</div>
              <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded border-l-4 border-green-500">
                <div className="font-medium">Hi [Name]!</div>
                <div className="mt-1">
                  {agent?.campaign_name || 'Our coaching center'} se call kiya tha course ke baare mein, lekin aap available nahi the.
                </div>
                <div className="mt-2">
                  🎓 Interested in course details?<br/>
                  📞 Reply 'CALL ME' for instant callback<br/>
                  💬 Reply 'YES' for WhatsApp details<br/>
                  🚫 Reply 'STOP' to unsubscribe
                </div>
                <div className="mt-2 font-medium">Thanks!</div>
              </div>
            </div>
          </div>
        )}

        {/* Email Follow-up Section */}
        {stats && stats.total > 0 && (
          <div className="bg-gradient-to-r from-orange-50 to-red-50 border border-orange-200 rounded-xl p-6 mb-8">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📧</span>
                  <h3 className="font-semibold text-gray-900">Email Follow-up</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-orange-100 text-orange-800">
                    Professional Outreach
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send professional email follow-ups to leads who didn't answer. 
                  Emails are sent in {agent?.language || 'English'} with your business context.
                </p>
                
                {/* Email Stats */}
                {emailStatus && (
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-gray-900">{emailStatus.total_with_email}</div>
                      <div className="text-xs text-gray-600">With Email</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-green-600">{emailStatus.email_sent}</div>
                      <div className="text-xs text-gray-600">Emails Sent</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-red-600">{emailStatus.email_failed}</div>
                      <div className="text-xs text-gray-600">Failed</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-orange-600">{emailStatus.pending}</div>
                      <div className="text-xs text-gray-600">Pending</div>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                {/* Primary Send Email Button */}
                <Button
                  onClick={() => sendEmailMutation.mutate()}
                  disabled={sendEmailMutation.isPending}
                  className="bg-orange-600 hover:bg-orange-700 text-white"
                  size="sm"
                >
                  {sendEmailMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      📧 Send Emails
                      {emailStatus?.pending > 0 && (
                        <span className="bg-white text-orange-600 px-2 py-0.5 rounded-full text-xs font-bold">
                          {emailStatus.pending}
                        </span>
                      )}
                    </span>
                  )}
                </Button>
                
                {/* Email Campaigns Button */}
                <Button
                  onClick={() => navigate(`/agents/${agentId}/email-campaigns`)}
                  variant="ghost"
                  size="sm"
                  className="border-purple-600 text-purple-600 hover:bg-purple-50"
                >
                  <span className="flex items-center gap-2">
                    📬 Email Campaigns
                  </span>
                </Button>
                
                {/* Refresh Email Status Button */}
                <Button
                  onClick={async () => {
                    console.log('Email refresh clicked');
                    const result = await refetchEmail();
                    console.log('Email refresh result:', result);
                    toast.success('Email status refreshed!');
                  }}
                  variant="ghost"
                  size="sm"
                  className="text-gray-600 hover:text-gray-800 hover:bg-gray-100"
                >
                  <span className="flex items-center gap-1">
                    🔄 Refresh
                  </span>
                </Button>
              </div>
            </div>
            
            {/* Email Preview */}
            <div className="mt-4 p-4 bg-white border border-gray-200 rounded-lg">
              <div className="text-sm font-medium text-gray-700 mb-2">📝 Email Preview ({agent?.language || 'English'}):</div>
              <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded border-l-4 border-orange-500">
                {agent?.language?.toLowerCase() === 'hindi' ? (
                  <>
                    <div className="font-medium">Subject: अनुवर्ती संपर्क: {agent?.campaign_name || 'हमारे बिजनेस'} से</div>
                    <div className="mt-2">
                      <div className="font-medium">प्रिय [Name],</div>
                      <div className="mt-1">
                        हमने हाल ही में आपसे संपर्क करने का प्रयास किया था...
                      </div>
                    </div>
                  </>
                ) : agent?.language?.toLowerCase() === 'hinglish' ? (
                  <>
                    <div className="font-medium">Subject: Follow-up: {agent?.campaign_name || 'Our business'} se</div>
                    <div className="mt-2">
                      <div className="font-medium">Dear [Name],</div>
                      <div className="mt-1">
                        Humne recently aapko contact karne ki koshish ki thi...
                      </div>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="font-medium">Subject: Follow-up from {agent?.campaign_name || 'Our Business'}</div>
                    <div className="mt-2">
                      <div className="font-medium">Dear [Name],</div>
                      <div className="mt-1">
                        We recently tried to reach you regarding our {agent?.campaign_name || 'offer'}...
                      </div>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {/* SMS Follow-up Section */}
        {stats && stats.total > 0 && (
          <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-6 mb-8">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">💬</span>
                  <h3 className="font-semibold text-gray-900">SMS Follow-up</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                    Direct Messaging
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send SMS messages to leads who didn't answer calls. 
                  Messages are sent in {agent?.language || 'English'} using your agent's script context.
                </p>
                
                {/* SMS Stats */}
                {smsStatus && (
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-gray-900">{smsStatus.total_no_answer}</div>
                      <div className="text-xs text-gray-600">No Answer Leads</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-blue-600">{smsStatus.sms_sent}</div>
                      <div className="text-xs text-gray-600">SMS Sent</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-red-600">{smsStatus.sms_failed}</div>
                      <div className="text-xs text-gray-600">Failed</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-orange-600">{smsStatus.pending}</div>
                      <div className="text-xs text-gray-600">Pending</div>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                {/* Primary Send SMS Button */}
                <Button
                  onClick={() => sendSmsMutation.mutate()}
                  disabled={sendSmsMutation.isPending}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                  size="sm"
                >
                  {sendSmsMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      💬 Send SMS
                      {smsStatus?.pending > 0 && (
                        <span className="bg-white text-blue-600 px-2 py-0.5 rounded-full text-xs font-bold">
                          {smsStatus.pending}
                        </span>
                      )}
                    </span>
                  )}
                </Button>
                
                {/* Hybrid WhatsApp + SMS Button */}
                <Button
                  onClick={() => sendHybridMutation.mutate()}
                  disabled={sendHybridMutation.isPending}
                  className="bg-purple-600 hover:bg-purple-700 text-white"
                  size="sm"
                >
                  {sendHybridMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      🚀 Hybrid Messaging
                      <span className="bg-white text-purple-600 px-1 py-0.5 rounded text-xs font-bold">
                        WhatsApp + SMS
                      </span>
                    </span>
                  )}
                </Button>
                
                {/* Refresh SMS Status Button */}
                <Button
                  onClick={async () => {
                    console.log('SMS refresh clicked');
                    const result = await refetchSms();
                    console.log('SMS refresh result:', result);
                    toast.success('SMS status refreshed!');
                  }}
                  variant="ghost"
                  size="sm"
                  className="text-gray-600 hover:text-gray-800 hover:bg-gray-100"
                >
                  <span className="flex items-center gap-1">
                    🔄 Refresh
                  </span>
                </Button>
              </div>
            </div>
            
            {/* SMS Preview */}
            <div className="mt-4 p-4 bg-white border border-gray-200 rounded-lg">
              <div className="text-sm font-medium text-gray-700 mb-2">📝 SMS Message Preview ({agent?.language || 'English'}):</div>
              <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded border-l-4 border-blue-500">
                {agent?.language?.toLowerCase() === 'hindi' ? (
                  <>
                    <div className="font-medium">नमस्ते [Name]!</div>
                    <div className="mt-1">
                      {agent?.campaign_name || 'हमारे बिजनेस'} की तरफ से कॉल किया था, लेकिन आप उपलब्ध नहीं थे।
                    </div>
                    <div className="mt-2">
                      क्या आप रुचि रखते हैं? कृपया वापस कॉल करें।
                    </div>
                    <div className="mt-2 font-medium">धन्यवाद!</div>
                  </>
                ) : agent?.language?.toLowerCase() === 'hinglish' ? (
                  <>
                    <div className="font-medium">Namaste [Name]!</div>
                    <div className="mt-1">
                      {agent?.campaign_name || 'Our business'} ne call kiya tha but aap available nahi the.
                    </div>
                    <div className="mt-2">
                      Interested hai? Please call back kijiye.
                    </div>
                    <div className="mt-2 font-medium">Thanks!</div>
                  </>
                ) : (
                  <>
                    <div className="font-medium">Hi [Name]!</div>
                    <div className="mt-1">
                      {agent?.campaign_name || 'Our business'} called but you were unavailable.
                    </div>
                    <div className="mt-2">
                      Interested? Please call back or reply.
                    </div>
                    <div className="mt-2 font-medium">Thanks!</div>
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Survey Section */}
        {stats && stats.total > 0 && (
          <div className="bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200 rounded-xl p-6 mb-8">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📋</span>
                  <h3 className="font-semibold text-gray-900">Customer Feedback Survey</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                    AI-Generated Questions
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send a 5-question feedback survey to interested customers via Email. 
                  Questions are automatically generated based on your business profile and campaign.
                </p>
                
                {/* Survey Stats */}
                {surveyStatus && (
                  <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-4">
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-gray-900">{surveyStatus.total_with_email || 0}</div>
                      <div className="text-xs text-gray-600">With Email</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-blue-600">{surveyStatus.surveys_sent}</div>
                      <div className="text-xs text-gray-600">Surveys Sent</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-green-600">{surveyStatus.responses_received}</div>
                      <div className="text-xs text-gray-600">Responses</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-purple-600">{surveyStatus.response_rate}%</div>
                      <div className="text-xs text-gray-600">Response Rate</div>
                    </div>
                    <div className="bg-white border border-gray-200 rounded-lg p-3">
                      <div className="text-lg font-bold text-orange-600">{surveyStatus.pending}</div>
                      <div className="text-xs text-gray-600">Pending</div>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                {/* Generate Survey Button */}
                {!surveyStatus?.survey_generated && (
                  <Button
                    onClick={() => generateSurveyMutation.mutate()}
                    disabled={generateSurveyMutation.isPending}
                    className="bg-purple-600 hover:bg-purple-700 text-white"
                    size="sm"
                  >
                    {generateSurveyMutation.isPending ? (
                      <span className="flex items-center gap-2">
                        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                        Generating...
                      </span>
                    ) : (
                      <span className="flex items-center gap-2">
                        ✨ Generate Survey
                      </span>
                    )}
                  </Button>
                )}
                
                {/* Send Survey Button */}
                {surveyStatus?.survey_generated && (
                  <Button
                    onClick={() => sendSurveyMutation.mutate()}
                    disabled={sendSurveyMutation.isPending}
                    className="bg-purple-600 hover:bg-purple-700 text-white"
                    size="sm"
                  >
                    {sendSurveyMutation.isPending ? (
                      <span className="flex items-center gap-2">
                        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                        Sending...
                      </span>
                    ) : (
                      <span className="flex items-center gap-2">
                        📧 Send Survey via Email
                        {surveyStatus?.pending > 0 && (
                          <span className="bg-white text-purple-600 px-2 py-0.5 rounded-full text-xs font-bold">
                            {surveyStatus.pending}
                          </span>
                        )}
                      </span>
                    )}
                  </Button>
                )}
                
                {/* View Responses Button */}
                {surveyStatus?.responses_received > 0 && (
                  <Button
                    onClick={() => navigate(`/agents/${agentId}/survey-responses`)}
                    variant="ghost"
                    size="sm"
                    className="border-purple-600 text-purple-600 hover:bg-purple-50"
                  >
                    <span className="flex items-center gap-2">
                      📊 View Responses
                      <span className="bg-purple-600 text-white px-2 py-0.5 rounded-full text-xs font-bold">
                        {surveyStatus.responses_received}
                      </span>
                    </span>
                  </Button>
                )}
                
                {/* Refresh Survey Status Button */}
                <Button
                  onClick={async () => {
                    console.log('Survey refresh clicked');
                    const result = await refetchSurvey();
                    console.log('Survey refresh result:', result);
                    toast.success('Survey status refreshed!');
                  }}
                  variant="ghost"
                  size="sm"
                  className="text-gray-600 hover:text-gray-800 hover:bg-gray-100"
                >
                  <span className="flex items-center gap-1">
                    🔄 Refresh
                  </span>
                </Button>
              </div>
            </div>
            
            {/* Survey Info */}
            <div className="mt-4 p-4 bg-white border border-gray-200 rounded-lg">
              <div className="text-sm font-medium text-gray-700 mb-2">📝 Survey Details:</div>
              <div className="text-sm text-gray-600 space-y-2">
                <div className="flex items-start gap-2">
                  <span className="text-purple-600">•</span>
                  <span>5 business-specific questions generated by AI</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-purple-600">•</span>
                  <span>Sent via professional Email to interested leads with email addresses</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-purple-600">•</span>
                  <span>Beautiful HTML email with Google Form link</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-purple-600">•</span>
                  <span>Responses saved to database for analysis</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-purple-600">•</span>
                  <span>Questions tailored to your {agent?.campaign_name || 'campaign'}</span>
                </div>
                {surveyStatus?.total_with_email === 0 && (
                  <div className="flex items-start gap-2 mt-3 p-2 bg-yellow-50 border border-yellow-200 rounded">
                    <span className="text-yellow-600">⚠️</span>
                    <span className="text-yellow-700">No interested leads with email addresses found. Make sure to collect email addresses from your leads.</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-6 gap-4 mb-8">
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-gray-900">{stats.total}</div>
              <div className="text-sm text-gray-600">Total Leads</div>
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-blue-600">{stats.completed}</div>
              <div className="text-sm text-gray-600">Completed</div>
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-green-600">{stats.interested}</div>
              <div className="text-sm text-gray-600">Interested</div>
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-red-600">{stats.notInterested}</div>
              <div className="text-sm text-gray-600">Not Interested</div>
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-yellow-600">{stats.callback}</div>
              <div className="text-sm text-gray-600">Callback</div>
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-2xl font-bold text-gray-600">{stats.noAnswer}</div>
              <div className="text-sm text-gray-600">No Answer</div>
            </div>
          </div>
        )}

        {/* Leads Table */}
        <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold text-gray-900">All Leads</h3>
              <p className="text-sm text-gray-600 mt-0.5">
                Complete list of leads for this campaign
              </p>
            </div>
            <div className="flex gap-2">
              <Button
                onClick={async () => {
                  console.log('Bottom Leads refresh clicked');
                  const result = await refetch();
                  console.log('Bottom Leads refresh result:', result);
                  toast.success('Leads refreshed!');
                }}
                variant="ghost"
                size="sm"
              >
                🔄 Refresh
              </Button>
              <Button
                onClick={() => fixStatusMutation.mutate()}
                variant="warning"
                size="sm"
                disabled={fixStatusMutation.isPending}
              >
                {fixStatusMutation.isPending ? '⏳ Fixing...' : '🔧 Fix Status'}
              </Button>
              <Button
                onClick={() => callAgainMutation.mutate()}
                variant="primary"
                size="sm"
                disabled={callAgainMutation.isPending}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                {callAgainMutation.isPending ? (
                  <span className="flex items-center gap-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                    Calling...
                  </span>
                ) : (
                  <span className="flex items-center gap-2">
                    📞 Start Calling Again
                    <span className="bg-white text-blue-600 px-2 py-0.5 rounded-full text-xs font-bold">
                      {stats?.total || 0}
                    </span>
                  </span>
                )}
              </Button>
              <Button
                onClick={() => navigate(`/agents/${agentId}/live`)}
                size="sm"
              >
                📞 View Live Calls
              </Button>
            </div>
          </div>

          {leads && leads.length > 0 ? (
            <Table
              cols={[
                { key: '#', label: '#' },
                { key: 'Name', label: 'Name' },
                { key: 'Phone', label: 'Phone' },
                { key: 'City', label: 'City' },
                { key: 'Email', label: 'Email' },
                { key: 'Status', label: 'Status' },
                { key: 'Outcome', label: 'Outcome' },
                { key: 'Duration', label: 'Duration' },
                { key: 'Called At', label: 'Called At' }
              ]}
              rows={tableRows}
            />
          ) : (
            <div className="text-center py-12">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gray-100 flex items-center justify-center text-2xl">
                📋
              </div>
              <div className="text-gray-500 mb-2">No leads found</div>
              <div className="text-sm text-gray-400">
                Leads will appear here once they are added to this campaign
              </div>
            </div>
          )}
        </div>
      </div>
    </ModernLayout>
  );
}