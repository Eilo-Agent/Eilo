# Hosted deployment plan for Eilo

**Checked 2026-11-30.** This is a deployment plan, not an authorization to create cloud resources or incur charges. The current Eilo implementation is a CLI plus a loopback-only OpenAI-compatible model gateway. It is not yet a hosted web application: the gateway has no inbound authentication, the CLI binds to `127.0.0.1`, and conversations and notes use local SQLite files. Do not expose the current gateway directly to the internet.

## Recommended route

Use **Kaggle** only to compare candidate models and run an evaluation notebook. Its GPU notebooks have limited, variable weekly quota, finite sessions, and are not a persistent API service; Kaggle's terms also limit use to personal/internal non-commercial purposes rather than serving third parties. [1] [2] [3]

For an early browser demo, **Hugging Face Spaces** is the lightest app-hosting path, but the truly free choices are constrained. Static Spaces are free but cannot run Eilo. A free personal account in good standing can host up to two ZeroGPU Spaces, but ZeroGPU supports Gradio and gives free accounts a small daily GPU quota. Standard Gradio and Docker Spaces that use compute require a paid plan to create. A practical demo would therefore be a small Gradio UI calling a separately metered inference API, or a narrowly scoped ZeroGPU demo after adapting Eilo's request path. Hugging Face Inference Providers can expose a supported model through an OpenAI-compatible router, but free accounts do not receive monthly inference credits. [4] [5] [6] [7] [8] [9]

For a fuller hosted model API, **Modal** has the clearest documented deployment example among these choices: deploy an open model behind vLLM, then point an authenticated Eilo app service at its OpenAI-compatible endpoint. Modal lists $30/month in recurring Starter compute credits, but requires a valid payment method for GPU use. Scale-to-zero can cause cold starts and HTTP 503 responses, so the application needs timeouts, retry handling, and a tested policy for avoiding duplicate billable requests. [10] [11] [12] [13]

Treat **Theta EdgeCloud** as a second inference-hosting candidate, not as a verified free tier. Its dedicated LLM deployments document `/v1/chat/completions`, while public pages show pay-as-you-go compute and a “Claim Free Compute” signup link without stating the credit amount or eligibility. Confirm the balance, selected model, region/availability, and model-specific price in the account before starting compute. Host Eilo's application separately unless Theta confirms a supported general application runtime. [14] [15] [16]

## Platform-specific implementation plans

### Kaggle — evaluation notebook only

Create a notebook that loads the candidate open-weight model, runs a small fixed set of Eilo prompts, and records quality, tool-call formatting, latency, memory use, and quantization. Save only the evaluation outputs needed to compare models. Do not treat a running notebook as Eilo's API endpoint: Kaggle documents limited GPU usage and sessions rather than persistent inference serving. Check the available accelerator and remaining quota when starting each run; the official GPU documentation notes that the weekly allowance can vary with demand. [1] [2]

Before using Kaggle output in a public Eilo service, review the model's own license and Kaggle's terms. The current terms restrict use to internal/personal, non-commercial purposes and not on behalf of or for the benefit of a third party. That makes Kaggle unsuitable as the hosted backend for a public Eilo service without separate written authorization. [3]

### Hugging Face — demo UI or metered model API

Keep app hosting and model inference separate. For a browser demo, build a Gradio front end that calls a protected Eilo chat API. A free personal account may host up to two ZeroGPU Spaces if it is in good standing, has a verified email, and is over 30 days old. ZeroGPU is Gradio-only; the documented free-account GPU quota is five minutes per day, with a lower queue priority than paid tiers. This is suitable for a constrained demo, not a dependable multi-user service. [4] [5]

If the goal is only to try hosted inference, configure Eilo's compatible client or gateway to use the Hugging Face router at `https://router.huggingface.co/v1`, a fine-grained token, and a model/provider combination confirmed by the live model list. Free accounts have no included monthly inference credits; the account must have purchased credits or an eligible temporary free listing. Do not put tokens in source files. [8] [9]

For a more available Space, review the current hardware and plan requirements before creating it. The official overview says compute-backed Gradio and Docker Spaces require a paid plan to create, while static Spaces are free; it lists CPU Basic at no hourly cost but with limited resources and non-persistent disk. Use the Hub's secret store for API tokens and keep the model API separate from the UI. If persistent user history is needed, store it in a managed database rather than relying on the Space's default filesystem. [4] [6] [7]

### Modal — primary paid-credit deployment candidate

Deploy two logical services: (1) a vLLM model endpoint using a supported open model and (2) an Eilo application API that runs the agent and calls that endpoint. They can be combined later if the tested resource footprint favors one service. Use Modal Secrets for model/provider credentials, and keep the model ID configurable through Eilo's existing alias map. Begin with a private authenticated endpoint and the smallest model configuration that passes the tool-calling and concurrency tests. Modal's official example demonstrates open-model serving through vLLM and OpenAI-compatible chat completions. [10] [12]

Modal documents attaching Secrets to functions so credentials are injected into the running container as environment variables. [17]

For the first demo, choose explicitly between a warm service with predictable response time and scale-to-zero with cold starts. Add bounded handling for documented 503/cold-start behavior before enabling scale-to-zero. Track credit consumption and stop or remove GPU resources after tests. Modal lists recurring Starter credits, but a payment method is required for GPU use; the deployment should therefore have an agreed budget and a teardown checklist. No Modal resource should be started as part of this plan. [10] [11] [13]

### Theta EdgeCloud — inference endpoint after cost/availability gate

First inspect the account's actual “Free Compute” terms and the chosen model's rate; the public pages do not establish a guaranteed free grant. If the terms and budget are acceptable, launch one dedicated LLM template and record its endpoint URL, model identifier, region, authentication method, and price. Then set `EILO_PROVIDER_UPSTREAM_BASE_URL`, `EILO_PROVIDER_UPSTREAM_API_KEY`, and `EILO_PROVIDER_MODELS` in the hosted Eilo application's secret configuration. Test `GET /v1/models`, ordinary chat, tool calls, error responses, and endpoint shutdown before any user traffic. Theta documents OpenAI-format chat completions for dedicated LLM deployments, but that does not confirm arbitrary user-weight uploads or a general-purpose app runtime. [14] [15] [16]

## Work required before any public Eilo service

1. Add an authenticated hosted chat API; keep local `eilo serve` loopback-only by default. A public API must validate user identity, rate-limit requests, set request-size/time limits, and avoid returning upstream error details.
2. Add user-scoped conversation and memory storage. Move hosted data off the local SQLite path to a deliberately selected persistent database and define retention/deletion behavior.
3. Move credentials to each platform's secret manager. Never commit model tokens or API keys. Use HTTPS for every non-local endpoint.
4. Test platform-specific OpenAI compatibility for Eilo's non-streaming requests, tools, `tool_choice`, model identifiers, timeouts, and error codes. Streaming is currently unsupported.
5. Add health/readiness checks, bounded retries for safe transient failures, usage/cost logging without prompt or key leakage, and teardown instructions. Set a budget before creating any GPU resource.
6. Test with a private deployment and synthetic data first. Review the agent's enabled tools and approval policy before allowing multiple users.

The lowest-risk order is: Kaggle model evaluation; a limited Hugging Face UI/API proof of concept if its quotas and costs fit; then a budgeted Modal or Theta inference deployment. A hosted service with reliable availability should be planned as potentially paid even when the first test uses promotional or monthly credits.

## References

[1]: https://www.kaggle.com/docs/notebooks "Kaggle Notebooks documentation"
[2]: https://www.kaggle.com/docs/efficient-gpu-usage "Kaggle Efficient GPU Usage Tips"
[3]: https://www.kaggle.com/terms "Kaggle Terms of Use"
[4]: https://huggingface.co/docs/hub/en/spaces-overview "Hugging Face Spaces Overview"
[5]: https://huggingface.co/docs/hub/en/spaces-zerogpu "Hugging Face Spaces ZeroGPU"
[6]: https://huggingface.co/docs/huggingface_hub/en/guides/manage-spaces "Hugging Face Manage a Space"
[7]: https://huggingface.co/pricing "Hugging Face Pricing"
[8]: https://huggingface.co/docs/inference-providers/pricing "Hugging Face Inference Providers Pricing and Billing"
[9]: https://huggingface.co/docs/inference-providers/index "Hugging Face Inference Providers documentation"
[10]: https://modal.com/pricing "Modal Pricing"
[11]: https://modal.com/docs/guide/billing "Modal Billing"
[12]: https://modal.com/docs/examples/llm_inference "Modal vLLM OpenAI-compatible inference example"
[13]: https://modal.com/docs/guide/servers "Modal Servers"
[14]: https://www.thetaedgecloud.com/ "Theta EdgeCloud product and pricing page"
[15]: https://docs.thetatoken.org/docs/edgecloud-on-demand-model-apis "Theta On-demand Model Inference APIs"
[16]: https://docs.thetatoken.org/docs/serving-generative-ai-models "Theta Dedicated AI Model Serving"
[17]: https://modal.com/docs/guide/secrets "Modal Secrets"
