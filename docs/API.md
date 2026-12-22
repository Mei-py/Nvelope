# API scope

The initial client is a web application. A mobile client is a future option. The need for a separate HTTP API in the first release is open.

Before publishing a contract, decide how clients authenticate, how ownership is enforced, how money and dates are serialized, and how repeated submissions are handled.

The first contract review should trace [US-03](USER_STORIES.md) from purchase submission through the updated account, envelope and spending report. Record validation errors and retry behavior alongside the successful response.
