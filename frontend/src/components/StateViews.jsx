import { Loader2, Inbox, AlertOctagon } from "lucide-react";

const Frame = ({ children, tone = "bg-sa-white", ...rest }) => (
  <div className={`flex flex-col items-start gap-3 rounded-sa-card border border-sa-line p-6 ${tone}`} {...rest}>
    {children}
  </div>
);

export const LoadingState = ({ label = "Loading", id = "loading-state" }) => (
  <Frame role="status" aria-live="polite" data-testid={id}>
    <Loader2 size={22} className="sa-spin" aria-hidden="true" />
    <p className="text-sa-body font-medium">{label}…</p>
  </Frame>
);

export const EmptyState = ({ title, message, action, id = "empty-state" }) => (
  <Frame tone="bg-sa-backdrop" data-testid={id}>
    <span className="flex h-10 w-10 items-center justify-center rounded-full bg-sa-white">
      <Inbox size={20} strokeWidth={1.75} aria-hidden="true" />
    </span>
    <p className="text-sa-section font-semibold">{title}</p>
    {message && <p className="max-w-prose text-sa-body text-sa-muted-strong">{message}</p>}
    {action}
  </Frame>
);

export const ErrorState = ({ title = "Something went wrong", message, action, id = "error-state" }) => (
  <Frame role="alert" data-testid={id}>
    <span className="flex h-10 w-10 items-center justify-center rounded-full bg-sa-ink text-sa-white">
      <AlertOctagon size={20} strokeWidth={1.75} aria-hidden="true" />
    </span>
    <p className="text-sa-section font-semibold">{title}</p>
    {message && <p className="max-w-prose text-sa-body text-sa-muted-strong">{message}</p>}
    {action}
  </Frame>
);
