import type { Metadata } from 'next';
import Link from 'next/link';
import Chat from '@/components/forms/Chat';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';

export const generateMetadata = async (): Promise<Metadata> => pageMeta({
  title: 'Dental Question Assistant', path: '/ai-assistant',
  description: 'Ask a general question about teeth, gums or treatments. An AI answers. It cannot examine or diagnose you.',
});

export default function AssistantPage() {
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Ask a question', href: '/ai-assistant' }]} />
      <div className="mx-auto max-w-3xl">
        <h1 className="text-3xl font-bold">Ask a dental question</h1>
        <p className="mb-6 mt-3 text-gray-700">
          An AI writes the answers, and it can be wrong. It cannot examine you or replace a dentist. Your question goes to an outside AI service, so leave out names and contact details.
          For severe pain, swelling or bleeding, see <Link className="text-link" href="/emergency">dental emergency</Link>.
        </p>
        <Chat />
      </div>
    </div>
  );
}
