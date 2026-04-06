'use client';

import Link from 'next/link';
import { startTransition, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowRight, Loader2, MessageSquare, PanelLeftClose, PanelLeftOpen, Plus, Send, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { AgentGraphWorkspace } from '@/components/editor/AgentGraphWorkspace';
import { cn } from '@/lib/utils';

type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
};

type GraphProperty = {
  id: string;
  name?: string;
  data_type?: string;
  description?: string;
  value?: string;
};

type GraphEntity = {
  id: string;
  name?: string;
  description?: string;
  type?: string;
  entity_category?: string;
  node_kind?: string;
  instance_label?: string;
  properties?: GraphProperty[];
};

type GraphRelation = {
  from_id: string;
  from_name?: string;
  relation: string;
  to_id: string;
  to_name?: string;
};

type GraphOverview = {
  stats?: {
    entity_count?: number;
    property_count?: number;
    relation_count?: number;
  };
  sample_entities?: GraphEntity[];
  sample_relations?: GraphRelation[];
};

type InstanceOverview = {
  stats?: {
    instance_count?: number;
    instance_relation_count?: number;
  };
  top_instance_labels?: Array<{
    label?: string;
    count?: number;
  }>;
  sample_instances?: GraphEntity[];
  sample_relations?: GraphRelation[];
};

type GraphContext = {
  query?: string;
  neo4j_available?: boolean;
  message?: string;
  used_keywords?: string[];
  matched_entities?: GraphEntity[];
  related_entities?: GraphEntity[];
  related_relations?: GraphRelation[];
  matched_instances?: GraphEntity[];
  related_instances?: GraphEntity[];
  related_instance_relations?: GraphRelation[];
  overview?: GraphOverview;
  instance_overview?: InstanceOverview;
};

type ChatResponsePayload = {
  reply?: string;
  used_tools?: string[];
  used_graph_tools?: boolean;
  graph_context?: GraphContext | null;
  graphiti_memories?: string[];
};

type ChatSession = {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: Message[];
  graphContext: GraphContext | null;
};

type PersistedWorkspace = {
  sessions?: Array<Omit<ChatSession, 'graphContext'> & { graphContext?: null }>;
  activeSessionId?: string;
  isSessionCollapsed?: boolean;
};

const WORKSPACE_STORAGE_KEY = 'ontology-agent-workspace-v1';
const CHAT_TIMEOUT_MS = 30000;

function createWelcomeMessage(): Message {
  return {
    id: `assistant-welcome-${Date.now()}`,
    role: 'assistant',
    content: '你好，我是采购领域数据智能分析助手。你可以直接问采购订单、采购申请、供应商、合同、收货、发票、付款和相关关系，我会结合 Neo4j 图数据回答。',
  };
}

function createSession(): ChatSession {
  const now = Date.now();
  return {
    id: `workspace-thread-${now}-${Math.random().toString(36).slice(2, 7)}`,
    title: '新会话',
    createdAt: now,
    updatedAt: now,
    messages: [createWelcomeMessage()],
    graphContext: null,
  };
}

function buildSessionTitle(question: string): string {
  const normalized = question.trim();
  if (!normalized) return '新会话';
  return normalized.length <= 20 ? normalized : `${normalized.slice(0, 20)}...`;
}

function formatSessionTime(timestamp: number): string {
  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(new Date(timestamp));
}

function normalizeSession(input: ChatSession): ChatSession {
  return {
    id: input.id,
    title: input.title || '新会话',
    createdAt: Number(input.createdAt) || Date.now(),
    updatedAt: Number(input.updatedAt) || Date.now(),
    messages: Array.isArray(input.messages) && input.messages.length > 0 ? input.messages : [createWelcomeMessage()],
    graphContext: input.graphContext || null,
  };
}

async function readBackendErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const payload = await response.json() as {
      detail?: string | { message?: string };
    };
    if (typeof payload.detail === 'string' && payload.detail.trim()) {
      return payload.detail;
    }
    if (
      payload.detail &&
      typeof payload.detail === 'object' &&
      typeof payload.detail.message === 'string' &&
      payload.detail.message.trim()
    ) {
      return payload.detail.message;
    }
  } catch (error) {
    console.warn('Failed to parse backend error payload:', error);
  }
  return fallback;
}

export default function HomePage() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState('');
  const [isSessionCollapsed, setIsSessionCollapsed] = useState(false);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [isHydrated, setIsHydrated] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const defaultSession = createSession();
    try {
      const cached = window.localStorage.getItem(WORKSPACE_STORAGE_KEY);
      if (!cached) {
        setSessions([defaultSession]);
        setActiveSessionId(defaultSession.id);
        return;
      }

      const parsed = JSON.parse(cached) as PersistedWorkspace;
      const restoredRaw = Array.isArray(parsed.sessions) ? parsed.sessions : [];
      const restored = restoredRaw
        .filter((item): item is ChatSession => !!item && typeof item.id === 'string')
        .map((item) => normalizeSession(item));

      if (restored.length === 0) {
        setSessions([defaultSession]);
        setActiveSessionId(defaultSession.id);
        return;
      }

      setSessions(restored);
      const targetId = parsed.activeSessionId;
      const exists = !!targetId && restored.some((item) => item.id === targetId);
      setActiveSessionId(exists ? targetId : restored[0].id);
      setIsSessionCollapsed(Boolean(parsed.isSessionCollapsed));
    } catch (error) {
      console.error('Failed to restore workspace sessions:', error);
      setSessions([defaultSession]);
      setActiveSessionId(defaultSession.id);
    } finally {
      setIsHydrated(true);
    }
  }, []);

  useEffect(() => {
    if (!isHydrated) return;
    const persistedSessions = sessions.map((session) => ({
      id: session.id,
      title: session.title,
      createdAt: session.createdAt,
      updatedAt: session.updatedAt,
      messages: session.messages,
      graphContext: null,
    }));
    const payload: PersistedWorkspace = {
      sessions: persistedSessions,
      activeSessionId,
      isSessionCollapsed,
    };
    window.localStorage.setItem(WORKSPACE_STORAGE_KEY, JSON.stringify(payload));
  }, [sessions, activeSessionId, isSessionCollapsed, isHydrated]);

  useEffect(() => {
    if (sessions.length === 0) return;
    if (!activeSessionId) {
      setActiveSessionId(sessions[0].id);
      return;
    }
    const hasActive = sessions.some((item) => item.id === activeSessionId);
    if (!hasActive) {
      setActiveSessionId(sessions[0].id);
    }
  }, [sessions, activeSessionId]);

  const activeSession = useMemo(
    () => sessions.find((item) => item.id === activeSessionId) || null,
    [sessions, activeSessionId]
  );

  const orderedSessions = useMemo(
    () => [...sessions].sort((a, b) => b.updatedAt - a.updatedAt),
    [sessions]
  );

  const currentGraphContext = activeSession?.graphContext || null;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSessionId, activeSession?.messages.length, currentGraphContext]);

  const hasGraphPanel = useMemo(() => {
    if (!currentGraphContext?.neo4j_available) return false;
    const matchedCount = currentGraphContext?.matched_entities?.length || 0;
    const relatedEntityCount = currentGraphContext?.related_entities?.length || 0;
    const relationCount = currentGraphContext?.related_relations?.length || 0;
    const matchedInstanceCount = currentGraphContext?.matched_instances?.length || 0;
    const relatedInstanceCount = currentGraphContext?.related_instances?.length || 0;
    const relatedInstanceRelationCount = currentGraphContext?.related_instance_relations?.length || 0;
    const overviewEntityCount = currentGraphContext?.overview?.sample_entities?.length || 0;
    const overviewRelationCount = currentGraphContext?.overview?.sample_relations?.length || 0;
    const overviewInstanceCount = currentGraphContext?.instance_overview?.sample_instances?.length || 0;
    const overviewInstanceRelationCount = currentGraphContext?.instance_overview?.sample_relations?.length || 0;
    return (
      matchedCount +
      relatedEntityCount +
      relationCount +
      matchedInstanceCount +
      relatedInstanceCount +
      relatedInstanceRelationCount +
      overviewEntityCount +
      overviewRelationCount +
      overviewInstanceCount +
      overviewInstanceRelationCount >
      0
    );
  }, [currentGraphContext]);

  const handleCreateSession = () => {
    const next = createSession();
    setSessions((prev) => [next, ...prev]);
    setActiveSessionId(next.id);
    setInput('');
  };

  const handleSend = async () => {
    const question = input.trim();
    if (!question || isSending || !activeSession) return;

    const sessionId = activeSession.id;
    const now = Date.now();
    const userMessage: Message = {
      id: `user-${now}`,
      role: 'user',
      content: question,
    };

    setSessions((prev) =>
      prev.map((item) => {
        if (item.id !== sessionId) return item;
        const shouldRetitle = item.title === '新会话' || item.messages.length <= 1;
        return {
          ...item,
          title: shouldRetitle ? buildSessionTitle(question) : item.title,
          updatedAt: Date.now(),
          messages: [...item.messages, userMessage],
        };
      })
    );

    setInput('');
    setIsSending(true);
    setSessions((prev) =>
      prev.map((item) =>
        item.id === sessionId
          ? {
              ...item,
              graphContext: null,
            }
          : item
      )
    );

    const chatController = new AbortController();
    const chatTimeoutId = window.setTimeout(() => {
      chatController.abort();
    }, CHAT_TIMEOUT_MS);
    try {
      const chatResponse = await fetch('http://127.0.0.1:8000/api/v1/agent/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: chatController.signal,
        body: JSON.stringify({
          message: question,
          thread_id: sessionId,
        }),
      });

      if (!chatResponse.ok) {
        const backendMessage = await readBackendErrorMessage(
          chatResponse,
          `回答生成失败（HTTP ${chatResponse.status}）。`
        );
        throw new Error(backendMessage);
      }

      const payload = await chatResponse.json() as ChatResponsePayload;
      const nextGraphContext = payload.used_graph_tools ? (payload.graph_context || null) : null;
      startTransition(() => {
        setSessions((prev) =>
          prev.map((item) =>
            item.id === sessionId
              ? {
                  ...item,
                  updatedAt: Date.now(),
                  graphContext: nextGraphContext,
                  messages: [
                    ...item.messages,
                    {
                      id: `assistant-${Date.now()}`,
                      role: 'assistant',
                      content: payload.reply || '未返回有效结果。',
                    },
                  ],
                }
              : item
          )
        );
      });
    } catch (error) {
      console.error('Failed to query agent chat:', error);
      const errorTip = error instanceof DOMException && error.name === 'AbortError'
        ? '回答超时（30秒），请重试或简化问题。'
        : (error instanceof Error && error.message
          ? error.message
          : '回答生成失败，请检查后端服务后重试。');
      window.alert(errorTip);
      startTransition(() => {
        setSessions((prev) =>
          prev.map((item) =>
            item.id === sessionId
              ? {
                  ...item,
                  updatedAt: Date.now(),
                  graphContext: null,
                  messages: [
                    ...item.messages,
                    {
                      id: `assistant-error-${Date.now()}`,
                      role: 'assistant',
                      content: errorTip,
                    },
                  ],
                }
              : item
          )
        );
      });
    } finally {
      window.clearTimeout(chatTimeoutId);
      setIsSending(false);
    }
  };

  if (!isHydrated) {
    return (
      <main className="flex h-screen items-center justify-center bg-slate-50 text-slate-500">
        正在加载会话...
      </main>
    );
  }

  return (
    <main className="h-screen overflow-hidden bg-[radial-gradient(circle_at_15%_10%,_rgba(37,99,235,0.2),_transparent_34%),radial-gradient(circle_at_85%_12%,_rgba(14,165,233,0.16),_transparent_30%),linear-gradient(180deg,_#f8fbff_0%,_#edf4fb_50%,_#e8eef7_100%)] text-slate-900">
      <div className="mx-auto flex h-full w-full max-w-[1600px] flex-col px-4 py-4 lg:px-7">
        <section
          className={cn(
            'grid min-h-0 flex-1 gap-4',
            isSessionCollapsed ? 'lg:grid-cols-[minmax(0,1fr)]' : 'lg:grid-cols-[280px_minmax(0,1fr)]',
            hasGraphPanel
              ? (isSessionCollapsed
                ? 'xl:grid-cols-[minmax(0,1fr)_minmax(420px,0.95fr)]'
                : 'xl:grid-cols-[280px_minmax(0,1fr)_minmax(420px,0.95fr)]')
              : ''
          )}
        >
          {!isSessionCollapsed ? (
            <aside className="relative flex min-h-0 flex-col overflow-hidden rounded-3xl border border-white/75 bg-white/82 shadow-[0_26px_80px_-54px_rgba(15,23,42,0.5)] backdrop-blur">
              <div className="border-b border-slate-100 px-4 py-4">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="flex items-center gap-2 text-[14px] font-semibold text-slate-900">
                    <MessageSquare className="h-4 w-4 text-blue-500" />
                    历史会话
                  </h2>
                  <Button
                    type="button"
                    onClick={handleCreateSession}
                    variant="outline"
                    className="h-8 rounded-full border-slate-300 bg-white px-3 text-[12px] font-medium text-slate-700 shadow-sm hover:bg-slate-50"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span className="ml-1">新会话</span>
                  </Button>
                </div>
              </div>

              <div className="min-h-0 flex-1 overflow-y-auto px-3 py-3">
                <div className="flex flex-col gap-2">
                  {orderedSessions.map((session) => {
                    const preview = session.messages[session.messages.length - 1]?.content || '暂无消息';
                    const isActive = session.id === activeSessionId;
                    return (
                      <button
                        key={session.id}
                        type="button"
                        onClick={() => {
                          setActiveSessionId(session.id);
                          setInput('');
                        }}
                        className={cn(
                          'w-full rounded-2xl border px-3 py-2 text-left transition-colors',
                          isActive
                            ? 'border-blue-300 bg-blue-50/80 shadow-sm shadow-blue-100'
                            : 'border-slate-200 bg-white hover:border-blue-200 hover:bg-slate-50'
                        )}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <p className="truncate text-[12px] font-semibold text-slate-900">{session.title}</p>
                          <span className="shrink-0 text-[10px] text-slate-500">{formatSessionTime(session.updatedAt)}</span>
                        </div>
                        <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-slate-500">{preview}</p>
                      </button>
                    );
                  })}
                </div>
              </div>
            </aside>
          ) : null}

          <div className="relative flex min-h-0 flex-col overflow-hidden rounded-3xl border border-white/75 bg-white/80 shadow-[0_30px_90px_-54px_rgba(15,23,42,0.5)] backdrop-blur">
            <div className="pointer-events-none absolute inset-x-8 top-0 h-28 rounded-b-[44px] bg-[radial-gradient(circle,_rgba(37,99,235,0.16),_transparent_72%)] blur-2xl" />
            <div className="relative z-10 flex items-center justify-between border-b border-slate-100 px-5 py-4">
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setIsSessionCollapsed((prev) => !prev)}
                  className="h-8 rounded-full border-slate-300 bg-white px-2.5 text-slate-700 shadow-sm hover:bg-slate-50 active:translate-y-0"
                  title={isSessionCollapsed ? '展开历史会话' : '收起历史会话'}
                >
                  {isSessionCollapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
                </Button>
                <h2 className="text-[15px] font-semibold text-slate-900">采购数据智能分析</h2>
              </div>
              <div className="flex items-center gap-2">
                <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] text-slate-500">
                  <Sparkles className="h-3.5 w-3.5 text-blue-500" />
                  {isSending ? '按需调用工具中' : '等待输入'}
                </div>
                <Link href="/editor">
                  <Button variant="outline" className="h-8 rounded-full border-slate-300 bg-white px-3 text-[12px] font-medium text-slate-700 shadow-sm hover:bg-slate-50">
                    打开本体建模
                    <ArrowRight className="ml-1 h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            </div>

            <div className="relative z-10 flex-1 overflow-y-auto px-5 py-5">
              <div className="mx-auto flex w-full max-w-[860px] flex-col gap-4">
                {(activeSession?.messages || []).map((message) => (
                  <div
                    key={message.id}
                    className={cn(
                      'max-w-[82%] rounded-2xl px-4 py-3 text-[14px] leading-6 shadow-sm',
                      message.role === 'user'
                        ? 'self-end rounded-tr-sm bg-blue-600 text-white shadow-blue-600/25'
                        : 'self-start rounded-tl-sm border border-slate-200 bg-white text-slate-700'
                    )}
                  >
                    {message.content}
                  </div>
                ))}
                {isSending ? (
                  <div className="self-start flex items-center gap-2 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-slate-700 shadow-sm">
                    <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
                    <span className="text-[13px] text-slate-500">正在分析采购问题并按需调用工具...</span>
                  </div>
                ) : null}
                <div ref={messagesEndRef} />
              </div>
            </div>

            <div className="relative z-10 border-t border-slate-100 bg-white/92 px-5 py-4">
              <div className="mx-auto flex w-full max-w-[860px] gap-3">
                <Input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder="输入问题，例如：采购订单有哪些关键属性？"
                  className="h-11 rounded-xl border-transparent bg-slate-100 text-[14px] focus-visible:bg-white focus-visible:ring-1 focus-visible:ring-blue-500"
                  disabled={isSending || !activeSession}
                />
                <Button
                  type="button"
                  onClick={handleSend}
                  disabled={!input.trim() || isSending || !activeSession}
                  className="h-11 rounded-xl bg-blue-600 px-4 text-[13px] font-medium hover:bg-blue-700"
                >
                  <Send className="h-4 w-4" />
                  <span className="ml-1">发送</span>
                </Button>
              </div>
            </div>
          </div>

          {hasGraphPanel ? (
            <AgentGraphWorkspace context={currentGraphContext as GraphContext} />
          ) : null}
        </section>
      </div>
    </main>
  );
}
