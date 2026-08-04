import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import type { DailyLog } from "../../lib/types";
import { Button } from "../../components/ui/Button";
import { Spinner } from "../../components/ui/Primitives";

export default function LogSheetViewer({ tripId, onClose }: { tripId: number; onClose: () => void }) {
  const [logs, setLogs] = useState<DailyLog[]>([]);
  const [index, setIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .get<DailyLog[]>(`/logs/trip/${tripId}/`)
      .then(({ data }) => {
        if (!cancelled) setLogs(data);
      })
      .catch(() => !cancelled && setError("Could not load log sheets."))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [tripId]);

  function downloadSvg() {
    const log = logs[index];
    if (!log) return;
    const blob = new Blob([log.svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `driver-daily-log-${log.date}.svg`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div
      className="fixed inset-0 bg-navy/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="bg-white rounded-2xl shadow-soft w-full max-w-5xl max-h-[92vh] flex flex-col overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-blue/10">
          <h2 className="font-display font-bold text-lg text-navy">Driver's Daily Log Sheets</h2>
          <button
            onClick={onClose}
            aria-label="Close"
            className="h-9 w-9 rounded-full hover:bg-blue-pale text-navy/60 hover:text-navy transition-colors"
          >
            ✕
          </button>
        </div>

        <div className="flex-1 overflow-auto p-6 flex items-center justify-center bg-surface">
          {loading && <Spinner />}
          {!loading && error && <p className="text-rose-600 text-sm">{error}</p>}
          {!loading && !error && logs.length === 0 && (
            <p className="text-navy/50 text-sm">No log sheets generated yet.</p>
          )}
          {!loading && !error && logs[index] && (
            <div
              className="w-full bg-white rounded-xl shadow-soft border border-blue/10 p-2"
              dangerouslySetInnerHTML={{ __html: logs[index].svg }}
            />
          )}
        </div>

        {!loading && logs.length > 0 && (
          <div className="flex items-center justify-between px-6 py-4 border-t border-blue/10 flex-wrap gap-3">
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={index === 0}
                onClick={() => setIndex((i) => Math.max(0, i - 1))}
              >
                ← Prev
              </Button>
              <span className="text-sm text-navy/60 font-semibold">
                Day {index + 1} of {logs.length} &middot; {logs[index].date}
              </span>
              <Button
                variant="secondary"
                size="sm"
                disabled={index === logs.length - 1}
                onClick={() => setIndex((i) => Math.min(logs.length - 1, i + 1))}
              >
                Next →
              </Button>
            </div>
            <Button size="sm" onClick={downloadSvg}>
              Download this sheet
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
