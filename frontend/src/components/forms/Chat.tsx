'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { Loader2, Send } from 'lucide-react';
import { aiAPI, errorMessage } from '@/lib/api';
import { label } from '@/lib/format';

interface Answer { response: string; urgency_level?: string; recommended_specializations?: string[]; disclaimer?: string; is_ai?: boolean }
type Line = { from: 'you'; text: string } | { from: 'assistant'; answer: Answer };

const IDEAS = ['My gums bleed when I brush', 'What happens in a root canal?', 'How do I care for a child’s first teeth?'];

export default function Chat() {
  const [lines, setLines] = useState<Line[]>([]);
  const [text, setText] = useState('');
  const [session, setSession] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { if (lines.length) end.current?.scrollIntoView({ block: 'nearest' }); }, [lines]);

  const send = async (message: string) => {
    if (!message.trim() || busy) return;
    setBusy(true); setProblem(''); setText('');
    setLines((old) => [...old, { from: 'you', text: message.trim() }]);
    try {
      const { data } = await aiAPI.chat({ message: message.trim(), session_id: session });
      setSession(data.data.session_id);
      setLines((old) => [...old, { from: 'assistant', answer: data.data }]);
    } catch (error) {
      setProblem(errorMessage(error, 'The assistant is not available right now.'));
      setText(message);
    }
    setBusy(false);
  };

  return (
    <div className="card p-5 md:p-6">
      <div className="space-y-4" aria-live="polite">
        {lines.length === 0 && (
          <div className="flex flex-wrap gap-2">{IDEAS.map((idea) => <button key={idea} type="button" className="chip" onClick={() => send(idea)}>{idea}</button>)}</div>
        )}
        {lines.map((line, index) => line.from === 'you'
          ? <p key={index} className="ml-auto w-fit max-w-[85%] whitespace-pre-wrap rounded-2xl bg-primary-800 px-4 py-3 text-white">{line.text}</p>
          : (
            <div key={index} className="max-w-[90%] space-y-3">
              {['high', 'emergency'].includes(line.answer.urgency_level ?? '') && (
                <p className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800"><strong>This may need urgent care.</strong> <Link href="/emergency" className="underline">See what to do now</Link> or call <a href="tel:102" className="underline">102</a>.</p>
              )}
              <p className="whitespace-pre-wrap rounded-2xl bg-gray-50 px-4 py-3 text-gray-800">{line.answer.response}</p>
              {Boolean(line.answer.recommended_specializations?.length) && <p className="text-sm text-gray-600">Kind of dentist to ask for: {line.answer.recommended_specializations!.map(label).join(', ')}. <Link className="text-link" href="/clinics">Find a clinic</Link></p>}
              {line.answer.is_ai === false && <p className="text-sm text-gray-600">This is a fixed reply. The AI service is not available right now.</p>}
              {line.answer.disclaimer && <p className="text-xs text-gray-600">{line.answer.disclaimer}</p>}
            </div>
          ))}
        {busy && <p className="flex items-center gap-2 text-sm text-gray-600"><Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Writing an answer</p>}
        <div ref={end} />
      </div>
      {problem && <p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{problem}</p>}
      <form className="mt-5 flex gap-3" onSubmit={(event) => { event.preventDefault(); send(text); }}>
        <input className="input-field" aria-label="Your question" placeholder="Ask about teeth or gums" maxLength={1000} value={text} onChange={(event) => setText(event.target.value)} />
        <button className="btn-primary !px-5" disabled={busy || !text.trim()} aria-label="Send"><Send className="h-5 w-5" /></button>
      </form>
    </div>
  );
}
