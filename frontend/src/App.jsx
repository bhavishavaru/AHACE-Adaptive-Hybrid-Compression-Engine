import { useMemo, useState } from "react";
import { api } from "./lib/api";
import { Card } from "./components/Card";
import { Button } from "./components/Button";
import { Dropzone } from "./components/Dropzone";
import { Field, Select } from "./components/Field";
import { ResultPanel } from "./components/ResultPanel";
import { RunsTable } from "./components/RunsTable";
import { RunEventsDrawer } from "./components/RunEventsDrawer";
import { VerifyArchive } from "./components/VerifyArchive";
import { Cpu, Sparkles } from "lucide-react";

export default function App() {
  const [file, setFile] = useState(null);
  const [objective, setObjective] = useState("balanced");
  const [output, setOutput] = useState("binary");
  const [gpu, setGpu] = useState(false);
  const [customAlgo, setCustomAlgo] = useState(false);
  const [mustReduce, setMustReduce] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [uploadPct, setUploadPct] = useState(0);
  const [busy, setBusy] = useState(false);

  const [eventsRunId, setEventsRunId] = useState(null);
  const [eventsOpen, setEventsOpen] = useState(false);

  const apiBase = useMemo(() => import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000", []);

  async function compress() {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    setUploadPct(0);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("objective", objective);
      fd.append("output", output);
      fd.append("gpu", gpu);
      fd.append("custom_algo", customAlgo);
      fd.append("must_reduce", mustReduce);

      const res = await api.post("/api/v1/compress", fd, {
        ...(output === "binary" ? { responseType: "blob" } : {}),
        onUploadProgress: (evt) => {
          if (!evt.total) return;
          setUploadPct(Math.round((evt.loaded / evt.total) * 100));
        },
      });

      if (output === "binary") {
        const cd = res.headers?.["content-disposition"] || "";
        const match = /filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i.exec(cd);
        const filename = match?.[1] ? decodeURIComponent(match[1]) : (match?.[2] || "archive.ahac");
        const runId = res.headers?.["x-compression-run-id"] || null;

        const url = window.URL.createObjectURL(res.data);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        // Try to parse metadata from headers if available
        const metaHeader = res.headers?.["x-ahace-metadata"];
        if (metaHeader) {
          try {
            const parsedMeta = JSON.parse(metaHeader);
            setResult({ ...parsedMeta, downloaded: true });
          } catch (e) {
            console.error("Failed to parse x-ahace-metadata:", e);
            setResult({ run_id: runId, codec: "binary", archive_name: filename, downloaded: true });
          }
        } else {
          setResult({ run_id: runId, codec: "binary", archive_name: filename, downloaded: true });
        }
      } else {
        setResult(res.data);
      }
    } catch (e) {
      const payload = e?.response?.data;

      // When output=binary we request a Blob; on errors the backend returns JSON
      // but axios still gives us a Blob. Decode it so we can show the real reason.
      if (payload instanceof Blob) {
        try {
          const text = await payload.text();
          const parsed = JSON.parse(text);
          const msg = parsed?.error || e.message || "Compression failed";
          const suggestion = parsed?.suggestion;
          setError(suggestion ? `${msg} (${suggestion})` : msg);
        } catch {
          setError(e.message || "Compression failed");
        }
      } else {
        const msg = payload?.error || e.message || "Compression failed";
        const suggestion = payload?.suggestion;
        setError(suggestion ? `${msg} (${suggestion})` : msg);
      }
    } finally {
      setBusy(false);
    }
  }

  function openEvents(runId) {
    setEventsRunId(runId);
    setEventsOpen(true);
  }

  return (
    <div className="min-h-screen text-white">
      <div className="mx-auto max-w-6xl px-5 py-10">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-white/5 ring-1 ring-white/10 px-3 py-1 text-xs text-white/70">
              <Sparkles className="h-3.5 w-3.5 text-indigo-200" />
              AHACE • Lossless Blueprint Compression
            </div>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight">Adaptive Hybrid AI Compression Engine</h1>
            <p className="mt-2 text-sm text-white/60">
              Upload any file → engine analyzes → selects codec → stores blueprint + SHA‑256 proof → zero data loss.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-white/50">
            <Cpu className="h-4 w-4" />
            API: <span className="text-white/70">{apiBase}</span>
          </div>
        </div>

        <div className="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title="Compression Engine" subtitle="Configure adaptive and advanced models" className="glass-panel animate-[float_6s_ease-in-out_infinite]">
            <div className="space-y-4">
              <Dropzone file={file} onPick={setFile} />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Field label="Objective" hint="speed / ratio / balanced">
                  <Select value={objective} onChange={(e) => setObjective(e.target.value)}>
                    <option value="balanced">balanced</option>
                    <option value="speed">speed</option>
                    <option value="ratio">ratio</option>
                  </Select>
                </Field>
                <Field label="Output Format" hint="binary (.ahac) / json (metadata + base64) / base64 (+33%)">
                  <Select value={output} onChange={(e) => setOutput(e.target.value)}>
                    <option value="binary">binary (.ahac download) (recommended)</option>
                    <option value="json">json (metadata + base64)</option>
                    <option value="base64">base64 (text, +33%)</option>
                  </Select>
                </Field>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <label className="flex items-center gap-2 cursor-pointer text-sm text-white/80 hover:text-white transition">
                  <input type="checkbox" checked={gpu} onChange={e => setGpu(e.target.checked)} className="form-checkbox text-indigo-500 rounded ring-white/20 bg-black/40" />
                  Enable GPU Acceleration (Cores)
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-sm text-white/80 hover:text-white transition">
                  <input type="checkbox" checked={customAlgo} onChange={e => setCustomAlgo(e.target.checked)} className="form-checkbox text-indigo-500 rounded ring-white/20 bg-black/40" />
                  Custom RLE Algorithm
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-sm text-white/80 hover:text-white transition md:col-span-2">
                  <input type="checkbox" checked={mustReduce} onChange={e => setMustReduce(e.target.checked)} className="form-checkbox text-indigo-500 rounded ring-white/20 bg-black/40" />
                  Require smaller output (fails if incompressible)
                </label>
              </div>

              <div className="flex gap-3">
                <Button className="flex-1 glow-button bg-indigo-600 hover:bg-indigo-500" disabled={!file || busy} onClick={compress}>
                  {busy ? "Compressing…" : "Compress"}
                </Button>
                <Button
                  variant="secondary"
                  disabled={busy}
                  onClick={() => {
                    setFile(null);
                    setResult(null);
                    setError("");
                    setUploadPct(0);
                  }}
                >
                  Reset
                </Button>
              </div>

              {busy && uploadPct > 0 && (
                <div className="rounded-xl bg-black/25 ring-1 ring-white/10 p-3">
                  <div className="flex items-center justify-between text-xs text-white/60">
                    <span>Uploading</span>
                    <span>{uploadPct}%</span>
                  </div>
                  <div className="mt-2 h-2 rounded-full bg-white/10 overflow-hidden">
                    <div className="h-full bg-indigo-400/80" style={{ width: `${uploadPct}%` }} />
                  </div>
                </div>
              )}

              {error && (
                <div className="rounded-2xl bg-red-500/10 ring-1 ring-red-500/20 p-4 text-sm text-red-200">
                  {error}
                </div>
              )}

              <ResultPanel result={result} />
            </div>
          </Card>

          <Card title="Verify Archive" subtitle="Upload a .ahac or .amax file to prove zero-loss decompression" className="glass-panel">
            <VerifyArchive />
          </Card>
        </div>

        <div className="mt-6">
          <Card title="Runs Benchmarks" subtitle="Performance dashboard and history" className="glass-panel">
            <RunsTable onOpenEvents={openEvents} />
          </Card>
        </div>
      </div>

      <RunEventsDrawer
        open={eventsOpen}
        runId={eventsRunId}
        onClose={() => setEventsOpen(false)}
      />
    </div>
  );
}
