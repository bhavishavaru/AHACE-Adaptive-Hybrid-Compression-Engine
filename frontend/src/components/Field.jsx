export function Field({ label, hint, children }) {
  return (
    <label className="block">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm font-medium text-white/80">{label}</span>
        {hint && <span className="text-xs text-white/40">{hint}</span>}
      </div>
      <div className="mt-2">{children}</div>
    </label>
  );
}

export function Select({ className = "", ...props }) {
  return (
    <select
      className={`w-full rounded-xl bg-black/30 text-white ring-1 ring-white/10 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400/60 ${className}`}
      {...props}
    />
  );
}

