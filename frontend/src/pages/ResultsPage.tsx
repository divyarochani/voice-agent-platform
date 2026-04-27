import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { PageWrapper } from '@/components/layout/PageWrapper';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { StatCard } from '@/components/dashboard/StatCard';
import { agentService } from '@/services/agent.service';
import { callService } from '@/services/call.service';
import { whatsappService } from '@/services/whatsapp.service';
import { useAuthStore } from '@/store/authStore';
import toast from 'react-hot-toast';

export default function ResultsPage() {
  const { id } = useParams(); const nav = useNavigate(); const { user } = useAuthStore();
  const queryClient = useQueryClient();
  
  const { data: agentData } = useQuery({ queryKey:['agent',id], queryFn:()=>agentService.get(id||''), enabled:!!id });
  const { data: statsData } = useQuery({ queryKey:['agent-stats',id], queryFn:()=>agentService.stats(id||''), enabled:!!id });
  const { data: callsData  } = useQuery({ queryKey:['calls',id], queryFn:()=>callService.byAgent(id||''), enabled:!!id });
  const { data: whatsappData } = useQuery({ 
    queryKey:['whatsapp-status',id], 
    queryFn:()=>whatsappService.getStatus(id||''), 
    enabled:!!id 
  });

  // WhatsApp send mutation
  const sendWhatsAppMutation = useMutation({
    mutationFn: () => whatsappService.sendFollowUp(id || ''),
    onSuccess: (response) => {
      const result = response.data;
      if (result.demo_mode) {
        toast.success(`📲 Demo: WhatsApp messages prepared for ${result.sent} leads!`);
        toast(`📝 Sample message: "${result.sample_message?.substring(0, 50)}..."`, { duration: 5000 });
      } else {
        toast.success(`📲 WhatsApp sent to ${result.sent} leads!`);
      }
      // Refresh WhatsApp status
      queryClient.invalidateQueries({ queryKey: ['whatsapp-status', id] });
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.message || 'Failed to send WhatsApp messages');
    }
  });

  const agent = agentData?.data;
  const stats = statsData?.data || { total:0, called:0, interested:0, not_interested:0, callback:0, no_answer:0 };
  const calls = callsData?.data?.calls || [];
  const whatsappStatus = whatsappData?.data || { total_no_answer: 0, whatsapp_sent: 0, pending: 0 };

  const bars = [
    { label:'Interested / Booked', count:stats.interested,    color:'bg-success',  text:'text-success' },
    { label:'Callback Requested',  count:stats.callback,      color:'bg-warning',  text:'text-warning' },
    { label:'Not Interested',      count:stats.not_interested, color:'bg-danger',   text:'text-danger'  },
    { label:'No Answer',           count:stats.no_answer,      color:'bg-text-3',   text:'text-text-3'  },
  ];

  const outcomeCls = (o: string) => o==='interested'?'tag-green':o==='not_interested'?'tag-red':o==='callback'?'tag-amber':'tag-gray';
  const total = stats.total || 1;

  return (
    <PageWrapper>
      <div className="eyebrow bg-success-light text-success border border-emerald-200 mb-3">Campaign Complete 🎉</div>
      <h1 className="text-[28px] font-extrabold text-text tracking-[-0.5px] mb-2"><span className="text-success">{agent?.campaign_name||'Campaign'}</span> — Final Report</h1>
      <p className="text-[14px] text-text-2 mb-7">Fully automated by AI. Zero human agents required.</p>

      <div className="grid grid-cols-4 gap-3.5 mb-7">
        <StatCard icon="📞" value={stats.called||0}         label="Total Calls"  iconBg="bg-primary-light"  valueColor="text-primary"/>
        <StatCard icon="✅" value={stats.interested||0}      label="Interested"   iconBg="bg-success-light"  valueColor="text-success"/>
        <StatCard icon="↩️" value={stats.callback||0}        label="Callbacks"    iconBg="bg-warning-light"  valueColor="text-warning"/>
        <StatCard icon="📵" value={stats.no_answer||0}       label="No Answer"    iconBg="bg-bg-2"           valueColor="text-text-3"/>
      </div>

      <div className="grid grid-cols-2 gap-5 mb-5 items-start">
        {/* Breakdown */}
        <div className="bg-white border border-border rounded-lg p-6 shadow-sm">
          <div className="text-[14px] font-extrabold text-text mb-5">Outcome Breakdown</div>
          <div className="flex flex-col gap-4">
            {bars.map(b => (
              <div key={b.label}>
                <div className="flex justify-between items-center mb-1.5">
                  <span className="text-[13px] font-semibold text-text">{b.label}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-[12px] text-text-3">{b.count} leads</span>
                    <span className={`text-[13px] font-extrabold ${b.text}`}>{Math.round(b.count/total*100)}%</span>
                  </div>
                </div>
                <ProgressBar value={b.count} max={total} color={b.color} size="md"/>
              </div>
            ))}
          </div>
        </div>

        {/* Call log */}
        <div className="bg-white border border-border rounded-lg p-6 shadow-sm">
          <div className="text-[14px] font-extrabold text-text mb-4">Call Log</div>
          <table className="w-full border-collapse">
            <thead><tr className="border-b-[1.5px] border-border">
              <th className="text-[10px] font-bold uppercase tracking-[.07em] text-text-3 px-3 py-2 text-left">Name</th>
              <th className="text-[10px] font-bold uppercase tracking-[.07em] text-text-3 px-3 py-2 text-left">Duration</th>
              <th className="text-[10px] font-bold uppercase tracking-[.07em] text-text-3 px-3 py-2 text-left">Outcome</th>
            </tr></thead>
            <tbody>
              {calls.length===0
                ? <tr><td colSpan={3} className="text-center text-text-3 text-[12px] py-6">No calls logged yet</td></tr>
                : calls.slice(0,8).map((c:any,i:number) => (
                  <tr key={i} className="border-b border-border/50 hover:bg-bg last:border-0">
                    <td className="px-3 py-2.5 text-[13px] font-semibold text-text">{c.lead_name||'—'}</td>
                    <td className="px-3 py-2.5 text-[12px] font-mono text-text-3">{c.call_duration||'—'}</td>
                    <td className="px-3 py-2.5"><span className={`tag ${outcomeCls(c.outcome||'')}`}>{c.outcome||'—'}</span></td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* WhatsApp CTA */}
      {stats.no_answer > 0 && (
        <div className="bg-white border border-border border-l-4 border-l-teal-DEFAULT rounded-lg p-5 shadow-sm flex items-center justify-between flex-wrap gap-4 mb-7">
          <div>
            <div className="text-[14px] font-extrabold text-text mb-1">
              {whatsappStatus.pending > 0 
                ? `${whatsappStatus.pending} leads did not answer — Send WhatsApp follow-up?`
                : `WhatsApp sent to ${whatsappStatus.whatsapp_sent} leads`
              }
            </div>
            <div className="text-[13px] text-text-3">
              "{agent?.campaign_name} ke baare mein call kiya tha — {user?.business_name} ki taraf se…"
            </div>
            {whatsappStatus.whatsapp_sent > 0 && (
              <div className="text-[12px] text-green-600 mt-1">
                ✅ {whatsappStatus.whatsapp_sent} messages sent successfully
              </div>
            )}
          </div>
          <div className="flex gap-2.5">
            <Button variant="ghost">Skip</Button>
            <Button 
              variant="success" 
              onClick={() => sendWhatsAppMutation.mutate()}
              disabled={sendWhatsAppMutation.isPending || whatsappStatus.pending === 0}
            >
              {sendWhatsAppMutation.isPending ? (
                <>⏳ Sending...</>
              ) : whatsappStatus.pending > 0 ? (
                <>📲 Send WhatsApp ({whatsappStatus.pending})</>
              ) : (
                <>✅ All Sent</>
              )}
            </Button>
          </div>
        </div>
      )}

      <div className="flex justify-between items-center pt-5 border-t border-border">
        <Button variant="ghost" onClick={()=>nav('/dashboard')}>← Back to Dashboard</Button>
        <Button onClick={()=>nav('/agents/new/step1')}>+ Create New Agent</Button>
      </div>
    </PageWrapper>
  );
}
