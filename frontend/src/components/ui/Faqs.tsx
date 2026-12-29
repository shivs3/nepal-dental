import { ChevronDown } from 'lucide-react';
import JsonLd from '@/components/seo/JsonLd';
import { faqLd } from '@/lib/seo';
import type { Faq } from '@/types/directory';

export default function Faqs({ faqs, heading = 'Common questions' }: { faqs: Faq[]; heading?: string }) {
  if (faqs.length === 0) return null;
  return (
    <section aria-labelledby="faqs">
      <JsonLd data={faqLd(faqs)} />
      <h2 id="faqs" className="section-heading">{heading}</h2>
      <div className="divide-y divide-gray-100 rounded-2xl border border-gray-100 bg-white">
        {faqs.map((faq) => (
          <details key={faq.id} className="group px-5">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 font-medium text-gray-800">
              {faq.question}
              <ChevronDown className="h-4 w-4 flex-none text-primary-700 transition-transform group-open:rotate-180" aria-hidden />
            </summary>
            <p className="whitespace-pre-line pb-5 text-gray-600">{faq.answer}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
