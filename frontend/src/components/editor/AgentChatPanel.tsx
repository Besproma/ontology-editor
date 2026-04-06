import { useState, useRef, useEffect } from 'react';
import { Bot, X, Send, Maximize2, Minimize2, Loader2, MessageSquareText } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';
import axios from 'axios';

type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
};

type AgentChatPanelProps = {
  mode?: 'floating' | 'embedded';
  defaultOpen?: boolean;
  defaultExpanded?: boolean;
  panelClassName?: string;
  launcherClassName?: string;
};

export function AgentChatPanel({
  mode = 'floating',
  defaultOpen = false,
  defaultExpanded = false,
  panelClassName,
  launcherClassName,
}: AgentChatPanelProps) {
  const isFloatingMode = mode === 'floating';
  const [isOpen, setIsOpen] = useState(isFloatingMode ? defaultOpen : true);
  const [isExpanded, setIsExpanded] = useState(isFloatingMode ? defaultExpanded : true);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
      {
        id: '1',
        role: 'assistant',
        content: '你好！我是采购领域数据智能分析助手。你可以问我关于采购订单、采购申请、供应商、合同、收货、发票和付款等企业内部采购数据的问题，我会帮你分析和查询。'
      }
  ]);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isOpen]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await axios.post('http://localhost:8000/api/v1/agent/chat', {
        message: userMessage.content,
        thread_id: 'editor-thread-1'
      });
      
      const botMessage: Message = { 
        id: (Date.now() + 1).toString(), 
        role: 'assistant', 
        content: response.data.reply 
      };
      setMessages((prev) => [...prev, botMessage]);
    } catch (error) {
      console.error(error);
      const errorText = axios.isAxiosError(error)
        ? (
            typeof error.response?.data?.detail === 'string'
              ? error.response?.data?.detail
              : error.response?.data?.detail?.message
          ) || error.message
        : '连接到 Agent 服务失败。';
      const errorMessage: Message = { 
        id: (Date.now() + 1).toString(), 
        role: 'assistant', 
        content: errorText,
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  if (isFloatingMode && !isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className={cn(
          "absolute bottom-6 right-80 mr-6 z-50 flex h-12 w-12 items-center justify-center rounded-full bg-blue-600 text-white shadow-lg shadow-blue-500/30 transition-transform hover:scale-110 hover:bg-blue-700",
          launcherClassName
        )}
      >
        <MessageSquareText className="w-6 h-6" />
      </button>
    );
  }

  return (
    <div
      className={cn(
        isFloatingMode
          ? "absolute bottom-6 right-80 mr-6 z-50 flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xl transition-all duration-300"
          : "relative z-10 flex h-full w-full flex-col overflow-hidden rounded-3xl border border-slate-200/70 bg-white shadow-[0_32px_80px_-48px_rgba(15,23,42,0.48)]",
        isFloatingMode ? (isExpanded ? "h-[600px] w-[450px]" : "h-[450px] w-[350px]") : "",
        panelClassName
      )}
    >
      {/* Header */}
      <div
        className={cn(
          "shrink-0 flex items-center justify-between px-4 py-3",
          isFloatingMode
            ? "bg-slate-800 text-white"
            : "border-b border-slate-200 bg-[linear-gradient(140deg,_rgba(248,250,252,1)_0%,_rgba(239,246,255,0.95)_100%)] text-slate-900"
        )}
      >
        <div className="flex items-center gap-2.5">
          <div
            className={cn(
              "flex h-8 w-8 items-center justify-center rounded-xl",
              isFloatingMode ? "bg-slate-700" : "bg-blue-600 text-white shadow-lg shadow-blue-500/25"
            )}
          >
            <Bot className={cn("h-4 w-4", isFloatingMode ? "text-blue-300" : "text-white")} />
          </div>
          <div>
            <h3 className={cn("font-medium", isFloatingMode ? "text-sm" : "text-[14px] text-slate-900")}>采购数据智能分析助手</h3>
            {!isFloatingMode ? (
              <p className="text-[12px] text-slate-500">面向企业内部采购领域数据的问答与分析工作区</p>
            ) : null}
          </div>
        </div>
        {isFloatingMode ? (
          <div className="flex items-center gap-1">
            <button 
              onClick={() => setIsExpanded(!isExpanded)}
              className="p-1 hover:bg-slate-700 rounded transition-colors"
            >
              {isExpanded ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
            </button>
            <button 
              onClick={() => setIsOpen(false)}
              className="p-1 hover:bg-slate-700 rounded transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] text-slate-500">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            在线会话
          </div>
        )}
      </div>

      {/* Messages */}
      <div
        className={cn(
          "flex-1 overflow-y-auto p-4 flex flex-col gap-4",
          isFloatingMode
            ? "bg-slate-50/50"
            : "bg-[linear-gradient(180deg,_rgba(248,250,252,0.9)_0%,_rgba(241,245,249,0.82)_100%)]"
        )}
      >
        {messages.map((msg) => (
          <div 
            key={msg.id} 
            className={cn(
              "max-w-[88%] rounded-2xl px-4 py-2 text-sm shadow-sm",
              msg.role === 'user' 
                ? "self-end rounded-tr-sm bg-blue-600 text-white shadow-blue-600/20"
                : "self-start rounded-tl-sm border border-slate-200/90 bg-white text-slate-700"
            )}
          >
            {msg.content}
          </div>
        ))}
        {isLoading && (
          <div className="self-start flex items-center gap-2 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-slate-700 shadow-sm">
            <Loader2 className="w-4 h-4 animate-spin text-blue-500" />
            <span className="text-xs text-slate-500">正在分析采购问题并按需查询图数据...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div
        className={cn(
          "shrink-0 border-t bg-white p-3",
          isFloatingMode ? "" : "border-slate-200"
        )}
      >
        <form 
          onSubmit={(e) => { e.preventDefault(); handleSend(); }}
          className="flex gap-2"
        >
          <Input 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="询问关于采购业务、数据或图谱的问题..." 
            className={cn(
              "flex-1 border-transparent bg-slate-100 focus-visible:ring-1 focus-visible:ring-blue-500 focus-visible:bg-white",
              isFloatingMode ? "rounded-full" : "h-10 rounded-xl"
            )}
            disabled={isLoading}
          />
          <Button 
            type="submit" 
            size={isFloatingMode ? "icon" : "default"} 
            className={cn(
              "bg-blue-600 hover:bg-blue-700 shrink-0",
              isFloatingMode ? "rounded-full" : "h-10 rounded-xl px-4 text-[13px]"
            )}
            disabled={!input.trim() || isLoading}
          >
            <Send className="w-4 h-4" />
            {!isFloatingMode ? <span className="ml-1">发送</span> : null}
          </Button>
        </form>
      </div>
    </div>
  );
}
