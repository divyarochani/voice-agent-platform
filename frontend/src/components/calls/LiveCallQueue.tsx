import React, { useState, useEffect } from 'react';
import { io, Socket } from 'socket.io-client';
import api from '@/services/api';
import { WS_BASE } from '@/utils/constants';

interface QueueItem {
  lead_id: string;
  name: string;
  phone: string;
  status: string;
  queued_at: string;
  priority: string;
  agent_name?: string;
  estimated_wait?: string;
}

interface ActiveCall {
  call_id: string;
  lead_id: string;
  name: string;
  phone: string;
  status: string;
  call_started_at: string;
  duration?: string;
  agent_name?: string;
  outcome?: string;
  outcome_notes?: string;
}

interface QueueStatus {
  queue: QueueItem[];
  active_calls: ActiveCall[];
  queue_length: number;
  active_calls_count: number;
  max_concurrent_calls: number;
}

interface RealtimeUpdate {
  type: 'interested' | 'not_interested' | 'hung_up' | 'callback_requested' | 'answered' | 'no_answer';
  customerName: string;
  phone: string;
  message: string;
  agentName: string;
}

interface LiveCallQueueProps {
  onRealtimeUpdate?: (update: RealtimeUpdate) => void;
  agentId?: string;  // Agent ID to join specific room for transcript events
}

const LiveCallQueue: React.FC<LiveCallQueueProps> = ({ onRealtimeUpdate, agentId }) => {
  const [queueStatus, setQueueStatus] = useState<QueueStatus>({
    queue: [],
    active_calls: [],
    queue_length: 0,
    active_calls_count: 0,
    max_concurrent_calls: 5
  });
  const [socket, setSocket] = useState<Socket | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    // Initialize WebSocket connection using WS_BASE from constants
    const newSocket = io(WS_BASE, {
      transports: ['websocket', 'polling'],  // Try WebSocket first, fallback to polling
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionAttempts: 5
    });
    setSocket(newSocket);

    newSocket.on('connect', () => {
      console.log('🔌 Connected to live call updates');
      setIsConnected(true);
      
      // Join agent-specific room for transcript events
      if (agentId) {
        newSocket.emit('join_agent', { agent_id: agentId });
        console.log(`📡 Joined agent room: agent_${agentId}`);
      }
    });

    newSocket.on('disconnect', (reason) => {
      console.log('🔌 Disconnected from live call updates:', reason);
      setIsConnected(false);
    });

    newSocket.on('connect_error', (error) => {
      console.error('❌ Connection error:', error);
    });

    newSocket.on('reconnect', (attemptNumber) => {
      console.log(`🔄 Reconnected after ${attemptNumber} attempts`);
    });

    newSocket.on('reconnect_attempt', (attemptNumber) => {
      console.log(`🔄 Reconnection attempt ${attemptNumber}...`);
    });

    newSocket.on('reconnect_error', (error) => {
      console.error('❌ Reconnection error:', error);
    });

    newSocket.on('reconnect_failed', () => {
      console.error('❌ Reconnection failed after all attempts');
    });

    // Listen for queue updates
    newSocket.on('call_queue_update', (data) => {
      console.log('📊 Queue update:', data);
      setQueueStatus(prev => ({
        ...prev,
        queue: data.queue,
        queue_length: data.queue_length,
        active_calls_count: data.active_calls_count
      }));
    });

    // Listen for call status updates
    newSocket.on('call_status_update', (data) => {
      console.log('📞 Call status update:', data);
      setQueueStatus(prev => {
        // Check if call already exists in the list
        const exists = prev.active_calls.some(c => c.call_id === data.call_id);
        
        const updated = exists
          ? // Update existing call
            prev.active_calls.map(call =>
              call.call_id === data.call_id
                ? { ...call, status: data.status, ...data.call_info }
                : call
            )
          : // Add new call to the list
            [...prev.active_calls, { 
              call_id: data.call_id, 
              status: data.status,
              ...data.call_info 
            }];
        
        return {
          ...prev,
          active_calls: updated,
          active_calls_count: updated.length
        };
      });

      // Generate real-time update for status changes
      if (data.call_info && onRealtimeUpdate) {
        const customerName = data.call_info.name || 'Unknown Customer';
        const phone = data.call_info.phone || '';
        const agentName = data.call_info.agent_name || 'Agent';

        if (data.status === 'answered') {
          onRealtimeUpdate({
            type: 'answered',
            customerName,
            phone,
            message: `Call answered by ${customerName}`,
            agentName
          });
        } else if (data.status === 'no_answer') {
          onRealtimeUpdate({
            type: 'no_answer',
            customerName,
            phone,
            message: `${customerName} did not answer the call`,
            agentName
          });
        }
      }
    });

    // Listen for call outcome updates
    newSocket.on('call_outcome_update', (data) => {
      console.log('🎯 Call outcome update:', data);
      setQueueStatus(prev => {
        // Check if call already exists in the list
        const exists = prev.active_calls.some(c => c.call_id === data.call_id);
        
        const updated = exists
          ? // Update existing call
            prev.active_calls.map(call =>
              call.call_id === data.call_id
                ? { ...call, outcome: data.outcome, outcome_notes: data.notes }
                : call
            )
          : // Add new call to the list (shouldn't happen often, but handle it)
            [...prev.active_calls, { 
              call_id: data.call_id, 
              outcome: data.outcome,
              outcome_notes: data.notes,
              ...data.call_info 
            }];
        
        return {
          ...prev,
          active_calls: updated,
          active_calls_count: updated.length
        };
      });
      
      // Generate real-time update for outcomes
      if (data.call_info && onRealtimeUpdate) {
        const customerName = data.call_info.name || 'Unknown Customer';
        const phone = data.call_info.phone || '';
        const agentName = data.call_info.agent_name || 'Agent';
        
        let message = '';
        let type: RealtimeUpdate['type'] = 'interested';

        switch (data.outcome) {
          case 'interested':
            type = 'interested';
            message = `${customerName} is INTERESTED! ${data.notes || 'Showed interest in the offer'}`;
            break;
          case 'not_interested':
            type = 'not_interested';
            message = `${customerName} said NOT INTERESTED. ${data.notes || 'Not interested in the offer'}`;
            break;
          case 'callback_requested':
            type = 'callback_requested';
            message = `${customerName} requested a CALLBACK. ${data.notes || 'Asked to call back later'}`;
            break;
          case 'hung_up':
            type = 'hung_up';
            message = `${customerName} HUNG UP the call. ${data.notes || 'Call ended abruptly'}`;
            break;
          default:
            message = `${customerName}: ${data.notes || 'Call outcome updated'}`;
        }

        onRealtimeUpdate({
          type,
          customerName,
          phone,
          message,
          agentName
        });
      }
      
      // Show notification for important outcomes
      if (data.outcome === 'not_interested') {
        console.log(`🚫 ${data.call_info?.name || 'Customer'} said NOT INTERESTED: ${data.notes}`);
      } else if (data.outcome === 'interested') {
        console.log(`✅ ${data.call_info?.name || 'Customer'} is INTERESTED: ${data.notes}`);
      } else if (data.outcome === 'callback_requested') {
        console.log(`📞 ${data.call_info?.name || 'Customer'} requested CALLBACK: ${data.notes}`);
      } else if (data.outcome === 'hung_up') {
        console.log(`📴 ${data.call_info?.name || 'Customer'} HUNG UP: ${data.notes}`);
      }
    });

    // Listen for transcript updates (agent-specific room)
    newSocket.on('transcript_update', (data) => {
      console.log('📝 Transcript update:', data);
      // Handle transcript display (can be added to UI later)
    });

    // Listen for call started events (agent-specific room)
    newSocket.on('call_started', (data) => {
      console.log('📞 Call started:', data);
      // Handle call start notification
    });

    // Listen for call ended events (agent-specific room)
    newSocket.on('call_ended', (data) => {
      console.log('📴 Call ended:', data);
      // Handle call end notification
    });

    // Load initial queue status
    loadQueueStatus();

    return () => {
      newSocket.close();
    };
  }, [onRealtimeUpdate, agentId]);  // Add agentId to dependencies

  // ✅ BUG FIX 5: Add polling fallback for when Socket.IO events are missed
  useEffect(() => {
    // Poll every 10 seconds as a fallback
    const interval = setInterval(() => {
      loadQueueStatus();
      console.log('🔄 Polling queue status (fallback)');
    }, 10000);

    return () => clearInterval(interval);
  }, []);

  const syncExistingCalls = async () => {
    try {
      const response = await api.get('/api/live-calls/sync-existing-calls');
      if (response.data.success) {
        console.log('✅ Synced existing calls:', response.data);
        loadQueueStatus(); // Refresh the data
      }
    } catch (error) {
      console.error('❌ Error syncing calls:', error);
    }
  };

  const simulateTestCalls = async () => {
    try {
      const response = await api.post('/api/live-calls/demo/populate-test-data');
      if (response.data.success) {
        console.log('✅ Test calls created:', response.data);
        loadQueueStatus(); // Refresh the data
        
        // Generate some test real-time updates
        if (onRealtimeUpdate) {
          setTimeout(() => {
            onRealtimeUpdate({
              type: 'answered',
              customerName: 'Rajesh Kumar',
              phone: '+919876543210',
              message: 'Call answered by Rajesh Kumar',
              agentName: 'Summer Offer Agent'
            });
          }, 2000);

          setTimeout(() => {
            onRealtimeUpdate({
              type: 'interested',
              customerName: 'Priya Sharma',
              phone: '+919876543211',
              message: 'Priya Sharma is INTERESTED! Tell me more about pricing',
              agentName: 'Summer Offer Agent'
            });
          }, 4000);

          setTimeout(() => {
            onRealtimeUpdate({
              type: 'not_interested',
              customerName: 'Amit Patel',
              phone: '+919876543212',
              message: 'Amit Patel said NOT INTERESTED. Already enrolled elsewhere',
              agentName: 'Summer Offer Agent'
            });
          }, 6000);

          setTimeout(() => {
            onRealtimeUpdate({
              type: 'callback_requested',
              customerName: 'Sunita Gupta',
              phone: '+919876543213',
              message: 'Sunita Gupta requested a CALLBACK. Call back tomorrow evening',
              agentName: 'Summer Offer Agent'
            });
          }, 8000);

          setTimeout(() => {
            onRealtimeUpdate({
              type: 'hung_up',
              customerName: 'Vikash Singh',
              phone: '+919876543214',
              message: 'Vikash Singh HUNG UP the call. Call ended after 3 seconds',
              agentName: 'Summer Offer Agent'
            });
          }, 10000);
        }
      }
    } catch (error) {
      console.error('❌ Error creating test calls:', error);
    }
  };

  const loadQueueStatus = async () => {
    try {
      const response = await api.get('/api/live-calls/queue-status');
      setQueueStatus(response.data);
    } catch (error) {
      console.error('❌ Error loading queue status:', error);
    }
  };

  const getStatusColor = (status: string) => {
    const colors = {
      queued: 'bg-gray-100 text-gray-800',
      calling: 'bg-blue-100 text-blue-800',
      ringing: 'bg-yellow-100 text-yellow-800',
      answered: 'bg-green-100 text-green-800',
      no_answer: 'bg-red-100 text-red-800',
      busy: 'bg-orange-100 text-orange-800',
      failed: 'bg-red-100 text-red-800',
      completed: 'bg-green-100 text-green-800'
    };
    return colors[status as keyof typeof colors] || 'bg-gray-100 text-gray-800';
  };

  const getOutcomeColor = (outcome: string) => {
    const colors = {
      interested: 'bg-green-100 text-green-800',
      not_interested: 'bg-red-100 text-red-800',
      callback_requested: 'bg-blue-100 text-blue-800',
      voicemail: 'bg-yellow-100 text-yellow-800',
      wrong_number: 'bg-gray-100 text-gray-800',
      no_response: 'bg-gray-100 text-gray-800',
      hung_up: 'bg-orange-100 text-orange-800',
      busy_signal: 'bg-purple-100 text-purple-800'
    };
    return colors[outcome as keyof typeof colors] || 'bg-gray-100 text-gray-800';
  };

  const getOutcomeEmoji = (outcome: string) => {
    const emojis = {
      interested: '✅',
      not_interested: '🚫',
      callback_requested: '📞',
      voicemail: '📧',
      wrong_number: '❓',
      no_response: '🔇',
      hung_up: '📴',
      busy_signal: '📵'
    };
    return emojis[outcome as keyof typeof emojis] || '❔';
  };

  const formatTime = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Live Call Queue</h2>
          <p className="text-gray-600">Real-time call monitoring and status tracking</p>
        </div>
        <div className="flex items-center space-x-4">
          <button
            onClick={syncExistingCalls}
            className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700"
          >
            Sync Existing Calls
          </button>
          <div className={`flex items-center space-x-2 px-3 py-1 rounded-full text-sm ${
            isConnected ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
          }`}>
            <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
            <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-blue-600">{queueStatus.queue_length}</div>
          <div className="text-sm text-gray-600">In Queue</div>
        </div>
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-green-600">{queueStatus.active_calls_count}</div>
          <div className="text-sm text-gray-600">Active Calls</div>
        </div>
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-green-500">
            {queueStatus.active_calls.filter(call => call.outcome === 'interested').length}
          </div>
          <div className="text-sm text-gray-600">✅ Interested</div>
        </div>
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-red-500">
            {queueStatus.active_calls.filter(call => call.outcome === 'not_interested').length}
          </div>
          <div className="text-sm text-gray-600">🚫 Not Interested</div>
        </div>
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-blue-500">
            {queueStatus.active_calls.filter(call => call.outcome === 'callback_requested').length}
          </div>
          <div className="text-sm text-gray-600">📞 Callback</div>
        </div>
        <div className="bg-white p-4 rounded-lg border">
          <div className="text-2xl font-bold text-orange-500">
            {queueStatus.active_calls.filter(call => call.outcome === 'hung_up').length}
          </div>
          <div className="text-sm text-gray-600">📴 Hung Up</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Call Queue */}
        <div className="bg-white rounded-lg border">
          <div className="p-4 border-b">
            <h3 className="text-lg font-semibold text-gray-900">Call Queue</h3>
            <p className="text-sm text-gray-600">{queueStatus.queue_length} leads waiting</p>
          </div>
          <div className="p-4">
            {queueStatus.queue.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <div className="text-4xl mb-2">📞</div>
                <p>No leads in queue</p>
              </div>
            ) : (
              <div className="space-y-3">
                {queueStatus.queue.map((item, index) => (
                  <div key={item.lead_id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className="text-sm font-medium text-gray-500">#{index + 1}</div>
                      <div>
                        <div className="font-medium text-gray-900">{item.name}</div>
                        <div className="text-sm text-gray-600">{item.phone}</div>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      {item.priority === 'high' && (
                        <span className="px-2 py-1 text-xs bg-red-100 text-red-800 rounded-full">High Priority</span>
                      )}
                      <span className={`px-2 py-1 text-xs rounded-full ${getStatusColor(item.status)}`}>
                        {item.status.replace('_', ' ').toUpperCase()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Active Calls */}
        <div className="bg-white rounded-lg border">
          <div className="p-4 border-b">
            <h3 className="text-lg font-semibold text-gray-900">Active Calls</h3>
            <p className="text-sm text-gray-600">{queueStatus.active_calls_count} calls in progress</p>
          </div>
          <div className="p-4">
            {queueStatus.active_calls.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <div className="text-4xl mb-2">🔇</div>
                <p>No active calls</p>
              </div>
            ) : (
              <div className="space-y-3">
                {queueStatus.active_calls.map((call) => (
                  <div key={call.call_id} className="p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <div>
                        <div className="font-medium text-gray-900">{call.name}</div>
                        <div className="text-sm text-gray-600">{call.phone}</div>
                      </div>
                      <div className="flex flex-col items-end space-y-1">
                        <span className={`px-2 py-1 text-xs rounded-full ${getStatusColor(call.status)}`}>
                          {call.status.replace('_', ' ').toUpperCase()}
                        </span>
                        {call.outcome && (
                          <span className={`px-2 py-1 text-xs rounded-full ${getOutcomeColor(call.outcome)}`}>
                            {getOutcomeEmoji(call.outcome)} {call.outcome.replace('_', ' ').toUpperCase()}
                          </span>
                        )}
                      </div>
                    </div>
                    
                    {call.outcome_notes && (
                      <div className="mt-2 pt-2 border-t border-gray-200">
                        <div className="text-sm text-gray-600 italic">"{call.outcome_notes}"</div>
                      </div>
                    )}
                    
                    <div className="mt-2 text-xs text-gray-500">
                      Started: {formatTime(call.call_started_at)}
                      {call.outcome && call.outcome_updated_at && (
                        <span className="ml-2">• Outcome: {formatTime(call.outcome_updated_at)}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default LiveCallQueue;