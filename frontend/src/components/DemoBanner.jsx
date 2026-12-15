export const DEMO_BANNER_TEXT =
  "DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use.";

export const DemoBanner = () => (
  <div
    role="note"
    aria-label="Demonstration mode notice"
    data-testid="demo-banner"
    className="w-full shrink-0 bg-sa-ink px-4 py-2 text-center text-sa-label font-medium tracking-wide text-sa-white"
  >
    {DEMO_BANNER_TEXT}
  </div>
);
