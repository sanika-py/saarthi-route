import { useEffect, useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const HealthCheck = () => {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    axios
      .get(`${API}/health`)
      .then((res) => setResult(res.data))
      .catch((e) => setError(e.message));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: 24 }}>
      <div data-testid="demo-banner" style={{ background: "#080808", color: "#fff", padding: "8px 12px", marginBottom: 16 }}>
        DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use.
      </div>
      <h1 style={{ fontSize: 22 }}>SAARTHI — toolchain smoke test</h1>
      <p>GET /api/health</p>
      {!result && !error && <p data-testid="health-loading">Loading…</p>}
      {error && <p data-testid="health-error">Error: {error}</p>}
      {result && (
        <pre data-testid="health-response" style={{ background: "#f4f4f4", padding: 12 }}>
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </main>
  );
};

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HealthCheck />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
