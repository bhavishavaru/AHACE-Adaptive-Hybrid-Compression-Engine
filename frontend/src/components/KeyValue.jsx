export function KeyValue({ k, v }) {
  return (
    <div className="flex items-start justify-between gap-4 rounded-xl bg-black/25 ring-1 ring-white/10 px-3 py-2">
      <div className="text-xs text-white/55">{k}</div>
      <div className="text-xs text-white text-right break-all">{v}</div>
    </div>
  );
}

