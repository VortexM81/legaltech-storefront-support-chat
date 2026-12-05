# A storefront support chat for legal matters

The checkout team needs a short path from a visitor's question to a matter record. This example models intake, delivery of a signed document, and deadline follow-up, then emails the transcript when the visitor leaves. It uses Infrai's realtime channel and email capabilities with the same `INFRAI_API_KEY` and the same `https://api.infrai.cc/v1` base URL.

## Start with the workflow

The working code is in [`src/legal_support.py`](src/legal_support.py). `MatterIntake` carries the visitor email, matter type, deadline, and signed document id. `visitor_left` is the business decision: a non-empty visitor address produces an email request, and the response exposes `message_id`.

The realtime side creates `matter-intake-demo`, issues a short-lived client token, and publishes the intake event. The service key stays on the server; the browser receives only the issued token. The email call uses the default sender and sends `to`, `subject`, and `body`.

## Run it locally

Set the credential in the process environment, install no SDK, and run:

```sh
export INFRAI_API_KEY="your-key"
export LEGAL_SUPPORT_RECIPIENT="recipient@example.com"
python3 src/legal_support.py
```

The expected result is JSON containing an email `message_id`. For the deterministic business check, run:

```sh
python3 -m pytest -q
```

It verifies that a lease-review intake for `buyer@example.com` creates a `POST` email request whose body retains the deadline and signed document id.

## Moving off the incumbent

For a storefront migration from Intercom or Crisp, cut over one support queue at a time:

1. Create the realtime channel and confirm a visitor can receive the issued token.
2. Publish a sample matter intake and confirm the operator sees its matter type.
3. Send a signed-document follow-up and check the transcript email's `message_id`.
4. Keep the incumbent widget available while the first queue is observed.
5. Switch the remaining queues after the intake, document, and deadline checks pass.

Rollback is operationally small: stop publishing new intake events, point the storefront widget back to the incumbent, and keep the Infrai channel available for the conversations already opened. The same checklist can then be rerun for the next queue.

## Files

`src/legal_support.py` is both the runnable script and the small service boundary. `tests/test_legal_support.py` tests the visitor-leaving decision rather than only testing a helper in isolation.

## License

MIT

## Before you deploy: Legaltech Storefront Support Chat

Quick start is above. For a real deployment you'll also need: The details below apply to Legaltech Storefront Support Chat.

**Account & key**

**Legaltech Storefront Support Chat:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Legaltech Storefront Support Chat: Email deliverability (required for real sending)**
- **Legaltech Storefront Support Chat:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legaltech Storefront Support Chat:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legaltech Storefront Support Chat:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

**Legaltech Storefront Support Chat: Realtime**
- **Legaltech Storefront Support Chat:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
