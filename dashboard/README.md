# Eilo-Agent Dashboard

A responsive Signal Loom control surface for Eilo-Agent's project overview, local model/provider reference, utilities, and hosted ecosystem links. The separate `/chat` route provides a wallet-gated entry and can redirect to a separately hosted client-chat app.

## Development

```bash
pnpm install
pnpm dev
```

Create `.env.local` from `.env.example` and set `VITE_CLIENT_CHAT_URL` to an absolute HTTPS URL for the client-chat application. Vite variables are compiled into the browser bundle, so this setting is a public destination URL, never a secret. When the URL is absent, the wallet page stays in destination-not-configured mode and keeps its continue button disabled.

## Wallet and authentication boundary

The `/chat` page requests an account through the browser's injected EIP-1193 wallet only after the visitor clicks **Connect wallet**. It never requests a seed phrase or private key. A browser account connection is not proof of authenticated identity: this frontend does not sign a challenge, verify signatures, issue sessions, or run a chat backend. For production, the destination chat service must implement its own nonce/challenge, wallet signature verification, session handling, and access controls. No account address or wallet session is forwarded to the external destination.

## Current provider notes

Provider and model facts are static repository references, not live health checks. The current implementation is local-first: `eilo/qwen3.5-4b` maps by default to Ollama's `qwen3.5:4b`, the gateway binds to loopback, offers `/v1/models` and non-streaming `/v1/chat/completions`, and does not implement streaming. See the linked `LOCAL_PROVIDER.md` and `HOSTED_DEPLOYMENT_PLAN.md` in the Eilo repository.
