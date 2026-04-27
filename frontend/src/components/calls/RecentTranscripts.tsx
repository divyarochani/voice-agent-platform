import { useQuery } from '@tanstack/react-query';
import { callService } from '@/services/call.service';

interface RecentTranscriptsProps {
  agentId: string;
}

export function RecentTranscripts({ agentId }: RecentTranscriptsProps) {
  const { data: transcripts, isLoading } = useQuery({
    queryKey: ['agent-transcripts', agentId],
    queryFn: () => callService.getAgentTranscripts(agentId, 24),
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  if (isLoading) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-gray-900">Recent Call Transcripts</h3>
          <div className="text-sm text-gray-500">Loading...</div>
        </div>
        <div className="animate-pulse space-y-3">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-200 rounded"></div>
          ))}
        </div>
      </div>
    );
  }

  const transcriptData = transcripts?.data?.transcripts || [];

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-gray-900">Recent Call Transcripts</h3>
        <div className="text-sm text-gray-500">
          {transcriptData.length} transcripts (Last 24h)
        </div>
      </div>
      
      {transcriptData.length === 0 ? (
        <div className="text-center py-8">
          <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-3">
            <span className="text-xl">📝</span>
          </div>
          <div className="text-gray-500 text-sm">No recent transcripts</div>
          <div className="text-gray-400 text-xs mt-1">
            Transcripts will appear here after calls are completed
          </div>
        </div>
      ) : (
        <div className="space-y-3 max-h-64 overflow-y-auto">
          {transcriptData.map((transcript: any, i: number) => (
            <div 
              key={i} 
              className="flex items-center justify-between p-3 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
                  <span className="text-blue-600 font-medium text-xs">📝</span>
                </div>
                <div>
                  <div className="text-sm font-medium text-gray-900">
                    Call {transcript.call_sid?.slice(-6) || 'Unknown'}
                  </div>
                  <div className="text-xs text-gray-600">
                    {transcript.duration ? `${Math.round(transcript.duration)}s` : '—'} • 
                    {transcript.total_exchanges || 0} exchanges
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-2">
                {/* Sentiment indicator */}
                <div className={`w-2 h-2 rounded-full ${
                  transcript.customer_sentiment === 'positive' ? 'bg-green-500' :
                  transcript.customer_sentiment === 'negative' ? 'bg-red-500' :
                  'bg-gray-400'
                }`}></div>
                
                {/* Interest level */}
                <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                  transcript.interest_level === 'high' ? 'bg-green-100 text-green-700' :
                  transcript.interest_level === 'low' ? 'bg-red-100 text-red-700' :
                  'bg-gray-100 text-gray-700'
                }`}>
                  {transcript.interest_level || 'Unknown'}
                </span>
                
                {/* Outcome */}
                <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                  transcript.call_outcome === 'interested' ? 'bg-green-100 text-green-700' :
                  transcript.call_outcome === 'not_interested' ? 'bg-red-100 text-red-700' :
                  transcript.call_outcome === 'callback' ? 'bg-yellow-100 text-yellow-700' :
                  'bg-gray-100 text-gray-700'
                }`}>
                  {transcript.call_outcome || 'Unknown'}
                </span>
                
                {/* Time */}
                <div className="text-xs text-gray-500">
                  {transcript.start_time ? 
                    new Date(transcript.start_time).toLocaleTimeString('en-IN', { 
                      hour: '2-digit', 
                      minute: '2-digit' 
                    }) : 
                    '—'
                  }
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}