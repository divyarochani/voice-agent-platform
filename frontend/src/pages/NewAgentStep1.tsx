import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import { useAgentStore } from '@/store/agentStore';
import { useAuthStore } from '@/store/authStore';
import { campaignSchema, type CampaignForm } from '@/utils/validators';
import { LANGUAGES, TONES, cleanLanguage, cleanTone } from '@/utils/constants';
import { type VoiceEngine } from '@/types/agent.types';
import api from '@/services/api';

export default function NewAgentStep1() {
  const nav = useNavigate(); const { user } = useAuthStore();
  const { draftCampaign, setDraftCampaign } = useAgentStore();
  const [selectedVoice, setSelectedVoice] = useState<1|2|3|4>(1);
  const [script, setScript] = useState(''); const [generating, setGenerating] = useState(false);
  const [scriptReady, setScriptReady] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editedScript, setEditedScript] = useState('');
  const [playingVoice, setPlayingVoice] = useState<number | null>(null);
  const [audioElement, setAudioElement] = useState<HTMLAudioElement | null>(null);

  const { register, handleSubmit, watch, formState:{errors} } = useForm<CampaignForm>({
    resolver: zodResolver(campaignSchema),
    defaultValues: { campaign_name: draftCampaign.campaign_name||'', goal_text: draftCampaign.goal_text||'', language: draftCampaign.language || LANGUAGES[2], tone: draftCampaign.tone || TONES[0] },
  });
  const [campName, goalText, lang, tone] = [watch('campaign_name'), watch('goal_text'), watch('language'), watch('tone')];

  const genScript = async () => {
    if (!goalText || goalText.length < 10) {
      toast.error('Please describe your goal in more detail');
      return;
    }

    setGenerating(true);
    setScript('');
    setScriptReady(false);

    const authToken = localStorage.getItem('va_token');
    const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const payload = {
      campaign_name: campName || 'Campaign',
      goal_text: goalText,
      language: cleanLanguage(lang),
      tone: cleanTone(tone),
    };

    // ── 1. Try SSE streaming endpoint first ──────────────────────────────────
    try {
      const res = await fetch(`${API_BASE}/api/scripts/generate/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        },
        body: JSON.stringify(payload),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      if (!res.body) throw new Error('No response body');

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let fullScript = '';
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // SSE lines arrive as "data: ...\n\n"
        const parts = buffer.split('\n\n');
        buffer = parts.pop() ?? ''; // keep incomplete last chunk

        for (const part of parts) {
          for (const line of part.split('\n')) {
            if (!line.startsWith('data: ')) continue;
            const raw = line.slice(6).trim();
            if (raw === '[DONE]') continue;
            try {
              const parsed = JSON.parse(raw);
              // Support various backend SSE shapes
              const token =
                parsed.token ??
                parsed.content ??
                parsed.delta?.content ??
                parsed.choices?.[0]?.delta?.content ??
                '';
              if (token) {
                fullScript += token;
                setScript(fullScript);
              }
            } catch {
              // Plain-text token (non-JSON stream)
              if (raw) {
                fullScript += raw;
                setScript(fullScript);
              }
            }
          }
        }
      }

      setEditedScript(fullScript);
      setGenerating(false);
      setScriptReady(true);
      toast.success('AI Script generated successfully!');
      return; // ✅ done via streaming
    } catch (streamErr) {
      console.warn('⚡ Streaming endpoint unavailable, falling back to standard API:', streamErr);
    }

    // ── 2. Fallback: standard (non-streaming) API call ────────────────────────
    try {
      const response = await api.post('/api/scripts/generate', payload);
      const scriptText: string = response.data.script ?? '';
      setScript(scriptText);
      setEditedScript(scriptText);
      setGenerating(false);
      setScriptReady(true);
      toast.success('AI Script generated!');
    } catch (error) {
      console.error('Script generation error:', error);
      setGenerating(false);
      toast.error('Failed to generate script. Please try again.');
    }
  };

  const playVoicePreview = async (voiceNum: number, voiceId: string, voiceName: string) => {
    try {
      // Stop any currently playing audio
      if (audioElement) {
        audioElement.pause();
        audioElement.currentTime = 0;
      }
      
      // Use generated script if available, otherwise use default preview text
      let previewText = '';
      if (script && script.trim()) {
        // Clean the script - remove comments and formatting
        previewText = script
          .split('\n')
          .filter(line => !line.trim().startsWith('//'))
          .join(' ')
          .replace(/\{[^}]+\}/g, '') // Remove placeholders like {business_name}
          .trim()
          .substring(0, 500); // Limit to first 500 characters for preview
      }
      
      if (!previewText) {
        previewText = `Hello! I am ${voiceName}. This is how I will sound when making calls for your campaign.`;
      }
      
      setPlayingVoice(voiceNum);
      toast.loading(`Loading ${voiceName} preview...`);
      
      // Fetch audio from backend with custom text
      const response = await api.post(`/api/voice/preview/${voiceId}`, {
        text: previewText
      }, {
        responseType: 'blob'
      });
      
      // Create audio element and play
      const audioUrl = URL.createObjectURL(response.data);
      const audio = new Audio(audioUrl);
      setAudioElement(audio);
      
      audio.onended = () => {
        setPlayingVoice(null);
        URL.revokeObjectURL(audioUrl);
      };
      
      audio.onerror = () => {
        setPlayingVoice(null);
        toast.error('Failed to play voice preview');
      };
      
      await audio.play();
      toast.dismiss();
      toast.success(script ? `Playing your script with ${voiceName}` : `Playing ${voiceName}`);
      
    } catch (error) {
      console.error('Voice preview error:', error);
      setPlayingVoice(null);
      toast.dismiss();
      toast.error('Failed to load voice preview');
    }
  };

  const stopVoicePreview = () => {
    if (audioElement) {
      audioElement.pause();
      audioElement.currentTime = 0;
      setPlayingVoice(null);
      toast.success('Voice preview stopped');
    }
  };

  const handleEditScript = () => {
    setIsEditing(true);
    setEditedScript(script);
  };

  const handleSaveEdit = () => {
    setScript(editedScript);
    setIsEditing(false);
    toast.success('Script updated successfully!');
  };

  const handleCancelEdit = () => {
    setEditedScript(script);
    setIsEditing(false);
  };

  const onNext = (d: CampaignForm) => {
    // Validate that script is generated
    if (!script || !scriptReady) {
      toast.error('Please generate a script first');
      return;
    }
    
    // Clean the language and tone values before storing
    const cleanedData = {
      ...d,
      language: cleanLanguage(d.language),
      tone: cleanTone(d.tone)
    };
    
    // Map voice selection to voice engine and voice ID
    const voiceMapping: Record<number, { engine: VoiceEngine; voice_id: string }> = {
      1: { engine: 'azure_speech', voice_id: 'hi-IN-SwaraNeural' },
      2: { engine: 'azure_speech', voice_id: 'hi-IN-MadhurNeural' },
      3: { engine: 'azure_speech', voice_id: 'en-US-AriaNeural' },
      4: { engine: 'azure_speech', voice_id: 'en-US-GuyNeural' },
    };
    
    const selectedVoiceConfig = voiceMapping[selectedVoice];
    
    setDraftCampaign({ 
      ...cleanedData, 
      voice_engine: selectedVoiceConfig.engine,
      voice_id: selectedVoiceConfig.voice_id,
      script: editedScript || script  // Save the script!
    });
    nav('/agents/new/step2');
  };

  const HL = ({ children }: { children: string }) => (
    <mark className="bg-primary-light text-primary font-semibold px-1 rounded not-italic">{children}</mark>
  );

  const renderScript = (s: string) => s.split('\n').map((line, i) => {
    if (line.startsWith('//')) return <div key={i} className="text-text-3 italic text-[11px] mt-3 first:mt-0">{line}</div>;
    const parts = line.split(/(\{[^}]+\})/g);
    return <div key={i} className="text-text-2">{parts.map((p,j) => p.startsWith('{') ? <mark key={j} className="bg-success-light text-success font-semibold px-1 rounded not-italic">{p}</mark> : p)}</div>;
  });

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-blue-50 text-blue-700 text-sm font-medium rounded-full border border-blue-200 mb-4">
            <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
            New Agent — Step 1 of 3
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Define your agent's <span className="text-blue-600">campaign goal</span>
          </h1>
          <p className="text-gray-600 max-w-2xl">
            Write your goal in plain language — Hindi, English, or Hinglish. AI will generate a complete calling script automatically.
          </p>
        </div>

        <form onSubmit={handleSubmit(onNext)} className="space-y-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Left Column */}
            <div className="space-y-6">
              <div className="bg-white rounded-xl border border-gray-200 p-6">
                <h3 className="text-sm font-semibold text-gray-900 mb-4 uppercase tracking-wide">Campaign Configuration</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Campaign Name</label>
                    <input
                      {...register('campaign_name')}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                      placeholder="e.g. Summer Sale, Eid Offer, New Batch Launch…"
                    />
                    {errors.campaign_name && (
                      <p className="text-red-500 text-sm mt-1">{errors.campaign_name.message}</p>
                    )}
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Goal — describe in your own words</label>
                    <textarea
                      {...register('goal_text')}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors resize-none"
                      rows={4}
                      placeholder="e.g. Humari footwear shop ne naya collection launch kiya. 20% off first 20 customers. Unhe store visit ke liye bulana hai."
                    />
                    {errors.goal_text && (
                      <p className="text-red-500 text-sm mt-1">{errors.goal_text.message}</p>
                    )}
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">Language</label>
                      <select
                        {...register('language')}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                      >
                        {LANGUAGES.map(l => <option key={l} value={l}>{l}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">Tone</label>
                      <select
                        {...register('tone')}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                      >
                        {TONES.map(t => <option key={t} value={t}>{t}</option>)}
                      </select>
                    </div>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-gray-200 p-6">
                <h3 className="text-sm font-semibold text-gray-900 mb-4 uppercase tracking-wide">Voice Engine</h3>
                <div className="space-y-3">
                  {[
                    { n: 1 as const, label: 'Swara (Female)', sub: 'Hindi · Natural · Indian Accent', tag: 'Recommended', premium: false, voiceId: 'hi-IN-SwaraNeural', engine: 'azure_speech' },
                    { n: 2 as const, label: 'Madhur (Male)', sub: 'Hindi · Clear · Professional', tag: 'Popular', premium: false, voiceId: 'hi-IN-MadhurNeural', engine: 'azure_speech' },
                    { n: 3 as const, label: 'Aria (Female)', sub: 'English · US · Friendly', tag: 'English', premium: false, voiceId: 'en-US-AriaNeural', engine: 'azure_speech' },
                    { n: 4 as const, label: 'Guy (Male)', sub: 'English · US · Professional', tag: 'English', premium: false, voiceId: 'en-US-GuyNeural', engine: 'azure_speech' },
                  ].map(vc => (
                    <div
                      key={vc.n}
                      className={`border-2 rounded-xl p-4 transition-all ${
                        selectedVoice === vc.n
                          ? 'border-blue-500 bg-blue-50 shadow-sm'
                          : 'border-gray-200 hover:border-gray-300'
                      }`}
                    >
                      <div className="flex justify-between items-start">
                        <div 
                          className="flex-1 cursor-pointer"
                          onClick={() => setSelectedVoice(vc.n)}
                        >
                          <div className="font-medium text-gray-900">{vc.label}</div>
                          <div className="text-sm text-gray-600 mt-0.5">{vc.sub}</div>
                        </div>
                        <div className="flex items-center gap-2">
                          {playingVoice === vc.n ? (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                stopVoicePreview();
                              }}
                              className="p-2 text-red-600 bg-red-50 hover:bg-red-100 rounded-lg transition-colors"
                              title="Stop voice preview"
                            >
                              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z" clipRule="evenodd" />
                              </svg>
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                playVoicePreview(vc.n, vc.voiceId, vc.label.split(' ')[0] + ' ' + vc.label.split(' ')[1]);
                              }}
                              className="p-2 text-blue-600 hover:bg-blue-100 rounded-lg transition-colors"
                              title="Play voice preview"
                            >
                              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z" />
                              </svg>
                            </button>
                          )}
                          <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${
                            selectedVoice === vc.n
                              ? 'bg-blue-100 text-blue-800'
                              : vc.tag === 'Recommended'
                              ? 'bg-green-100 text-green-800'
                              : vc.tag === 'Popular'
                              ? 'bg-purple-100 text-purple-800'
                              : 'bg-orange-100 text-orange-800'
                          }`}>
                            {selectedVoice === vc.n ? '✓ Selected' : vc.tag}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Right Column - Script Panel */}
            <div className="bg-white rounded-xl border border-gray-200 p-6 h-fit sticky top-8">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-semibold text-gray-900">AI-Generated Script</h3>
                  <p className="text-sm text-gray-600 mt-0.5">Automatically written from your goal</p>
                </div>
                <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${
                  scriptReady
                    ? 'bg-green-100 text-green-800'
                    : generating
                    ? 'bg-amber-100 text-amber-800'
                    : 'bg-blue-100 text-blue-800'
                }`}>
                  {scriptReady ? '✓ Script Ready' : generating ? 'Writing…' : '✨ Ready'}
                </span>
              </div>

              {!script ? (
                <div className="flex flex-col items-center justify-center p-8 bg-gray-50 border-2 border-dashed border-gray-300 rounded-xl text-center">
                  <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center text-2xl mb-3">🤖</div>
                  <div className="font-medium text-gray-900 mb-1">Script Ready to Generate</div>
                  <div className="text-sm text-gray-600">Fill in your goal, then click the button below</div>
                </div>
              ) : (
                <div>
                  {isEditing ? (
                    // Edit Mode
                    <div>
                      <textarea
                        value={editedScript}
                        onChange={(e) => setEditedScript(e.target.value)}
                        className="w-full h-80 p-4 border border-gray-300 rounded-xl font-mono text-sm leading-relaxed resize-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        placeholder="Edit your script here..."
                      />
                      <div className="flex gap-2 mt-3">
                        <button
                          type="button"
                          onClick={handleCancelEdit}
                          className="flex-1 px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          onClick={handleSaveEdit}
                          className="flex-1 px-3 py-2 text-sm font-medium text-white bg-green-600 border border-transparent rounded-lg hover:bg-green-700 transition-colors"
                        >
                          Save Changes
                        </button>
                      </div>
                    </div>
                  ) : (
                    // View Mode
                    <div>
                      <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 font-mono text-sm leading-relaxed max-h-80 overflow-y-auto">
                        {renderScript(script)}
                        {generating && <span className="inline-block w-1.5 h-4 bg-blue-500 ml-0.5 animate-pulse" />}
                      </div>
                      {scriptReady && (
                        <div className="flex gap-2 mt-3">
                          <button
                            type="button"
                            onClick={() => { setScript(''); setScriptReady(false); setEditedScript(''); }}
                            className="flex-1 px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                          >
                            ↻ Regenerate
                          </button>
                          <button
                            type="button"
                            onClick={handleEditScript}
                            className="flex-1 px-3 py-2 text-sm font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 transition-colors"
                          >
                            ✏️ Edit Script
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              // Validate required fields
                              if (!campName || !goalText) {
                                toast.error('Please fill in campaign name and goal first');
                                return;
                              }
                              
                              // Validate that script is generated
                              if (!script || !scriptReady) {
                                toast.error('Please generate a script first');
                                return;
                              }
                              
                              // Save the current form data before navigating
                              const formData = {
                                campaign_name: campName,
                                goal_text: goalText,
                                language: cleanLanguage(lang),
                                tone: cleanTone(tone)
                              };
                              
                              // Map voice selection to voice engine and voice ID
                              const voiceMapping: Record<number, { engine: VoiceEngine; voice_id: string }> = {
                                1: { engine: 'azure_speech', voice_id: 'hi-IN-SwaraNeural' },
                                2: { engine: 'azure_speech', voice_id: 'hi-IN-MadhurNeural' },
                                3: { engine: 'azure_speech', voice_id: 'en-US-AriaNeural' },
                                4: { engine: 'azure_speech', voice_id: 'en-US-GuyNeural' },
                              };
                              
                              const selectedVoiceConfig = voiceMapping[selectedVoice];
                              
                              setDraftCampaign({ 
                                ...formData, 
                                voice_engine: selectedVoiceConfig.engine, 
                                voice_id: selectedVoiceConfig.voice_id,
                                script: editedScript || script  // Save the script!
                              });
                              nav('/agents/new/step2');
                            }}
                            className="flex-1 px-3 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-lg hover:bg-blue-700 transition-colors"
                          >
                            Approve & Continue →
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              <button
                type="button"
                onClick={genScript}
                disabled={generating}
                className="w-full mt-4 px-4 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white font-medium rounded-lg hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {generating ? (
                  <span className="flex items-center justify-center gap-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                    Generating...
                  </span>
                ) : (
                  '✨ Generate Script with AI'
                )}
              </button>
            </div>
          </div>

          <div className="flex justify-between items-center pt-6 border-t border-gray-200">
            <button
              type="button"
              onClick={() => nav('/dashboard')}
              className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            >
              ← Dashboard
            </button>
            <button
              type="submit"
              className="px-6 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
            >
              Next: Add Leads →
            </button>
          </div>
        </form>
      </div>
    </ModernLayout>
  );
}