# Provider platform options for Eilo

**Checked 2026-11-30.** “Free” has different meanings here. Running local software on hardware you already own avoids hosted inference charges, while a hosted free allowance is limited and may exclude particular models. Neither should be treated as production capacity.

## Best starting points

For a fully local trial without Ollama, **LM Studio** is the easiest desktop route and **llama.cpp** is the more configurable open-source server route. Both expose OpenAI-compatible chat-completions APIs that Eilo can reach by changing its upstream URL. They use the user's own machine, not free cloud GPUs. [1] [2] [3] [4] [5] [6]

For a hosted API trial, **Cloudflare Workers AI** is the clearest bounded no-cost option among those reviewed: its Free plan includes 10,000 Neurons per day, but some models require paid billing and the catalog is curated. **Kaggle Notebooks** can help evaluate open models on limited free GPU sessions, but it is not an always-on Eilo endpoint. [7] [8] [9] [10] [11] [12] [13]

**Hugging Face Inference Providers** is OpenAI-compatible and convenient for metered hosted inference, but free accounts have no included monthly inference credits. **Modal** lists $30/month of recurring Starter compute credits, but requires a valid payment method for GPU use and may cold-start or return 503 while scaled to zero. They are useful for controlled trials, not unlimited no-cost hosting. [14] [15] [16] [17] [18] [19]

**Theta EdgeCloud** advertises “Claim Free Compute,” but its official pages do not specify the credit amount, duration, eligibility, or a free inference quota. The same site lists paid GPU rates from $0.14/GPU-hour, while its dedicated LLM deployments do document OpenAI-format chat completions. Treat any free offer as unverified until the account shows its terms and balance. **Vast.ai** is a paid marketplace: its official launch FAQ says there is no free trial and advertises starting with $5 in credits. Both can be considered later when a paid GPU deployment is acceptable, not as dependable zero-cost starts. [20] [21] [22] [23] [24] [25] [26]

## Platform notes

### LM Studio — local desktop inference

LM Studio lists an ongoing $0 Free plan for local models. The model runs on the user's computer, so usable speed and size depend on local memory and compute; the model's license is separate from LM Studio's software terms. LM Studio documents `POST /v1/chat/completions` and shows an OpenAI client pointed at `http://localhost:1234/v1`, making it a direct Eilo upstream when Eilo runs on the same machine. This is not cloud compute or a public endpoint, and the computer, server, and model must remain available. [1] [2] [3]

### llama.cpp server — local open-source inference

`llama-server` is MIT-licensed inference software with CPU and optional GPU backends. It loads local model files and offers `/v1/chat/completions`; its documented default is `http://127.0.0.1:9931/v1`. That is directly usable by Eilo on the same host. The project does not supply hosted compute or publish a fixed minimum hardware specification. Its OpenAI compatibility is not complete, and the selected model needs a supported chat template. The project recommends deliberate security configuration before exposing the server beyond the local machine. Model-weight licenses remain separate from the software license. [4] [5] [6]

### Cloudflare Workers AI — bounded hosted inference

Workers AI includes 10,000 Neurons per day on Free and Paid plans, resetting at 00:00 UTC. Free-plan requests above that allocation fail unless the account is upgraded; Workers Paid starts at $5/month and usage above the free allocation is listed at $0.011 per 1,000 Neurons. Some models require paid billing. [7] The service exposes a curated catalog of hosted models and documents an OpenAI-compatible `/v1/chat/completions` endpoint, so Eilo can call it directly with a custom base URL, account-scoped token, and supported model ID. [8] [9] The reviewed public docs do not establish general self-service hosting of arbitrary user-owned weights. Default text generation is limited to 300 requests per minute. [10]

### Kaggle Notebooks — experiments, not serving

Kaggle documents limited free GPU notebook usage. Its GPU guide gives a weekly quota of 30 hours or sometimes higher depending on demand and resources; notebooks are limited to 12 hours of execution, and GPU availability may queue. The official pages are not fully consistent about which GPU is available, so hardware should be checked in the account at runtime. [11] [12] Notebook sessions and scratch storage are ephemeral; the docs describe saved notebook outputs, not a persistent inference service. Kaggle's terms limit use to internal, personal, non-commercial purposes and not on behalf of or for the benefit of a third party. Use it for model evaluation, not as Eilo's endpoint unless the terms and deployment model are independently confirmed. [13]

### Hugging Face Inference Providers — metered hosted API

The Hugging Face router documents OpenAI-compatible chat completions at `https://router.huggingface.co/v1`, using a Hugging Face token and a currently supported Hub model ID. [15] Free users receive no included monthly inference credits; a model marked free is a temporary promotion, not a guaranteed quota. PRO is listed at $9/month with $2 in monthly compute credits, while pay-as-you-go usage requires purchased credits and depends on the selected provider/model. [14] The router is a convenient metered API, not a dedicated persistent runtime, and model/provider availability can change.

### Modal — deploy an open model on serverless GPU

Modal's Starter plan has a $0 base fee and lists $30/month in recurring compute credits, but GPU use requires a valid payment method and consumes usage-billed resources. [16] [17] Its official Gemma + vLLM example demonstrates deploying an OpenAI-compatible chat endpoint. [18] Scale-to-zero can cause a cold start, and requests can receive HTTP 503 when no container is active; keeping a container warm costs compute. [19] This can support a low-volume trial if Eilo tolerates retries and cold starts, but it is not a guaranteed free, always-warm service.

### Theta EdgeCloud — check the offer before using it

Theta's official homepage has a “Claim Free Compute” signup link but does not state the amount, duration, eligibility, or a free inference quota; it also lists paid GPU examples starting at $0.14/GPU-hour. [20] The on-demand inference documentation describes pay-as-you-go, model-specific prices. [21] For dedicated LLM deployments, Theta documents an OpenAI-format `/v1/chat/completions` API and model templates. [22] Those templates do not establish support for arbitrary user-uploaded weights. Confirm the account's actual credit terms and model pricing before launching compute.

### Vast.ai — paid GPU marketplace

Vast's official launch FAQ says there is no free trial and advertises starting with $5 in credits. [23] Compute is prepaid and market-priced; storage and bandwidth can add costs, and stopped instances may still accrue storage charges. [24] Its serverless vLLM template documents an OpenAI-compatible `/v1/chat/completions` route, but the interface is text-in/text-out and some OpenAI parameters differ or are unsupported. [25] This is a pay-to-run deployment option, not a free starting tier. A separate startup program offers conditional matching of verified spend rather than an upfront giveaway. [26]

## What this means for Eilo

The current Eilo gateway supports OpenAI-compatible chat-completions upstreams. Local compatible servers such as LM Studio and llama.cpp can be selected by changing `EILO_PROVIDER_UPSTREAM_BASE_URL` and mapping an Eilo alias to the backend model ID in `EILO_PROVIDER_MODELS`. Hosted compatible APIs can use the same adapter with their HTTPS base URL and a secret in `EILO_PROVIDER_UPSTREAM_API_KEY`. Non-compatible notebook workflows or provider-specific APIs would need a separate adapter. Keep the Eilo gateway bound to loopback; if a hosted service calls Eilo, use an authenticated TLS-protected deployment rather than exposing the local gateway directly.

No model was downloaded and no live inference was performed during this implementation. The platform details above are from the cited official pages; quotas, prices, free promotions, and available model catalogs can change.

## References

[1]: https://lmstudio.ai/pricing "LM Studio Pricing"
[2]: https://lmstudio.ai/docs/developer/openai-compat "LM Studio OpenAI Compatibility Endpoints"
[3]: https://lmstudio.ai/app-terms "LM Studio Desktop App Terms of Service"
[4]: https://github.com/ggml-org/llama.cpp "llama.cpp official repository"
[5]: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md "llama.cpp official server documentation"
[6]: https://github.com/ggml-org/llama.cpp/blob/master/LICENSE "llama.cpp official license"
[7]: https://developers.cloudflare.com/workers-ai/platform/pricing/ "Workers AI Pricing"
[8]: https://developers.cloudflare.com/workers-ai/models/ "Workers AI Models"
[9]: https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/ "Workers AI OpenAI-compatible API endpoints"
[10]: https://developers.cloudflare.com/workers-ai/platform/limits/ "Workers AI Limits"
[11]: https://www.kaggle.com/docs/notebooks "Kaggle Notebooks documentation"
[12]: https://www.kaggle.com/docs/efficient-gpu-usage "Kaggle Efficient GPU Usage Tips"
[13]: https://www.kaggle.com/terms "Kaggle Terms of Use"
[14]: https://huggingface.co/docs/inference-providers/pricing "Hugging Face Inference Providers Pricing and Billing"
[15]: https://huggingface.co/docs/inference-providers/index "Hugging Face Inference Providers documentation"
[16]: https://modal.com/pricing "Modal Pricing"
[17]: https://modal.com/docs/guide/billing "Modal Billing"
[18]: https://modal.com/docs/examples/llm_inference "Modal vLLM OpenAI-compatible inference example"
[19]: https://modal.com/docs/guide/servers "Modal Servers"
[20]: https://www.thetaedgecloud.com/ "Theta EdgeCloud product and pricing page"
[21]: https://docs.thetatoken.org/docs/edgecloud-on-demand-model-apis "Theta On-demand Model Inference APIs"
[22]: https://docs.thetatoken.org/docs/serving-generative-ai-models "Theta Dedicated AI Model Serving"
[23]: https://vast.ai/launch-your-gpu "Vast.ai GPU launch FAQ"
[24]: https://docs.vast.ai/guides/reference/billing "Vast.ai Billing"
[25]: https://docs.vast.ai/guides/serverless/openai-compatible-api.md "Vast.ai OpenAI API-compatible Interface"
[26]: https://vast.ai/startup "Vast.ai Startup Credit Matching Program"
