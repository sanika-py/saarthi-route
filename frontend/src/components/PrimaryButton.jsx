import { Loader2 } from "lucide-react";

export const PrimaryButton = ({ children, loading = false, disabled = false, type = "button", className = "", ...rest }) => (
  <button
    type={type}
    disabled={disabled || loading}
    aria-busy={loading || undefined}
    className={`inline-flex min-h-[var(--touch-target)] items-center justify-center gap-2 rounded-sa-pill bg-sa-ink px-6 text-sa-body font-medium text-sa-white transition-[transform,opacity,background-color] duration-150 hover:opacity-90 active:scale-[0.98] disabled:cursor-not-allowed disabled:bg-sa-line disabled:text-sa-muted-strong disabled:active:scale-100 ${className}`}
    {...rest}
  >
    {loading && <Loader2 size={18} className="sa-spin" aria-hidden="true" />}
    <span>{children}</span>
  </button>
);

export const SecondaryButton = ({ children, className = "", type = "button", ...rest }) => (
  <button
    type={type}
    className={`inline-flex min-h-[var(--touch-target)] items-center justify-center gap-2 rounded-sa-pill border border-sa-ink bg-sa-white px-5 text-sa-label font-medium text-sa-ink transition-[transform,background-color] duration-150 hover:bg-sa-backdrop active:scale-[0.98] disabled:cursor-not-allowed disabled:border-sa-line disabled:text-sa-muted-strong ${className}`}
    {...rest}
  >
    {children}
  </button>
);

