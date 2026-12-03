# Operator Workbench (frontend)

React 18 + Vite 5 + Tailwind CSS 3.4 + lucide-react. Two views:

- **Intake & Prospectus Workbench** — 4-step stepper: 1. Intake Source Package → 2. Confirm Extracted Fields (25-field draft + NSN / part number / quantity table with evidence hints) → 3. Generate Digital Prospectus (band, score, 6 evidence panels, best tender × best onboarded supplier, 10 human review questions) → 4. Capture Decision Trail (Pass / Partial / No-Bid, hand-off, audit log).
- **Suppliers on Bench** — Supplier Registration & Capabilities: company information, certifications (ISO 9001, AS9100, TS16949, ITAR, CMMC), defense platform capabilities (AMPV, MRAP, MLRS, Bradley, HIMARS), contacts table, and the live supplier bench.

## Run

```bash
npm install
npm run dev        # live API, default http://localhost:8000 (start the backend first)
npm run demo       # Demo / Mock mode: every screen works in the browser with EXAMPLE data, no backend
npm run build      # production build into dist/
```

## Configuration (`.env.example`)

| Variable | Default | Meaning |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | FastAPI backend, called directly by the browser |
| `VITE_FRONTEND_API_KEY` | `dev-frontend-key` | Operator key for `/api` (never the worker key). Local demo value only |
| `VITE_MOCK` | `0` | `1` starts in Demo / Mock mode |

The header toggle switches between **Live API** and **Demo mode** at runtime. If the API is unreachable the app falls back to Demo mode and says so.

## Layout

```text
src/
├── App.jsx                       top nav, mode toggle, notifications
├── api/client.js                 live API client (operator key, reviewer identity for decisions)
├── api/mock.js                   in-browser mock of the same API (EXAMPLE data)
├── api/fixtures/*.EXAMPLE.json   draft + prospectus fixtures (same as backend/examples)
├── components/                   UI primitives, stepper
└── views/                        Workbench.jsx, steps/*, Suppliers.jsx
```

The Docker image (`Dockerfile`) builds the static site and serves it with nginx on port 5173.
