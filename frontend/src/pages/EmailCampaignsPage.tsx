import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { agentService } from '@/services/agent.service';
import { leadService } from '@/services/lead.service';
import { emailService } from '@/services/email.service';
import type { Agent } from '@/types/agent.types';

export default function EmailCampaignsPage() {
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
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Fetch email follow-up status
  const { data: emailStatus, refetch: refetchEmail } = useQuery({
    queryKey: ['email-status', agentId],
    queryFn: () => emailService.getStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Fetch email campaign status
  const { data: campaignStatus, refetch: refetchCampaign } = useQuery({
    queryKey: ['email-campaign-status', agentId],
    queryFn: () => emailService.getCampaignStatus(agentId!),
    select: (response) => response.data,
    enabled: !!agentId,
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Send email follow-up mutation
  const sendFollowUpMutation = useMutation({
    mutationFn: () => emailService.sendFollowUp(agentId!),
    onSuccess: (response) => {
      toast.success(response.data.message || 'Email follow-up sent successfully!');
      refetchEmail();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send email follow-up');
    }
  });

  // Send email campaign mutation
  const sendCampaignMutation = useMutation({
    mutationFn: () => emailService.sendCampaign(agentId!),
    onSuccess: (response) => {
      toast.success(response.data.message || 'Email campaign sent successfully!');
      refetchCampaign();
      refetch();
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send email campaign');
    }
  });

  const stats = leads?.reduce((acc: any, lead: any) => {
    acc.total++;
    if (lead.email) acc.withEmail++;
    if (lead.outcome === 'no_answer' || lead.outcome === 'voicemail') acc.noAnswer++;
    return acc;
  }, {
    total: 0,
    withEmail: 0,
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
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-32 bg-gray-200 rounded"></div>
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
          <div className="flex items-center gap-3 mb-4">
            <Button
              onClick={() => navigate(`/agents/${agentId}/leads`)}
              variant="ghost"
              size="sm"
              className="text-gray-600 hover:text-gray-800"
            >
              ← Back to Leads
            </Button>
          </div>
          
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">Email Campaigns</h1>
              <p className="text-gray-600">
                Manage email campaigns and follow-ups for <span className="font-medium">{agent.campaign_name}</span>
              </p>
            </div>
            
            <div className="flex items-center gap-3">
              <Button
                onClick={() => refetch()}
                variant="ghost"
                size="sm"
                className="text-gray-600 hover:text-gray-800"
              >
                🔄 Refresh
              </Button>
            </div>
          </div>
        </div>

        {/* Overview Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="p-6">
            <div className="text-2xl font-bold text-gray-900">{stats?.total || 0}</div>
            <div className="text-sm text-gray-600">Total Leads</div>
          </Card>
          
          <Card className="p-6">
            <div className="text-2xl font-bold text-blue-600">{stats?.withEmail || 0}</div>
            <div className="text-sm text-gray-600">With Email Address</div>
          </Card>
          
          <Card className="p-6">
            <div className="text-2xl font-bold text-orange-600">{stats?.noAnswer || 0}</div>
            <div className="text-sm text-gray-600">No Answer Leads</div>
          </Card>
          
          <Card className="p-6">
            <div className="text-2xl font-bold text-purple-600">{agent?.language || 'English'}</div>
            <div className="text-sm text-gray-600">Email Language</div>
          </Card>
        </div>

        {/* Email Follow-up Section */}
        {emailStatus && emailStatus.total_with_email > 0 && (
          <Card className="p-6 mb-8 bg-gradient-to-r from-orange-50 to-red-50 border-orange-200">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📧</span>
                  <h3 className="font-semibold text-gray-900">Email Follow-up</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-orange-100 text-orange-800">
                    No Answer Recovery
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send professional follow-up emails to {emailStatus.total_with_email} leads who didn't answer your calls.
                  Messages are sent in {agent?.language || 'English'} using your agent's script context.
                </p>
                
                {/* Email Follow-up Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-gray-900">{emailStatus.total_with_email}</div>
                    <div className="text-xs text-gray-600">Leads with Email</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-green-600">{emailStatus.email_sent}</div>
                    <div className="text-xs text-gray-600">Follow-ups Sent</div>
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
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                <Button
                  onClick={() => sendFollowUpMutation.mutate()}
                  disabled={sendFollowUpMutation.isPending || emailStatus.pending === 0}
                  className="bg-orange-600 hover:bg-orange-700 text-white"
                  size="sm"
                >
                  {sendFollowUpMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      📧 Send Follow-up
                      {emailStatus.pending > 0 && (
                        <span className="bg-white text-orange-600 px-2 py-0.5 rounded-full text-xs font-bold">
                          {emailStatus.pending}
                        </span>
                      )}
                    </span>
                  )}
                </Button>
              </div>
            </div>
          </Card>
        )}

        {/* Email Campaign Section */}
        {campaignStatus && campaignStatus.total_with_email > 0 && (
          <Card className="p-6 mb-8 bg-gradient-to-r from-purple-50 to-indigo-50 border-purple-200">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-2xl">📬</span>
                  <h3 className="font-semibold text-gray-900">Email Campaign</h3>
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                    Bulk Outreach
                  </span>
                </div>
                <p className="text-gray-600 mb-4">
                  Send professional campaign emails to all {campaignStatus.total_with_email} leads with email addresses.
                  Perfect for announcements, offers, and general outreach.
                </p>
                
                {/* Campaign Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-gray-900">{campaignStatus.total_with_email}</div>
                    <div className="text-xs text-gray-600">Total with Email</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-green-600">{campaignStatus.campaign_sent}</div>
                    <div className="text-xs text-gray-600">Campaign Sent</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-red-600">{campaignStatus.campaign_failed}</div>
                    <div className="text-xs text-gray-600">Failed</div>
                  </div>
                  <div className="bg-white border border-gray-200 rounded-lg p-3">
                    <div className="text-lg font-bold text-purple-600">{campaignStatus.pending}</div>
                    <div className="text-xs text-gray-600">Pending</div>
                  </div>
                </div>
              </div>
              
              <div className="flex flex-col gap-2 ml-6">
                <Button
                  onClick={() => sendCampaignMutation.mutate()}
                  disabled={sendCampaignMutation.isPending || campaignStatus.pending === 0}
                  className="bg-purple-600 hover:bg-purple-700 text-white"
                  size="sm"
                >
                  {sendCampaignMutation.isPending ? (
                    <span className="flex items-center gap-2">
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      Sending...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      📬 Send Campaign
                      {campaignStatus.pending > 0 && (
                        <span className="bg-white text-purple-600 px-2 py-0.5 rounded-full text-xs font-bold">
                          {campaignStatus.pending}
                        </span>
                      )}
                    </span>
                  )}
                </Button>
              </div>
            </div>
          </Card>
        )}

        {/* Email Preview Section */}
        <Card className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Email Preview ({agent?.language || 'English'})</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Follow-up Email Preview */}
            <div>
              <h4 className="text-md font-medium text-gray-700 mb-3">📧 Follow-up Email</h4>
              <div className="bg-gray-50 p-4 rounded-lg border-l-4 border-orange-500">
                <div className="text-sm">
                  <div className="font-medium mb-2">Subject: Follow-up from {agent?.campaign_name}</div>
                  <div className="text-gray-600">
                    {agent?.language?.toLowerCase() === 'hindi' ? (
                      <>
                        <p className="mb-2">प्रिय [Name],</p>
                        <p>हमने हाल ही में आपसे संपर्क करने का प्रयास किया था...</p>
                      </>
                    ) : agent?.language?.toLowerCase() === 'hinglish' ? (
                      <>
                        <p className="mb-2">Dear [Name],</p>
                        <p>Humne recently aapko contact karne ki koshish ki thi...</p>
                      </>
                    ) : (
                      <>
                        <p className="mb-2">Dear [Name],</p>
                        <p>We recently tried to reach you regarding our {agent?.campaign_name}...</p>
                      </>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Campaign Email Preview */}
            <div>
              <h4 className="text-md font-medium text-gray-700 mb-3">📬 Campaign Email</h4>
              <div className="bg-gray-50 p-4 rounded-lg border-l-4 border-purple-500">
                <div className="text-sm">
                  <div className="font-medium mb-2">Subject: Exclusive Opportunity from {agent?.campaign_name}</div>
                  <div className="text-gray-600">
                    {agent?.language?.toLowerCase() === 'hindi' ? (
                      <>
                        <p className="mb-2">प्रिय ग्राहक,</p>
                        <p>हमें आपको एक विशेष अवसर प्रस्तुत करते हुए खुशी हो रही है...</p>
                      </>
                    ) : agent?.language?.toLowerCase() === 'hinglish' ? (
                      <>
                        <p className="mb-2">Dear Customer,</p>
                        <p>Aapke liye ek special opportunity hai...</p>
                      </>
                    ) : (
                      <>
                        <p className="mb-2">Dear Valued Customer,</p>
                        <p>We are excited to share an exclusive opportunity with you...</p>
                      </>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </Card>
      </div>
    </ModernLayout>
  );
}