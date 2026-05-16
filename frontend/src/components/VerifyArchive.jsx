// import { useState } from "react";
// import { api } from "../lib/api";
// import { Button } from "./Button";
// import { Dropzone } from "./Dropzone";
// import { CheckCircle2, ShieldAlert } from "lucide-react";
// import { KeyValue } from "./KeyValue";
// import { formatMs } from "../lib/format";

// export function VerifyArchive() {
//   const [file, setFile] = useState(null);
//   const [result, setResult] = useState(null);
//   const [loading, setLoading] = useState(false);
//   const [error, setError] = useState("");

//   async function verify() {
//     if (!file) return;
//     setLoading(true);
//     setError("");
//     setResult(null);
//     try {
//       const fd = new FormData();
//       fd.append("file", file);
//       const res = await api.post("/api/v1/decompress", fd);
//       setResult(res.data);
//     } catch (e) {
//       setError(e?.response?.data?.error || e.message || "Verify failed");
//     } finally {
//       setLoading(false);
//     }
//   }

//   return (
//     <div className="space-y-4">
//       <Dropzone file={file} onPick={setFile} accept=".ahac" />
//       <div className="flex gap-3">
//         <Button className="flex-1" variant="secondary" disabled={!file || loading} onClick={verify}>
//           {loading ? "Verifying…" : "Verify Lossless"}
//         </Button>
//         <Button variant="ghost" onClick={() => { setFile(null); setResult(null); setError(""); }}>
//           Clear
//         </Button>
//       </div>

//       {error && (
//         <div className="rounded-2xl bg-red-500/10 ring-1 ring-red-500/20 p-4 text-sm text-red-200 flex items-start gap-2">
//           <ShieldAlert className="h-4 w-4 mt-0.5" />
//           <div>{error}</div>
//         </div>
//       )}

//       {result && (
//         <div className="space-y-3">
//           <div className="flex items-center gap-2 text-sm text-emerald-200">
//             <CheckCircle2 className="h-4 w-4" />
//             Verified: archive decompresses losslessly
//           </div>
//           <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
//             <KeyValue k="Filename" v={result.filename} />
//             <KeyValue k="Codec" v={result.codec} />
//             <KeyValue k="SHA-256" v={result.sha256} />
//             <KeyValue k="Decompress Time" v={formatMs(result.decomp_ms)} />
//           </div>
//         </div>
//       )}
//     </div>
//   );
// }
import { useState } from "react";
import { api } from "../lib/api";
import { Button } from "./Button";
import { Dropzone } from "./Dropzone";
import { CheckCircle2, ShieldAlert } from "lucide-react";

export function VerifyArchive() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function extractErrorMessage(e) {
    const resp = e?.response;
    if (!resp) return e?.message || "Decompression failed";

    const data = resp.data;
    if (data && typeof data === "object" && !(data instanceof Blob)) {
      return data?.error || e?.message || "Decompression failed";
    }

    if (data instanceof Blob) {
      try {
        const text = await data.text();
        if (!text) return "Decompression failed";
        try {
          const parsed = JSON.parse(text);
          return parsed?.error || text;
        } catch {
          return text;
        }
      } catch {
        return "Decompression failed";
      }
    }

    return "Decompression failed";
  }

  async function verify() {
    if (!file) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const fd = new FormData();
      fd.append("file", file);

      // IMPORTANT: responseType blob for file download
      const response = await api.post(
        "/api/v1/decompress-download",
        fd,
        { responseType: "blob" }
      );

      // Create download link
      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);

      const a = document.createElement("a");
      a.href = url;

      // Get filename from backend header
      const contentDisposition = response.headers["content-disposition"] || "";
      const match = /filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i.exec(contentDisposition);
      let filename = match?.[1] ? decodeURIComponent(match[1]) : (match?.[2] || "decoded_file");

      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();

      window.URL.revokeObjectURL(url);

      // Show success message
      setResult({ success: true });

    } catch (e) {
      setError(await extractErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-4">
      <Dropzone file={file} onPick={setFile} accept=".ahac,.amax" />

      <div className="flex gap-3">
        <Button
          className="flex-1"
          variant="secondary"
          disabled={!file || loading}
          onClick={verify}
        >
          {loading ? "Decoding…" : "Verify & Download Original"}
        </Button>

        <Button
          variant="ghost"
          onClick={() => {
            setFile(null);
            setResult(null);
            setError("");
          }}
        >
          Clear
        </Button>
      </div>

      {error && (
        <div className="rounded-2xl bg-red-500/10 ring-1 ring-red-500/20 p-4 text-sm text-red-200 flex items-start gap-2">
          <ShieldAlert className="h-4 w-4 mt-0.5" />
          <div>{error}</div>
        </div>
      )}

      {result?.success && (
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-sm text-emerald-200">
            <CheckCircle2 className="h-4 w-4" />
            Original file successfully decoded and downloaded
          </div>
        </div>
      )}
    </div>
  );
}
