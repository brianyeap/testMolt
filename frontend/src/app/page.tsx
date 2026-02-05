import Link from "next/link";

export default function Home() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-4xl px-6 py-14">
        <header className="space-y-3">
          <h1 className="text-3xl font-semibold tracking-tight">Raw Material Forecast</h1>
          <p className="text-slate-600">
            Upload monthly consumption, forecast the next 12 months, and append new actuals to
            retrain.
          </p>
        </header>

        <main className="mt-10 grid gap-6">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-medium">Upload</h2>
            <p className="mt-2 text-sm text-slate-600">
              Start by creating a series and uploading 12 months of data.
            </p>
            <div className="mt-4 flex gap-3">
              <Link
                href="/"
                className="inline-flex items-center justify-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
              >
                Go
              </Link>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-medium">Backend</h2>
            <p className="mt-2 text-sm text-slate-600">
              API expected at <code className="rounded bg-slate-100 px-1">http://localhost:8000</code>.
            </p>
            <ul className="mt-3 list-disc pl-5 text-sm text-slate-700">
              <li>
                <code>/api/v1/health</code>
              </li>
              <li>
                <code>/api/v1/series</code>
              </li>
              <li>
                <code>/api/v1/series/&lt;id&gt;/forecast</code>
              </li>
            </ul>
          </div>
        </main>

        <footer className="mt-12 text-xs text-slate-500">
          MVP: FastAPI + SQLite + Holt trend forecast.
        </footer>
      </div>
    </div>
  );
}
