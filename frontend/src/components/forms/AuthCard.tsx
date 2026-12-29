export default function AuthCard({ title, text, children }: { title: string; text?: string; children: React.ReactNode }) {
  return (
    <div className="container-page">
      <div className="mx-auto max-w-lg py-6">
        <h1 className="text-3xl font-bold">{title}</h1>
        {text && <p className="mt-2 text-gray-700">{text}</p>}
        <div className="card mt-6 p-6 md:p-8">{children}</div>
      </div>
    </div>
  );
}
