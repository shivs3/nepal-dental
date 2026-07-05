'use client';

import { motion } from 'framer-motion';
import Link from 'next/link';
import { MessageCircle, Sparkles, ArrowRight, Bot } from 'lucide-react';

const CHAT_PREVIEW = [
  {
    role: 'user' as const,
    text: 'I have severe tooth pain on the right side. What should I do?',
  },
  {
    role: 'assistant' as const,
    text: 'I\'m sorry to hear you\'re in pain! Severe tooth pain often indicates a cavity, cracked tooth, or infection. I recommend:\n\n• See a dentist within 24 hours\n• Take over-the-counter pain relief (ibuprofen works well)\n• Avoid very hot/cold foods temporarily\n\nShall I find the nearest available emergency dentist for you?',
  },
  {
    role: 'user' as const,
    text: 'Yes, please! Near Baneshwor, Kathmandu.',
  },
];

export default function AIAssistantCTA() {
  return (
    <section className="py-16 lg:py-24 bg-white overflow-hidden">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="relative rounded-3xl bg-gradient-to-br from-primary-500 via-primary-600 to-cyan-600 overflow-hidden shadow-[0_20px_80px_rgba(16,185,129,0.3)]">
          {/* Background decoration */}
          <div className="absolute inset-0 overflow-hidden pointer-events-none">
            <div className="absolute -top-20 -right-20 w-72 h-72 bg-white/10 rounded-full blur-3xl" />
            <div className="absolute -bottom-20 -left-20 w-64 h-64 bg-cyan-400/20 rounded-full blur-3xl" />
            <div className="absolute top-1/2 left-1/3 w-48 h-48 bg-white/5 rounded-full blur-2xl" />
            {/* Grid */}
            <svg className="absolute inset-0 w-full h-full opacity-[0.05]" xmlns="http://www.w3.org/2000/svg">
              <defs>
                <pattern id="ai-grid" width="32" height="32" patternUnits="userSpaceOnUse">
                  <path d="M 32 0 L 0 0 0 32" fill="none" stroke="white" strokeWidth="0.5" />
                </pattern>
              </defs>
              <rect width="100%" height="100%" fill="url(#ai-grid)" />
            </svg>
          </div>

          <div className="relative grid grid-cols-1 lg:grid-cols-2 gap-8 p-8 lg:p-12">
            {/* Left: Content */}
            <div className="flex flex-col justify-center">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5 }}
              >
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-white/20 text-white rounded-full text-sm font-semibold mb-6 backdrop-blur-sm border border-white/20">
                  <Sparkles className="w-4 h-4" />
                  Powered by Advanced AI
                </div>

                <h2 className="text-3xl md:text-4xl font-extrabold text-white mb-4 leading-tight">
                  Ask Our AI Dental
                  <br />
                  <span className="text-primary-100">Assistant</span> — Free
                </h2>

                <p className="text-primary-100 text-lg leading-relaxed mb-8">
                  Get instant answers about dental symptoms, treatments, and costs.
                  Our AI guides you to the right dentist based on your needs and location.
                </p>

                <div className="space-y-3 mb-8">
                  {[
                    'Describe your symptoms in plain Nepali or English',
                    'Get personalized clinic recommendations',
                    'Compare treatment options & costs',
                    'Book your appointment directly from the chat',
                  ].map((feat, i) => (
                    <div key={i} className="flex items-center gap-3 text-primary-100">
                      <div className="w-5 h-5 rounded-full bg-white/20 flex items-center justify-center flex-shrink-0">
                        <span className="text-white text-xs font-bold">✓</span>
                      </div>
                      <span className="text-sm">{feat}</span>
                    </div>
                  ))}
                </div>

                <div className="flex flex-col sm:flex-row gap-3">
                  <Link
                    href="/ai-assistant"
                    className="flex items-center justify-center gap-2 px-6 py-3.5 bg-white text-primary-700 font-bold rounded-xl hover:bg-primary-50 transition-all duration-200 shadow-lg hover:shadow-xl hover:-translate-y-0.5"
                  >
                    <MessageCircle className="w-5 h-5" />
                    Start Free Chat
                  </Link>
                  <Link
                    href="/ai-assistant"
                    className="flex items-center justify-center gap-2 px-6 py-3.5 bg-white/10 text-white font-semibold rounded-xl border border-white/30 hover:bg-white/20 transition-all duration-200 backdrop-blur-sm"
                  >
                    Learn More <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>

                <p className="text-primary-200 text-xs mt-4">
                  * AI responses are for informational purposes only. Always consult a qualified dentist for diagnosis and treatment.
                </p>
              </motion.div>
            </div>

            {/* Right: Chat Preview */}
            <motion.div
              initial={{ opacity: 0, x: 30 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6, delay: 0.2 }}
              className="flex items-center justify-center"
            >
              <div className="w-full max-w-md bg-white/10 backdrop-blur-md rounded-2xl border border-white/20 overflow-hidden shadow-2xl">
                {/* Chat header */}
                <div className="flex items-center gap-3 px-4 py-3 bg-white/10 border-b border-white/10">
                  <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
                    <Bot className="w-4 h-4 text-white" />
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-white">NepalDental AI</div>
                    <div className="flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
                      <span className="text-xs text-primary-100">Online · Always Available</span>
                    </div>
                  </div>
                </div>

                {/* Chat messages */}
                <div className="p-4 space-y-3 max-h-64 overflow-y-auto scrollbar-hide">
                  {CHAT_PREVIEW.map((msg, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={{ once: true }}
                      transition={{ delay: 0.4 + i * 0.2 }}
                      className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      {msg.role === 'assistant' && (
                        <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center mr-2 flex-shrink-0 mt-1">
                          <Bot className="w-3 h-3 text-white" />
                        </div>
                      )}
                      <div
                        className={`max-w-[85%] px-3 py-2 rounded-2xl text-xs leading-relaxed ${
                          msg.role === 'user'
                            ? 'bg-white text-gray-800 rounded-br-sm'
                            : 'bg-white/15 text-white rounded-bl-sm backdrop-blur-sm'
                        }`}
                      >
                        {msg.text.split('\n').map((line, j) => (
                          <span key={j}>
                            {line}
                            {j < msg.text.split('\n').length - 1 && <br />}
                          </span>
                        ))}
                      </div>
                    </motion.div>
                  ))}

                  {/* Typing indicator */}
                  <div className="flex justify-start">
                    <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center mr-2 flex-shrink-0">
                      <Bot className="w-3 h-3 text-white" />
                    </div>
                    <div className="bg-white/15 backdrop-blur-sm px-4 py-2.5 rounded-2xl rounded-bl-sm">
                      <div className="flex gap-1">
                        {[0, 0.2, 0.4].map((delay, i) => (
                          <motion.div
                            key={i}
                            className="w-1.5 h-1.5 bg-white/60 rounded-full"
                            animate={{ y: [0, -4, 0] }}
                            transition={{ duration: 0.6, repeat: Infinity, delay }}
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Input preview */}
                <div className="px-4 pb-4">
                  <div className="flex items-center gap-2 bg-white/10 border border-white/20 rounded-xl px-3 py-2.5">
                    <span className="text-xs text-primary-100 flex-1">Ask about your dental concern...</span>
                    <div className="w-7 h-7 bg-white rounded-lg flex items-center justify-center flex-shrink-0">
                      <ArrowRight className="w-3 h-3 text-primary-600" />
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </div>
    </section>
  );
}
