import { CheckCircle2, Download, Timer, Zap } from "lucide-react";
import { Button } from "./Button";
import { KeyValue } from "./KeyValue";
import { formatBytes, formatMs, safeText } from "../lib/format";

function base64ToBlob(b64, contentType = "application/octet-stream") {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
  return new Blob([bytes], { type: contentType });
}

export function ResultPanel({ result }) {
  if (!result) return null;

  const sha256 = result?.lossless_proof?.sha256;
  const origSize = result?.lossless_proof?.orig_size;
  const entropy = result?.features?.entropy;
  const archiveName = result?.archive_name || (sha256 ? `${sha256}.ahac` : "archive.ahac");
  const archiveSize = result?.archive_size_bytes ?? null;

  const chunkCount = result?.chunk_count;
  const isStreaming = result?.streaming;
  const isGpu = result?.gpu_accelerated;

  const ratioNum = result?.ratio !== undefined && result?.ratio !== null ? Number(result.ratio) : null;
  const isReduced = ratioNum !== null && Number.isFinite(ratioNum) && ratioNum < 1.0;
  const isNoGain = ratioNum !== null && Number.isFinite(ratioNum) && ratioNum >= 1.0;
  const savedPct = isReduced ? (1 - ratioNum) * 100 : 0;
  const savedBytes =
    origSize !== undefined &&
    origSize !== null &&
    archiveSize !== null &&
    Number.isFinite(Number(origSize)) &&
    Number.isFinite(Number(archiveSize))
      ? Math.max(0, Number(origSize) - Number(archiveSize))
      : null;

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-1">
        <div className="flex items-center gap-2 text-sm text-emerald-200">
          <CheckCircle2 className="h-4 w-4" />
          {result?.downloaded ? "Archive downloaded (.ahac)" : "Lossless archive created"}
        </div>
        {isNoGain && (
          <div className="text-xs text-amber-200 pl-6">
            No size reduction possible (file is likely already compressed/high‑entropy). Output stored as raw bytes to avoid expansion.
          </div>
        )}
        {result?.status_message && (
          <div className="text-xs text-indigo-200 opacity-80 pl-6 italic">
            {result.status_message}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        <KeyValue k="Run ID" v={safeText(result.run_id)} />
        <KeyValue k="Mode" v={safeText(result.mode || "advanced")} />
        <KeyValue
          k="Codec"
          v={
            <span className="inline-flex items-center gap-2 px-2 py-0.5 rounded-md bg-indigo-500/20 text-indigo-300 font-medium">
              <Zap className="h-3.5 w-3.5" />
              {safeText(result.codec)}
            </span>
          }
        />
        <KeyValue k="Compression Time" v={<span className="inline-flex items-center gap-2 text-yellow-300"><Timer className="h-3.5 w-3.5" />{formatMs(result.comp_ms)}</span>} />
        <KeyValue
          k="Ratio"
          v={
            ratioNum !== null && Number.isFinite(ratioNum) ? (
              <div className="flex items-baseline gap-2">
                <span className="text-cyan-300 font-mono">{ratioNum.toFixed(4)}</span>
                {isReduced && <span className="text-emerald-300 text-xs">(-{savedPct.toFixed(1)}%)</span>}
                {isNoGain && <span className="text-amber-300 text-xs">(0% saved)</span>}
              </div>
            ) : (
              "-"
            )
          }
        />
        <KeyValue k="Original Size" v={origSize !== undefined ? formatBytes(origSize) : "-"} />
        <KeyValue k="Archive Size" v={archiveSize !== null && archiveSize !== undefined ? formatBytes(archiveSize) : "-"} />
        <KeyValue
          k="Reduced"
          v={
            savedBytes !== null ? (
              <div className="flex items-baseline gap-2 justify-end">
                <span className="text-emerald-300 font-mono">-{formatBytes(savedBytes)}</span>
                {isReduced && <span className="text-emerald-300 text-xs">(-{savedPct.toFixed(1)}%)</span>}
                {isNoGain && <span className="text-amber-300 text-xs">(0%)</span>}
              </div>
            ) : (
              "-"
            )
          }
        />
        <KeyValue k="Entropy" v={entropy !== undefined && entropy !== null ? <span className="font-mono">{Number(entropy).toFixed(3)}</span> : "-"} />
        <KeyValue k="Parallel Chunks" v={chunkCount ? `${chunkCount} chunks` : "Single thread"} />
        <KeyValue k="GPU Accelerated" v={isGpu ? <span className="text-emerald-400 font-bold">YES</span> : "CPU"} />
        <KeyValue k="Engine Status" v={isStreaming ? "Streaming + Parallel" : "Linear block"} />
      </div>

      <div className="pt-2">
        {result.download_url && (
          <Button
            className="w-full"
            onClick={() => window.open((import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000") + result.download_url, "_blank")}
          >
            <Download className="h-4 w-4" />
            Download .ahac Archive
          </Button>
        )}

        {result.run_id && (
          <Button
            variant="secondary"
            className="w-full"
            onClick={() =>
              window.open(
                (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000") +
                `/api/v1/decompress-download/${result.run_id}`,
                "_blank",
              )
            }
          >
            <Download className="h-4 w-4" />
            Download Original File
          </Button>
        )}

        {result.archive_b64 && (
          <>
            <Button
              className="w-full"
              onClick={() => {
                const jsonStr = "data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify(result, null, 2));
                const a = document.createElement("a");
                a.href = jsonStr;
                a.download = archiveName + ".json";
                document.body.appendChild(a);
                a.click();
                a.remove();
              }}
            >
              <Download className="h-4 w-4" />
              Download JSON Archive (.ahac.json)
            </Button>

            <Button
              className="w-full"
              onClick={() => {
                const blob = base64ToBlob(result.archive_b64);
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = archiveName;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
              }}
            >
              <Download className="h-4 w-4" />
              Download .ahac (from Base64)
            </Button>
          </>
        )}

      </div>
    </div>
  );
}
