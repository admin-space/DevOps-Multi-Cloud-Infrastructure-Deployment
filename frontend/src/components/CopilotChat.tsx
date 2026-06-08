import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, X, Bot, User, Trash2 } from 'lucide-react';
import { api } from '../api';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

interface CopilotChatProps {
  isOpen: boolean;
  onClose: () => void;
  prefilledPrompt?: string;
  onClearPrefilled?: () => void;
}

export const CopilotChat: React.FC<CopilotChatProps> = ({
  isOpen,
  onClose,
  prefilledPrompt,
  onClearPrefilled
}) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: "Hi! I am your **FinOps AI Copilot**. I can help analyze your multi-cloud spending, locate waste hotspots, and explain how to apply right-sizing recommendations. Try asking me a question or clicking one of the shortcuts below!",
      timestamp: new Date()
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  
  const chatEndRef = useRef<HTMLDivElement>(null);

  const shortcuts = [
    "Why is my AWS bill increasing?",
    "Show top cost drivers.",
    "Which resources can be optimized?",
    "How much can I save this month?",
    "Generate executive summary."
  ];

  // Auto-scroll to bottom of chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Handle prefilled prompts from recommendation cards
  useEffect(() => {
    if (prefilledPrompt && isOpen) {
      handleSendMessage(prefilledPrompt);
      if (onClearPrefilled) onClearPrefilled();
    }
  }, [prefilledPrompt, isOpen]);

  const handleSendMessage = async (textToSend: string) => {
    if (!textToSend.trim() || loading) return;

    const userMsg: Message = {
      role: 'user',
      content: textToSend,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.post("/chat/ask", { prompt: textToSend });
      const assistantMsg: Message = {
        role: 'assistant',
        content: res.response,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (err: any) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `❌ Error: ${err.message || 'Unable to connect to Copilot'}`,
        timestamp: new Date()
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleClearHistory = () => {
    setMessages([
      {
        role: 'assistant',
        content: "Chat history cleared. How can I assist you with your cloud costs today?",
        timestamp: new Date()
      }
    ]);
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-y-0 right-0 w-[420px] max-w-full bg-slate-950/95 border-l border-brand-border/40 shadow-2xl z-50 flex flex-col backdrop-blur-xl animate-in slide-in-from-right duration-300">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-brand-border/40 bg-brand-dark/80">
        <div className="flex items-center space-x-2.5">
          <div className="p-1.5 bg-brand-blue/15 rounded-lg text-brand-glow">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-white font-bold text-sm">FinOps Copilot</h3>
            <span className="text-[10px] text-slate-400 font-semibold flex items-center">
              <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full mr-1 animate-pulse"></span>
              AI RAG Active
            </span>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <button 
            onClick={handleClearHistory} 
            className="text-slate-500 hover:text-rose-400 p-1.5 rounded-lg transition-colors"
            title="Clear Chat History"
          >
            <Trash2 className="h-4 w-4" />
          </button>
          <button 
            onClick={onClose} 
            className="text-slate-500 hover:text-white p-1.5 rounded-lg transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Message Feed */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {messages.map((msg, index) => (
          <div key={index} className={`flex items-start space-x-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
            {msg.role === 'assistant' && (
              <div className="p-1.5 bg-brand-border/30 rounded-lg text-slate-300 mt-1">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div className={`rounded-2xl p-4 max-w-[85%] text-xs leading-relaxed ${
              msg.role === 'user' 
                ? 'bg-brand-blue text-white rounded-tr-none' 
                : 'bg-brand-card/80 border border-brand-border/30 text-slate-200 rounded-tl-none font-normal'
            }`}>
              {/* Simple inline markdown links & bold tags compiler */}
              {msg.role === 'assistant' ? (
                <div 
                  className="prose prose-invert max-w-none text-xs space-y-2"
                  dangerouslySetInnerHTML={{ 
                    __html: msg.content
                      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                      .replace(/### (.*?)\n/g, '<h4 class="text-white font-bold text-sm mt-2 mb-1">$1</h4>')
                      .replace(/\* (.*?)\n/g, '<li class="ml-4 list-disc">$1</li>')
                      .replace(/`([^`]+)`/g, '<code class="bg-brand-dark px-1.5 py-0.5 rounded border border-brand-border/20">$1</code>')
                      .replace(/\n/g, '<br/>')
                  }}
                />
              ) : (
                <p>{msg.content}</p>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="p-1.5 bg-brand-blue/15 rounded-lg text-brand-glow mt-1">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        
        {loading && (
          <div className="flex items-start space-x-3">
            <div className="p-1.5 bg-brand-border/30 rounded-lg text-slate-300 mt-1">
              <Bot className="h-4 w-4" />
            </div>
            <div className="bg-brand-card/80 border border-brand-border/30 rounded-2xl rounded-tl-none p-4 text-xs text-slate-400">
              <div className="flex space-x-1 items-center h-3">
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"></span>
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.2s]"></span>
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.4s]"></span>
              </div>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      {/* Quick Suggestions */}
      {messages.length === 1 && (
        <div className="px-6 py-2 flex flex-wrap gap-1.5 bg-brand-dark/20 border-t border-brand-border/20">
          {shortcuts.map((shortcut, i) => (
            <button
              key={i}
              onClick={() => handleSendMessage(shortcut)}
              className="text-[10px] bg-slate-900 hover:bg-slate-800 text-brand-glow font-medium px-2.5 py-1.5 rounded-lg border border-brand-border/30 transition-colors"
            >
              {shortcut}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="p-6 border-t border-brand-border/40 bg-brand-dark/80">
        <form 
          onSubmit={(e) => { e.preventDefault(); handleSendMessage(input); }}
          className="relative flex items-center bg-slate-900 border border-brand-border/40 rounded-xl overflow-hidden focus-within:border-brand-glow"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a FinOps question..."
            disabled={loading}
            className="flex-1 bg-transparent px-4 py-3 text-xs text-slate-200 focus:outline-none placeholder-slate-500 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="p-2.5 mr-1.5 bg-brand-blue hover:bg-blue-600 disabled:bg-slate-800 text-white rounded-lg transition-all duration-200 disabled:text-slate-500"
          >
            <Send className="h-3.5 w-3.5" />
          </button>
        </form>
      </div>
    </div>
  );
};
