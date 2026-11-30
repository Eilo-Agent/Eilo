# Eilo Local Provider

Eilo's local provider is an Eilo-owned, OpenAI-compatible API facade. It maps an Eilo model ID to a local inference backend; the first backend is Ollama, while the adapter boundary is intended to support other runtimes and hosted APIs later. The provider does not claim ownership of the underlying model weights.

That adapter boundary is now implemented for OpenAI-compatible local or hosted upstreams; Ollama is only the default. Provider-specific APIs that do not implement compatible chat completions will need a separate adapter.

## Default model and API

The Eilo-facing alias `eilo/qwen3.5-4b` maps to Ollama's `qwen3.5:4b`. The Ollama model listing reports a download size of about 4.0 GB and Apache 2.0 licensing; that size is not a minimum system-memory guarantee. Qwen's official model card also documents Apache-2.0 licensing and tool use. Performance depends on the user's hardware, model build, and context size. [Ollama listing](https://ollama.com/library/qwen3.5:4b) · [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-4B)

The gateway provides `GET /v1/models` and non-streaming `POST /v1/chat/completions`. It maps Eilo model aliases to backend model IDs, forwards messages, tools, and other request fields, then returns the Eilo-facing alias in the response. Ollama documents its OpenAI-compatible endpoint and function-tool support at `http://localhost:11434/v1/`. Streaming is not implemented and receives HTTP 501. [Ollama API compatibility](https://docs.ollama.com/api/openai-compatibility)

## Run the local provider

Install [Ollama](https://ollama.com/download) and pull the model once:

```bash
ollama pull qwen3.5:4b
```

If Ollama is not running as a system service or desktop app, run `ollama serve` in a separate terminal. Then start Eilo and send a test chat:

```bash
eilo serve
```

```bash
eilo chat "Hello"
```

The gateway binds to `127.0.0.1:8000` by default; change the port with `EILO_PROVIDER_PORT`. The `.env.example` points the agent client at this gateway and selects the Eilo alias.

## Configure another backend

Use `EILO_PROVIDER_UPSTREAM_BASE_URL`, `EILO_PROVIDER_UPSTREAM_API_KEY`, and `EILO_PROVIDER_MODELS` in `.env`. The latter is a JSON map from Eilo aliases to backend model IDs. For example, LM Studio's local server can be configured with its `/v1` endpoint and the exact model ID loaded in LM Studio:

```dotenv
EILO_PROVIDER_UPSTREAM_BASE_URL=http://127.0.0.1:1234/v1
EILO_PROVIDER_UPSTREAM_API_KEY=
EILO_PROVIDER_MODELS={"eilo/qwen3.5-4b":"loaded-model-id"}
```

For a hosted OpenAI-compatible service, use an HTTPS URL and store its API key only in the local `.env` file. Non-loopback upstream URLs using plain HTTP are rejected. APIs that are not OpenAI-compatible need a separate adapter.

## Security and verification

The CLI binds only to loopback and does not authenticate inbound requests, so do not expose the gateway directly to a LAN or the public internet. For remote access, use an authenticated TLS-terminating reverse proxy. The gateway disables interactive API documentation routes, does not log request bodies or authorization headers, forwards the configured upstream key only to the configured endpoint, and sanitizes upstream errors.

Mocked-upstream tests cover alias translation, model listing, tool passthrough, stream rejection, non-loopback HTTPS validation, and error sanitization. The loopback smoke test returned the configured alias list. No Ollama service or model weights were installed here, so live inference was not tested.

For a sourced comparison of no-cost and low-cost alternatives, including LM Studio, llama.cpp, Cloudflare Workers AI, Kaggle, Hugging Face, Modal, Theta EdgeCloud, and Vast.ai, see [`PROVIDER_PLATFORM_OPTIONS.md`](PROVIDER_PLATFORM_OPTIONS.md).

## Sources

- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)
- [Ollama Qwen3.5 4B model listing](https://ollama.com/library/qwen3.5:4b)
- [Qwen/Qwen3.5-4B model card](https://huggingface.co/Qwen/Qwen3.5-4B)
