import { day } from '@/lib/format';
import type { MedicalReview, Reference } from '@/types/directory';

/** Says plainly whether a dentist has checked the page. */
export function ReviewStatus({ review, updated }: { review: MedicalReview | null; updated: string }) {
  return (
    <p className="text-sm text-gray-600">
      {review ? <>Checked by {review.name}, {day(review.date)}</> : 'Not yet checked by a dentist'} · Updated {day(updated)}
    </p>
  );
}

export function EducationNote() {
  return (
    <p className="rounded-xl border border-gray-200 bg-white p-4 text-sm text-gray-700">
      This page is general information, not advice about your own teeth. Only a dentist who examines you can tell you what you need.
    </p>
  );
}

export default function Sources({ references }: { references: Reference[] }) {
  if (references.length === 0) return null;
  return (
    <section>
      <h2 className="text-xl font-bold">Sources</h2>
      <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-gray-700">
        {references.map((item) => (
          <li key={item.url}><a href={item.url} target="_blank" rel="noopener noreferrer" className="text-link">{item.title}</a>{item.publisher && `, ${item.publisher}`}</li>
        ))}
      </ul>
    </section>
  );
}
