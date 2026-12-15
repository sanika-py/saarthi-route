import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { AppShell, BareShell } from "../components/AppShell";
import { DEMO_BANNER_TEXT } from "../components/DemoBanner";
import { NAV_ITEMS, navFor } from "../components/navItems";

jest.mock("@clerk/react", () => ({ UserButton: () => null }));

let container;
let root;

beforeEach(() => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const renderAt = (entry) =>
  act(() =>
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <Routes>
          <Route element={<BareShell />}>
            <Route path="/login" element={<p>login</p>} />
          </Route>
          <Route element={<AppShell />}>
            <Route path="*" element={<p>page</p>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    ),
  );

test.each(["/console", "/hospital", "/ambulance/x", "/inspector/x", "/evaluation", "/outcomes", "/design", "/login"])(
  "banner with exact text on %s",
  (path) => {
    renderAt(path);
    const banner = container.querySelector('[data-testid="demo-banner"]');
    expect(banner.textContent).toBe(DEMO_BANNER_TEXT);
    expect(banner.querySelector("button")).toBeNull();
  },
);

test("skip link is the first focusable element", () => {
  renderAt("/console");
  const first = container.querySelector("a, button, input, [tabindex]:not([tabindex='-1'])");
  expect(first.getAttribute("data-testid")).toBe("skip-link");
});

test("every nav link is tabbable with an accessible name", () => {
  renderAt("/console");
  const links = container.querySelectorAll("nav a");
  expect(links.length).toBe(navFor(undefined).length + NAV_ITEMS.filter((i) => !i.devOnly && !i.railOnly).length);
  links.forEach((a) => {
    expect(a.getAttribute("tabindex")).not.toBe("-1");
    const name = a.getAttribute("aria-label") || a.textContent.trim();
    expect(name.length).toBeGreaterThan(0);
  });
});

test("active route is marked aria-current", () => {
  renderAt("/hospital");
  const current = container.querySelectorAll('[aria-current="page"]');
  expect(current.length).toBe(2);
  current.forEach((a) => expect(a.getAttribute("href")).toBe("/hospital"));
});
