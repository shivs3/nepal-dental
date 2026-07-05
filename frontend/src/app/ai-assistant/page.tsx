'use client';
import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, AlertTriangle, RefreshCw, Sparkles } from 'lucide-react';
import { api } from '@/lib/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  urgency_level?: string;
  timestamp: string;
}

const DISCLAIMER = 'This AI assistant provides informational guidance only and is not a medical diagnosis. Always consult a licensed dentist for proper diagnosis and treatment.';

const SUGGESTED_PROMPTS = [
  'I have a sharp toothache that gets worse with cold',
  'My gums are bleeding when I brush',
  'How much does a root canal cost in Kathmandu?',
  'I chipped my front tooth — is it an emergency?',
  'What is the difference between braces and aligners?',
];

const URGENCY_COLORS: Record<string, string> = {
  low: 'bg-green-50 text-green-700 border-green-200',
  medium: 'bg-yellow-50 text-yellow-700 border-yellow-200',
  high: 'bg-orange-50 text-orange-700 border-orange-200',
  emergency: 'bg-red-50 text-red-700 border-red-200',
};

function UrgencyBadge({ level }: { level: string }) {
  const labels: Record<string, string> = {
    low: '✓ Low Priority',
    medium: '⚠ Moderate — Schedule Soon',
    high: '🔶 High Priority — See Dentist Soon',
    emergency: '🚨 Emergency — Seek Care Immediately',
  };
  return (
    <span className={`text-xs font-medium px-3 py-1 rounded-full border ${URGENCY_COLORS[level] ?? ''}`}>
      {labels[level] ?? level}
    </span>
  );
}

export default function AIAssistantPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: "Hello! I'm NepalDental AI, your dental health assistant. I can help you understand symptoms, learn about dental procedures, and find the right specialist. How can I help you today?\n\n**Please note:** I provide informational guidance only — not medical diagnosis.",
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [urgencyLevel, setUrgencyLevel] = useState('low');
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  async function sendMessage(text?: string) {
    const msg = (text || input).trim();
    if (!msg || isLoading) return;

    setInput('');
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: msg,
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const res = await api.ai.chat({ message: msg, session_id: sessionId });
      const data = res.data.data;
      setSessionId(data.session_id);
      setUrgencyLevel(data.urgency_level ?? 'low');

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.response,
        urgency_level: data.urgency_level,
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch {
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I had trouble processing your request. Please try again.',
        timestamp: new Date().toISOString(),
      }]);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  }

  function formatContent(text: string) {
    return text
      .split('\n')
      .map((line, i) => {
        if (line.startsWith('**') && line.endsWith('**')) {
          return <p key={i} className="font-semibold mt-2">{line.slice(2, -2)}</p>;
        }
        if (line.startsWith('- ') || line.startsWith('• ')) {
          return <li key={i} className="ml-4 list-disc">{line.slice(2)}</li>;
        }
        return line ? <p key={i}>{line}</p> : <br key={i} />;
      });
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 sticky top-16 z-40">
        <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-primary to-secondary rounded-xl flex items-center justify-center">
              <Bot className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-gray-900 flex items-center gap-2">
                NepalDental AI
                <Sparkles className="w-4 h-4 text-primary" />
              </h1>
              <p className="text-xs text-gray-500">Powered by GPT-4 · Informational only</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {urgencyLevel !== 'low' && <UrgencyBadge level={urgencyLevel} />}
            <button
              onClick={() => { setMessages([{id:'welcome',role:'assistant',content:"Hello! I'm NepalDental AI, your dental health assistant. How can I help you today?",timestamp:new Date().toISOString()}]); setSessionId(''); setUrgencyLevel('low'); }}
              className="p-2 text-gray-400 hover:text-primary rounded-lg hover:bg-primary/5 transition-colors"
              title="New conversation"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 max-w-4xl mx-auto w-full px-4 py-6 space-y-6">
        {/* Disclaimer */}
        <div className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-800">
          <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <p>{DISCLAIMER}</p>
        </div>

        <AnimatePresence initial={false}>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role === 'assistant' && (
                <div className="flex-shrink-0 w-8 h-8 bg-gradient-to-br from-primary to-secondary rounded-xl flex items-center justify-center mt-1">
                  <Bot className="w-4 h-4 text-white" />
                </div>
              )}
              <div className={`max-w-[80%] ${msg.role === 'user' ? 'order-first' : ''}`}>
                <div className={`rounded-2xl px-5 py-3.5 text-sm leading-relaxed space-y-1 ${
                  msg.role === 'user'
                    ? 'bg-primary text-white rounded-tr-sm'
                    : 'bg-white text-gray-800 shadow-card rounded-tl-sm'
                }`}>
                  {msg.role === 'assistant' ? formatContent(msg.content) : <p>{msg.content}</p>}
                </div>
                {msg.urgency_level && msg.urgency_level !== 'low' && (
                  <div className="mt-2 flex">
                    <UrgencyBadge level={msg.urgency_level} />
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="flex-shrink-0 w-8 h-8 bg-gray-200 rounded-xl flex items-center justify-center mt-1">
                  <User className="w-4 h-4 text-gray-600" />
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>

        {isLoading && (
          <div className="flex gap-3">
            <div className="flex-shrink-0 w-8 h-8 bg-gradient-to-br from-primary to-secondary rounded-xl flex items-center justify-center">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div className="bg-white rounded-2xl rounded-tl-sm shadow-card px-5 py-4">
              <div className="flex gap-1.5 items-center h-5">
                {[0, 1, 2].map(i => (
                  <div key={i} className="w-2 h-2 bg-primary/40 rounded-full animate-bounce" style={{ animationDelay: `${i * 0.15}s` }} />
                ))}
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggested Prompts */}
      {messages.length === 1 && (
        <div className="max-w-4xl mx-auto w-full px-4 pb-4">
          <p className="text-xs text-gray-500 mb-3 font-medium">Suggested questions:</p>
          <div className="flex flex-wrap gap-2">
            {SUGGESTED_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                onClick={() => sendMessage(prompt)}
                className="text-sm bg-white border border-gray-200 text-gray-700 px-4 py-2 rounded-full hover:border-primary hover:text-primary hover:bg-primary/5 transition-colors shadow-sm"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input Bar */}
      <div className="sticky bottom-0 bg-white/90 backdrop-blur-sm border-t border-gray-200">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <form onSubmit={e => { e.preventDefault(); sendMessage(); }} className="flex gap-3">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Describe your dental concern or ask a question..."
              className="flex-1 px-5 py-3.5 bg-gray-50 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary text-sm placeholder-gray-400"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="flex-shrink-0 bg-primary text-white w-12 h-12 rounded-xl flex items-center justify-center hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors shadow-md shadow-primary/20"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
