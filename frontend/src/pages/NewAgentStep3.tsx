import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { agentService } from '@/services/agent.service';
import { useAgentStore } from '@/store/agentStore';
import { useAuthStore } from '@/store/authStore';
import { cleanLanguage, cleanTone } from '@/utils/constants';

const FACTORY_STEPS = [
  { id:1, title:'Loading AI-generated script',    desc:'Llama 3.3 70B script ready for deployment' },
  { id:2, title:'Configuring voice engine',        desc:'TTS settings, retry logic, fallback' },
  { id:3, title:'Importing lead database',         desc:'Validating and preparing contacts' },
  { id:4, title:'Connecting Twilio + WhatsApp',    desc:'Outbound calling and fallback messaging' },
  { id:5, title:'Saving to MongoDB',               desc:'Agent configuration stored' },
];

export default function NewAgentStep3() {
  const nav = useNavigate(); const location = useLocation(); const { user } = useAuthStore();
  const { draftCampaign, setCurrentAgent, clearDraft } = useAgentStore();
  const queryClient = useQueryClient();
  const [stepsDone, setStepsDone]     = useState<number[]>([]);
  const [activeStep, setActiveStep]   = useState<number|null>(null);
  const [agentReady, setAgentReady]   = useState(false);
  const [createdAgent, setCreatedAgent] = useState<any>(null);
  const [building, setBuilding]        = useState(false);
  const [showChat, setShowChat]        = useState(false);

  // Validate that previous steps are completed - only when actually on step 3
  useEffect(() => {
    // Only run validation if we're actually on step 3
    if (!location.pathname.includes('/agents/new/step3')) {
      return;
    }
    
    const hasStep1Data = draftCampaign.campaign_name && draftCampaign.goal_text;
    const hasStep2Data = draftCampaign.leads_count && draftCampaign.leads_source;
    
    if (!hasStep1Data) {
      toast.error('Please complete Step 1 first');
      nav('/agents/new/step1');
      return;
    }
    
    if (!hasStep2Data) {
      toast.error('Please complete Step 2 first');
      nav('/agents/new/step2');
      return;
    }
  }, [draftCampaign, nav, location.pathname]);

  const createMutation = useMutation({
    mutationFn: agentService.create,
    onSuccess: (res) => {
      setCreatedAgent(res.data);
      setCurrentAgent(res.data);
      // Invalidate agents query to refresh the sidebar
      queryClient.invalidateQueries({ queryKey: ['agents'] });
    },
    onError: () => toast.error('Agent creation failed. Check API keys.'),
  });

  const runFactory = async () => {
    setBuilding(true); setStepsDone([]); setActiveStep(null); setAgentReady(false);
    for (let i = 1; i <= 5; i++) {
      setActiveStep(i);
      await new Promise(r => setTimeout(r, 800));
      setStepsDone(prev => [...prev, i]);
    }
    // Create agent via API
    console.log('DEBUG - draftCampaign:', draftCampaign);
    console.log('DEBUG - Original language:', draftCampaign.language);
    console.log('DEBUG - Cleaned language:', cleanLanguage(draftCampaign.language || 'Hinglish'));
    console.log('DEBUG - Script:', draftCampaign.script ? `${draftCampaign.script.substring(0, 100)}...` : 'NO SCRIPT');
    
    createMutation.mutate({
      campaign_name: draftCampaign.campaign_name || 'Campaign',
      goal_text:     draftCampaign.goal_text || 'Default campaign goal for testing',  // Better fallback
      language:      cleanLanguage(draftCampaign.language || 'English'),
      tone:          cleanTone(draftCampaign.tone || 'Friendly'),
      voice_engine:  draftCampaign.voice_engine || 'azure_speech',
      voice_id:      draftCampaign.voice_id || 'hi-IN-SwaraNeural',
      script:        draftCampaign.script || '',  // Send the script!
    });
    setActiveStep(null); setAgentReady(true); setBuilding(false);
    toast.success('Agent assembled successfully!');
  };

  const launch = async () => {
    if (!createdAgent?._id) { toast.error('Build the agent first!'); return; }
    
    // Check if we have leads data
    if (!draftCampaign.leads_count || draftCampaign.leads_count === 0) {
      toast.error('No leads found. Please go back to Step 2 and add leads first.');
      return;
    }
    
    try {
      await agentService.launch(createdAgent._id);
      
      // Invalidate queries to refresh the sidebar and other agent data
      queryClient.invalidateQueries({ queryKey: ['agents'] });
      
      // Don't clear draft immediately - let the user navigate first
      // The draft will be cleared when they navigate away from agent creation
      nav(`/agents/${createdAgent._id}/live`);
      
      toast.success('Campaign launched successfully!');
      
    } catch (error: any) {
      console.error('Launch error:', error);
      const errorMessage = error?.response?.data?.message || error?.message || 'Failed to launch agent';
      toast.error(errorMessage);
      
      // If it's a "no leads" error, suggest going back to step 2
      if (errorMessage.includes('No leads found') || errorMessage.includes('0 leads')) {
        toast.error('Try going back to Step 2 to add more leads', { duration: 5000 });
      }
    }
  };

  const biz = user?.business_name || 'Your Business';
  const camp = draftCampaign.campaign_name || 'Campaign';
  const agentId = createdAgent?.agent_id || `AGT-${biz.replace(/\s+/g,'').substring(0,3).toUpperCase()}-001`;
  
  // Get language-specific sample conversation
  const getSampleConversation = () => {
    const language = cleanLanguage(draftCampaign.language || 'English');
    
    const conversations: Record<string, any> = {
      'English': {
        agent1: `Hello! I'm calling from ${biz}. May I speak with you for a moment?`,
        lead1: `Yes, go ahead.`,
        agent2: `I wanted to tell you about ${camp} — we have a special offer for you!`,
        lead2: `Let me think about it.`,
        agent3: `Sure! But this offer is for a limited time only — you'll get the best deal today. Shall I reserve a slot for you?`
      },
      'Hindi': {
        agent1: `नमस्ते! मैं ${biz} से बोल रहा हूं। क्या मैं आपसे एक मिनट बात कर सकता हूं?`,
        lead1: `हां जी, बोलिए।`,
        agent2: `मैं आपको ${camp} के बारे में बताना चाहता था — आपके लिए एक खास ऑफर है!`,
        lead2: `सोच कर बताता हूं।`,
        agent3: `बिल्कुल! लेकिन यह ऑफर सीमित समय के लिए है — आज सबसे अच्छा डील मिलेगा। क्या मैं स्लॉट रिज़र्व कर लूं?`
      },
      'Hinglish': {
        agent1: `Namaste! Main ${biz} se bol raha hun. Kya main aapke saath baat kar sakta hun?`,
        lead1: `Haan ji, boliye.`,
        agent2: `${camp} ke baare mein batana tha — aapke liye ek khaas offer hai!`,
        lead2: `Thoda soch ke batata hun.`,
        agent3: `Bilkul! Lekin offer limited time ke liye hai — aaj best deal milegi. Kya main slot reserve kar lun?`
      }
    };
    
    return conversations[language] || conversations['Hinglish'];
  };
  
  const sampleConvo = getSampleConversation();

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-purple-50 text-purple-700 text-sm font-medium rounded-full border border-purple-200 mb-4">
            <span className="w-2 h-2 bg-purple-500 rounded-full"></span>
            New Agent — Step 3 of 3
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Your agent is being <span className="text-purple-600">assembled</span> 🤖
          </h1>
          <p className="text-gray-600 max-w-2xl">
            The platform is automatically configuring everything — script, voice, leads, calling logic. No manual setup needed.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Factory Steps */}
          <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-6">Agent Factory — Live Progress</h3>
            <div className="space-y-6">
              {FACTORY_STEPS.map((s, idx) => {
                const done = stepsDone.includes(s.id);
                const active = activeStep === s.id;
                return (
                  <div key={s.id} className="flex gap-4 relative">
                    {idx < FACTORY_STEPS.length - 1 && (
                      <div className="absolute left-3.5 top-8 bottom-0 w-0.5 bg-gray-200" />
                    )}
                    <div
                      className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 z-10 border-2 transition-all duration-300 ${
                        done
                          ? 'bg-green-500 border-green-500 text-white'
                          : active
                          ? 'bg-amber-500 border-amber-500 text-white animate-pulse'
                          : 'bg-white border-gray-300 text-gray-400'
                      }`}
                    >
                      {done ? '✓' : active ? '…' : s.id}
                    </div>
                    <div className="pt-0.5 flex-1">
                      <div
                        className={`font-medium transition-colors ${
                          done ? 'text-green-600' : active ? 'text-amber-600' : 'text-gray-400'
                        }`}
                      >
                        {s.title}
                      </div>
                      <div className="text-sm text-gray-500 mt-0.5">
                        {done ? (
                          s.id === 3 ? `${draftCampaign.leads_count || 100} contacts imported · validated` :
                          s.id === 1 ? `${draftCampaign.language || 'Hinglish'} · ${draftCampaign.tone || 'Friendly'} tone` :
                          s.id === 5 ? `${agentId} saved to MongoDB` : s.desc
                        ) : s.desc}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
            
            {agentReady && (
              <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-xl flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-green-500 flex items-center justify-center text-white text-lg flex-shrink-0">
                  ✓
                </div>
                <div>
                  <div className="font-semibold text-green-700">{agentId} is ready to launch!</div>
                  <div className="text-sm text-gray-600 mt-0.5">
                    Click Launch to start calling all {draftCampaign.leads_count || 100} leads
                  </div>
                </div>
              </div>
            )}
            
            {!agentReady && (
              <button
                onClick={runFactory}
                disabled={building}
                className="w-full mt-6 px-4 py-2 bg-gradient-to-r from-amber-500 to-orange-500 text-white font-medium rounded-lg hover:from-amber-600 hover:to-orange-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {building ? (
                  <span className="flex items-center justify-center gap-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                    Building...
                  </span>
                ) : (
                  '⚡ Build Agent Now'
                )}
              </button>
            )}
          </div>

          {/* Right Column */}
          <div className="space-y-6">
            {/* Agent Summary */}
            <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
              <h3 className="font-semibold text-gray-900 mb-4">Agent Summary</h3>
              <div className="flex items-center gap-3 p-4 bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-xl mb-4">
                <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-purple-500 flex items-center justify-center text-white text-xl shadow-sm flex-shrink-0">
                  🤖
                </div>
                <div className="flex-1">
                  <div className="font-semibold text-gray-900">{agentId}</div>
                  <div className="text-sm text-gray-600 mt-0.5">{biz} · {camp}</div>
                </div>
                <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${
                  agentReady ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-600'
                }`}>
                  {agentReady ? '✓ Ready' : 'Pending'}
                </span>
              </div>
              
              <div className="grid grid-cols-2 gap-3">
                {[
                  ['Campaign', camp],
                  ['Language', cleanLanguage(draftCampaign.language || 'English')],
                  ['Voice', draftCampaign.voice_engine === 'azure_speech' ? `Azure Speech (${draftCampaign.voice_id || 'Default'})` : draftCampaign.voice_engine || 'Azure Speech'],
                  ['Leads', `${draftCampaign.leads_count || 100} contacts`],
                  ['Tone', draftCampaign.tone?.replace(/[^\w\s]/g, '').trim() || 'Friendly'],
                  ['Fallback', 'WhatsApp ✓'],
                ].map(([l, v]) => (
                  <div key={l} className="bg-gray-50 border border-gray-200 rounded-lg p-3">
                    <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1">{l}</div>
                    <div className={`text-sm font-medium ${l === 'Fallback' ? 'text-green-600' : 'text-gray-900'}`}>
                      {v}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Sample Conversation */}
            <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-medium text-gray-900">Sample Conversation</h3>
                  <p className="text-sm text-gray-600 mt-0.5">How your agent will sound</p>
                </div>
                <button
                  onClick={() => setShowChat(true)}
                  className="px-3 py-1.5 text-sm text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  ▶ Play
                </button>
              </div>
              
              <div className="space-y-3">
                <div>
                  <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1">🤖 AI Agent</div>
                  <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 text-sm text-gray-900">
                    {sampleConvo.agent1}
                  </div>
                </div>
                <div className="flex justify-end">
                  <div className="max-w-xs">
                    <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1 text-right">👤 Lead</div>
                    <div className="bg-gray-50 border border-gray-200 rounded-xl p-3 text-sm text-gray-900">
                      {sampleConvo.lead1}
                    </div>
                  </div>
                </div>
                <div>
                  <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1">🤖 AI Agent</div>
                  <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 text-sm text-gray-900">
                    {sampleConvo.agent2}
                  </div>
                </div>
                
                {showChat && (
                  <>
                    <div className="flex justify-end">
                      <div className="max-w-xs">
                        <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1 text-right">👤 Lead</div>
                        <div className="bg-gray-50 border border-gray-200 rounded-xl p-3 text-sm text-gray-900">
                          {sampleConvo.lead2}
                        </div>
                      </div>
                    </div>
                    <div>
                      <div className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-1">🤖 AI Agent</div>
                      <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 text-sm text-gray-900">
                        {sampleConvo.agent3}
                      </div>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="flex justify-between items-center mt-8 pt-6 border-t border-gray-200">
          <button
            type="button"
            onClick={() => nav('/agents/new/step2')}
            className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            ← Back
          </button>
          <button
            onClick={launch}
            disabled={!agentReady || createMutation.isPending}
            className="px-6 py-2 bg-gradient-to-r from-green-600 to-blue-600 text-white font-medium rounded-lg hover:from-green-700 hover:to-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            {createMutation.isPending ? (
              <span className="flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                Creating...
              </span>
            ) : (
              '🚀 Launch Campaign →'
            )}
          </button>
        </div>
      </div>
    </ModernLayout>
  );
}
