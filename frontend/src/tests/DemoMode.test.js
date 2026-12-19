import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { DemoAuthProvider } from "../components/auth/DemoAuth";
import { AuthGate } from "../components/auth/AuthGate";
import { AppShell } from "../components/AppShell";

jest.mock("@clerk/react", () => ({
  UserButton: () => <div data-testid="clerk-user-button" />,
  Show: ({ children }) => <div data-testid="clerk-show">{children}</div>,
  useAuth: () => {
    throw new Error("Clerk useAuth must not be called in demo mode");
  },
}));

let container;
let root;

beforeEach(() => {
  window.localStorage.clear();
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
  window.localStorage.clear();
});

const renderDemo = (initialPath = "/console") => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  act(() =>
    root.render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[initialPath]}>
          <DemoAuthProvider>
            <Routes>
              <Route element={<AuthGate />}>
                <Route element={<AppShell />}>
                  <Route path="/console" element={<p data-testid="page-console">Console</p>} />
                  <Route path="/hospital" element={<p data-testid="page-hospital">Hospital</p>} />
                  <Route path="/ambulance/:id" element={<p data-testid="page-ambulance">Ambulance</p>} />
                </Route>
              </Route>
            </Routes>
          </DemoAuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    ),
  );
};

test("demo mode bypasses Clerk, hides UserButton, and renders role switcher", () => {
  renderDemo("/console");
  expect(container.querySelector('[data-testid="page-console"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="clerk-user-button"]')).toBeNull();
  expect(container.querySelector('[data-testid="clerk-show"]')).toBeNull();

  const select = container.querySelector('[data-testid="demo-role-select"]');
  expect(select).not.toBeNull();
  expect(select.value).toBe("DISPATCHER");
});

test("switching demo role navigates to Hospital and Ambulance views", () => {
  renderDemo("/console");
  const select = container.querySelector('[data-testid="demo-role-select"]');

  act(() => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    setter.call(select, "HOSPITAL_COORDINATOR");
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(container.querySelector('[data-testid="page-hospital"]')).not.toBeNull();
  expect(window.localStorage.getItem("saarthi_demo_role")).toBe("HOSPITAL_COORDINATOR");

  act(() => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    setter.call(select, "AMBULANCE_VIEWER");
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(container.querySelector('[data-testid="page-ambulance"]')).not.toBeNull();
  expect(window.localStorage.getItem("saarthi_demo_role")).toBe("AMBULANCE_VIEWER");
});
