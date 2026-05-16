import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { Button } from "./Button";
import { formatBytes, formatMs, safeText } from "../lib/format";
import { Download, RefreshCcw, ScrollText } from "lucide-react";

export function RunsTable({ onOpenEvents }) {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/api/v1/runs");
      setRuns(res.data.runs || []);
    } catch (e) {
      setError(e?.response?.data?.error || e.message || "Failed to load runs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <div className="text-sm text-white/60">{runs.length} runs</div>
        <Button variant="secondary" onClick={load}>
          <RefreshCcw className="h-4 w-4" />
          Refresh
        </Button>
      </div>

      {loading && <div className="text-sm text-white/60">Loading…</div>}
      {error && <div className="text-sm text-red-300">{error}</div>}

      <div className="overflow-auto rounded-2xl ring-1 ring-white/10">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-white/5 text-white/60">
            <tr>
              <th className="px-4 py-3 font-medium">Run</th>
              <th className="px-4 py-3 font-medium">File</th>
              <th className="px-4 py-3 font-medium">Codec</th>
              <th className="px-4 py-3 font-medium">Ratio</th>
              <th className="px-4 py-3 font-medium">Time</th>
              <th className="px-4 py-3 font-medium">Size</th>
              <th className="px-4 py-3 font-medium"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/10 bg-black/10">
            {runs.map((r) => (
              <tr key={r.id} className="hover:bg-white/5">
                <td className="px-4 py-3 text-white/80">#{r.id}</td>
                <td className="px-4 py-3 text-white/80 max-w-[320px] truncate">{safeText(r.filename)}</td>
                <td className="px-4 py-3 text-white/80">{safeText(r.codec)}</td>
                <td className="px-4 py-3 text-white/80">{r.ratio !== null && r.ratio !== undefined ? Number(r.ratio).toFixed(4) : "-"}</td>
                <td className="px-4 py-3 text-white/80">{formatMs(r.comp_ms)}</td>
                <td className="px-4 py-3 text-white/80">{formatBytes(r.size_bytes)}</td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex items-center gap-2">
                    <Button
                      variant="ghost"
                      className="px-3"
                      onClick={() => window.open(`${api.defaults.baseURL}/api/v1/download/${r.id}`, "_blank")}
                    >
                      <Download className="h-4 w-4" />
                      Download
                    </Button>
                    <Button variant="ghost" className="px-3" onClick={() => onOpenEvents(r.id)}>
                      <ScrollText className="h-4 w-4" />
                      Events
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
            {runs.length === 0 && !loading && !error && (
              <tr>
                <td className="px-4 py-6 text-white/60" colSpan={7}>
                  No runs yet. Compress a file to see history.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
