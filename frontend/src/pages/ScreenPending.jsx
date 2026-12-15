import { EmptyState } from "../components/StateViews";

export const PageHeader = ({ title, subtitle, id }) => (
  <header className="mb-6 sa-enter">
    <h1 className="text-sa-title-sm font-semibold sm:text-sa-title" data-testid={id ? `page-title-${id}` : undefined}>
      {title}
    </h1>
    {subtitle && <p className="mt-1 text-sa-body text-sa-muted-strong">{subtitle}</p>}
  </header>
);

export default function ScreenPending({ id, title, subtitle, step }) {
  return (
    <section data-testid={`screen-${id}`}>
      <PageHeader title={title} subtitle={subtitle} id={id} />
      <EmptyState
        id={`empty-${id}`}
        title="Not built yet"
        message={`This screen is implemented in Step ${step}. No data is shown until then.`}
      />
    </section>
  );
}
