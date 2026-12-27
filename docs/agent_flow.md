# LangGraph Workflow

```mermaid
stateDiagram-v2
    [*] --> load_customer
    load_customer --> calling_agent
    calling_agent --> process_call_response
    process_call_response --> detail_collection_agent
    detail_collection_agent --> validate_details
    validate_details --> decision_agent: NO_ANSWER / INVALID / DNC / CANCELLED
    validate_details --> rag_faq_agent: CONFIRMED / RESCHEDULED / TEXT
    rag_faq_agent --> decision_agent
    decision_agent --> human_handoff: requires_human
    decision_agent --> technician_scheduler: CONFIRMED / RESCHEDULED
    technician_scheduler --> save_results
    human_handoff --> save_results
    save_results --> [*]
```
