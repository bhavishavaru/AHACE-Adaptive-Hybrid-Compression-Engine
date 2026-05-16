import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { api } from "../lib/api";
import { Button } from "./Button";
import { safeText } from "../lib/format";

export function RunEventsDrawer({ runId, open, onClose }) {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open || !runId) return;
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError("");
      try {
        const res = await api.get(`/api/v1/runs/${runId}/events`);
        if (!cancelled) setEvents(res.data.events || []);
      } catch (e) {
        if (!cancelled) setError(e?.response?.data?.error || e.message || "Failed to load events");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [open, runId]);

  return (
    <div className={`fixed inset-0 z-50 ${open ? "" : "pointer-events-none"}`}>
      <div
        className={`absolute inset-0 bg-black/60 transition ${open ? "opacity-100" : "opacity-0"}`}
        onClick={onClose}
      />
      <div
        className={`absolute right-0 top-0 h-full w-full max-w-md bg-[#060816] ring-1 ring-white/10 transition ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
          <div>
            <div className="text-sm font-semibold text-white">Run #{runId}</div>
            <div className="text-xs text-white/50">Procedure timeline</div>
          </div>
          <Button variant="ghost" className="px-2" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="p-5 space-y-3 overflow-auto h-[calc(100%-64px)]">
          {loading && <div className="text-sm text-white/60">Loading…</div>}
          {error && <div className="text-sm text-red-300">{error}</div>}
          {!loading && !error && events.length === 0 && (
            <div className="text-sm text-white/60">No events found.</div>
          )}

          {events.map((ev) => (
            <div key={ev.id} className="rounded-2xl bg-white/5 ring-1 ring-white/10 p-4">
              <div className="flex items-center justify-between gap-4">
                <div className="text-xs font-semibold text-indigo-200">{safeText(ev.step)}</div>
                <div className="text-[11px] text-white/40">{safeText(ev.at_ts)}</div>
              </div>
              <div className="mt-2 text-sm text-white/80">{safeText(ev.message)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

