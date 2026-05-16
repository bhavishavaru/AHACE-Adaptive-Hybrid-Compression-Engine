export function Card({ title, subtitle, right, children, className = "" }) {
  return (
    <div className={`rounded-2xl bg-white/5 ring-1 ring-white/10 backdrop-blur p-5 ${className}`}>
      {(title || right) && (
        <div className="flex items-start justify-between gap-4">
          <div>
            {title && <h2 className="text-base font-semibold text-white">{title}</h2>}
            {subtitle && <p className="mt-1 text-sm text-white/60">{subtitle}</p>}
          </div>
          {right}
        </div>
      )}
      <div className={title || right ? "mt-4" : ""}>{children}</div>
    </div>
  );
}

