# Kilimo-Stream client

The first client screen follows CivicPulse's Montserrat type, pale cyan canvas, gradient blue actions, rounded cards, and compact operations sidebar. It currently provides the responsive farm overview plus farmer and farm-plot registration.

## Run locally

```powershell
cd client
npm install
npm run dev
```

The API defaults to `http://localhost:8000`. Set `VITE_API_BASE_URL` in a local `.env` file to point at another server origin. The server must allow the Vite origin through CORS.

API request paths and payloads in `src/api.js` follow the root `openapi.yml` contract. The dashboard reads `/health`, farmer and plot lists, and the selected plot's rolling climate metrics, latest eco-credit score, and advisory history.
