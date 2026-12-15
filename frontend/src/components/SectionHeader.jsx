import { Link } from "react-router-dom";

export const SectionHeader = ({ title, viewAllTo, viewAllLabel = "View all", id }) => (
  <div className="mb-4 flex items-center justify-between gap-4" data-testid={id ? `section-header-${id}` : undefined}>
    <h2 className="text-sa-section font-semibold">{title}</h2>
    {viewAllTo && (
      <Link
        to={viewAllTo}
        className="rounded-sa-small px-1 text-sa-label font-medium text-sa-muted-strong underline-offset-4 transition-colors duration-150 hover:text-sa-ink hover:underline"
        data-testid={id ? `section-view-all-${id}` : undefined}
      >
        {viewAllLabel}
      </Link>
    )}
  </div>
);
