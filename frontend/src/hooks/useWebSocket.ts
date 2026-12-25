import { useEffect, useRef, useCallback, useState } from 'react';
import { wsClient } from '@/services/websocket';
import type { WSMessage } from '@/types';

export function useWebSocket(url?: string) {
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const handlerRef = useRef<(msg: WSMessage) => void>();

  const onMessage = useCallback((handler: (msg: WSMessage) => void) => {
    handlerRef.current = handler;
  }, []);

  useEffect(() => {
    const connectUrl = url || undefined;
    wsClient.connect(connectUrl);

    const unsub = wsClient.onMessage((msg: WSMessage) => {
      setLastMessage(msg);
      setIsConnected(true);
      handlerRef.current?.(msg);
    });

    // Poll connection state
    const interval = setInterval(() => {
      setIsConnected(wsClient.isConnected);
    }, 2000);

    return () => {
      unsub();
      clearInterval(interval);
      wsClient.close();
    };
  }, [url]);

  const send = useCallback((type: string, payload: unknown) => {
    wsClient.send(type, payload);
  }, []);

  return { lastMessage, isConnected, send, onMessage };
}
