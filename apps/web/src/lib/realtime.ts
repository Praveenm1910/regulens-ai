import { useEffect, useState } from 'react';
import { queryClient, queryKeys } from './query';
import { API_BASE_URL } from './api';

export interface RealtimeEvent {
  id: string;
  type: string;
  data: Record<string, unknown>;
  timestamp: string;
}

export function useRealtime() {
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [lastEvent, setLastEvent] = useState<RealtimeEvent | null>(null);

  useEffect(() => {
    const streamUrl = `${API_BASE_URL}/realtime/stream`;
    let eventSource: EventSource | null = null;
    let retryTimeout: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      try {
        eventSource = new EventSource(streamUrl);

        eventSource.onopen = () => {
          setIsConnected(true);
        };

        const handleIncoming = (event: MessageEvent) => {
          try {
            const parsed = JSON.parse(event.data) as RealtimeEvent;
            setLastEvent(parsed);

            // Invalidate queries to reflect real-time updates across the console
            if (parsed.type === 'FINDING_REVIEWED') {
              void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
              void queryClient.invalidateQueries({ queryKey: queryKeys.dashboardSummary });
              void queryClient.invalidateQueries({ queryKey: queryKeys.reviewQueue });
              void queryClient.invalidateQueries({ queryKey: queryKeys.auditLogs });
            } else if (parsed.type === 'WORKFLOW_STEP_COMPLETED') {
              void queryClient.invalidateQueries({ queryKey: queryKeys.findings });
              void queryClient.invalidateQueries({ queryKey: queryKeys.dashboardSummary });
              void queryClient.invalidateQueries({ queryKey: queryKeys.regulations });
            } else if (parsed.type === 'REGULATORY_UPDATE') {
              void queryClient.invalidateQueries({ queryKey: queryKeys.regulations });
              void queryClient.invalidateQueries({ queryKey: queryKeys.dashboardSummary });
            }
          } catch {
            // Ignore parse errors on ping/keep-alive frames
          }
        };

        eventSource.addEventListener('CONNECTED', handleIncoming);
        eventSource.addEventListener('FINDING_REVIEWED', handleIncoming);
        eventSource.addEventListener('WORKFLOW_STEP_COMPLETED', handleIncoming);
        eventSource.addEventListener('REGULATORY_UPDATE', handleIncoming);
        eventSource.addEventListener('SYSTEM_NOTIFICATION', handleIncoming);
        eventSource.onmessage = handleIncoming;

        eventSource.onerror = () => {
          setIsConnected(false);
          if (eventSource) {
            eventSource.close();
            eventSource = null;
          }
          // Retry connection after 5 seconds
          retryTimeout = setTimeout(connect, 5000);
        };
      } catch {
        setIsConnected(false);
        retryTimeout = setTimeout(connect, 5000);
      }
    };

    connect();

    return () => {
      if (eventSource) eventSource.close();
      if (retryTimeout) clearTimeout(retryTimeout);
    };
  }, []);

  return { isConnected, lastEvent };
}
