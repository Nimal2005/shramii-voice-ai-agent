# Integration Design — Existing Repair Booking Platform

```mermaid
flowchart TD
    Booking[Existing Booking Platform] -->|REST / Webhooks| Gateway[API Gateway & Auth]
    Gateway --> Shramii[SHRAMII Orchestrator]
    Shramii -->|Idempotency Key + Txn| PG[(PostgreSQL)]
    Shramii -->|Transcripts & Logs| MG[(MongoDB)]
    Shramii -->|Webhook: slot.updated / handoff.created| Booking
```

- **Authentication**: Bearer token / HMAC webhook signatures.
- **Idempotency**: `Idempotency-Key` header on call & scheduling webhooks.
- **Retries & DLQ**: Exponential backoff with dead-letter queue for failed webhook deliveries.
- **Database Sync**: PostgreSQL holds authoritative customer, appointment, and technician schedule rows with `UniqueConstraint("technician_id", "schedule_date", "time_slot")`.
