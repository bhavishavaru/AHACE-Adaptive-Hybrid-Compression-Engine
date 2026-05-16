export function Button({ className = "", variant = "primary", ...props }) {
  const styles =
    variant === "secondary"
      ? "bg-white/6 hover:bg-white/10 text-white ring-1 ring-white/10"
      : variant === "ghost"
        ? "bg-transparent hover:bg-white/5 text-white"
        : "bg-indigo-500 hover:bg-indigo-400 text-white";

  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition focus:outline-none focus:ring-2 focus:ring-indigo-400/60 disabled:opacity-50 disabled:pointer-events-none ${styles} ${className}`}
      {...props}
    />
  );
}

