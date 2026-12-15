import { EmptyState } from "../components/StateViews";

export default function Login() {
  return (
    <section className="w-full max-w-md rounded-sa-large border border-sa-line bg-sa-white p-8 sa-enter" data-testid="screen-login">
      <p className="text-sa-section font-bold tracking-tight">SAARTHI</p>
      <p className="text-sa-caption text-sa-muted-strong">Emergency Intelligence &amp; Coordination System</p>
      <h1 className="mt-6 text-sa-title-sm font-semibold">Sign in</h1>
      <div className="mt-6">
        <EmptyState
          id="empty-login"
          title="Sign-in not built yet"
          message="Authentication and role-based access are implemented in Step 04."
        />
      </div>
    </section>
  );
}
