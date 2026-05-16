import { useMemo } from "react";
import { UploadCloud } from "lucide-react";

export function Dropzone({ file, onPick, accept }) {
  const label = useMemo(() => {
    if (!file) return "Drop a file here, or click to choose";
    return file.name;
  }, [file]);

  return (
    <div className="relative">
      <input
        className="absolute inset-0 z-10 cursor-pointer opacity-0"
        type="file"
        accept={accept}
        onChange={(e) => onPick(e.target.files?.[0] || null)}
      />
      <div className="rounded-2xl border border-dashed border-white/15 bg-black/20 p-6 transition hover:bg-black/30">
        <div className="flex items-center gap-4">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-indigo-500/15 ring-1 ring-indigo-400/20">
            <UploadCloud className="h-5 w-5 text-indigo-200" />
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-medium text-white">{label}</div>
            <div className="mt-1 text-xs text-white/50">Lossless compression with blueprint + SHA256 proof</div>
          </div>
        </div>
      </div>
    </div>
  );
}

