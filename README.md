# TradeBridge — financial integration simulator

Independent software integration demonstration. **All orders, instruments and webhook events are fictional. No live trading, financial advice, brokerage connection or company data.**

- FastAPI mock REST order endpoint with input validation.
- Transactional SQLite idempotency keys and order-state transitions.
- HMAC-SHA256 signed webhook payloads, duplicate-event protection.
- Educational FIX 4.4-style framing with body length and checksum validation.
- Automated integration, negative-path and replay tests.

```mermaid
flowchart LR
 A[Mock client] --> B[REST validation]
 B --> C[(Simulated order store)]
 D[Signed callback] --> E[HMAC verification]
 E --> F[Idempotent state transition]
 F --> C
 G[FIX frame] --> H[Framing validation]
```

## Run

```bash
pip install -r requirements.txt
# Configure WEBHOOK_SECRET in your environment with a local random secret.
uvicorn app.api:app --reload
python -m unittest discover -s tests -v
```

Interactive API documentation: http://localhost:8000/docs. Send an order with id "demo-1", symbol "DEMO-A", side "BUY", quantity 10. Generate a test callback with `app.protocol.canonical_json` and `app.protocol.sign`. The webhook refuses requests without a configured secret.

This is not a full FIX session implementation, not a financial gateway, and not suitable for production: authentication, key rotation, TLS, durable replay retention, timestamp freshness checks, rate limits and operational controls are out of scope. See [provenance](docs/PROVENANCE.md).

## Attribution

Portfolio owner: Subrina Rahman Faria. Newly developed with AI assistance; see the provenance note for the distinction from original internship work.
