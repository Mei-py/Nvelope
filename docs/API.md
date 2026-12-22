# API scope

The MVP uses Django views that return pages and HTML fragments for the web client. Defer a separate REST API until a mobile client or external integration needs it (Q1041).

Before publishing a future API contract, decide how clients authenticate, how ownership is enforced, how money and dates are serialized, and how repeated submissions are handled.

The first contract review should trace [US-03](USER_STORIES.md#us-03--record-a-purchase) from purchase submission through the updated account, envelope and spending report. Record validation errors and retry behavior alongside the successful response.
