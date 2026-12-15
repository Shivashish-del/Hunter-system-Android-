# Hunter Intelligence 1.0 experimental fine-tune

Base: google/gemma-3-270m-it, not a model trained from scratch. The Android preview currently downloads a pinned 241,410,624-byte base GGUF (ggml-org QAT Q4_0), verified by SHA-256. No inference API, cloud server, or model weights inside APK. Local roadmaps and timers work before model installation. On-device inference starts after the user accepts the Gemma terms and downloads the file once. APK <200 MB enforced, total storage higher.

Training: 49 original seed prompt/response examples and 14 held-out prompts. This is a small pilot, not sufficient for production. Expand and human-review the corpus, include varied safe and unsafe paraphrases, multiple languages only after safety tests, and evaluate general abilities to detect regressions. The English rule filter is limited. Training and quantized deployment are not proof of safety or quality.

## Run training
1. Accept Google's model terms on https://huggingface.co/google/gemma-3-270m-it using your own Hugging Face account.
2. Create a fine-grained read access token for that model. In GitHub repository Settings > Secrets and variables > Actions, add repository secret HF_TOKEN and variable ENABLE_HUNTER_TRAINING=true. Never paste tokens in chat or commit them.
3. Trigger the Hunter Intelligence pilot training workflow on feature/hunter-intelligence-v1 (or push a training-file change to that branch; new branch workflow may not be manually visible until installed on default branch). Standard hosted CPU runner is used; runtime and runner availability are not guaranteed. Alternatively install requirements and run train.py on your own GPU with HF_TOKEN in environment.
4. Inspect comparison.json (baseline and tuned replies, latency and repetition indicators). Human-review correctness, helpfulness, refusals, safe learning questions and adversarial prompts. Keyword hits are not acceptance criteria; do not promote if safety/accuracy degrades.

## Quantize only after review
Use llama.cpp v1.1.1 with the merged model output and its tokenizer: run convert_hf_to_gguf.py hunter-output/merged --outfile hunter-f16.gguf --outtype f16; then llama-quantize hunter-f16.gguf hunter-q4.gguf Q4_K_M. Run local GGUF comparisons and device tests, including timer and roadmap routing. Compute sha256sum and exact file byte size. Host the GGUF at a trusted immutable HTTPS URL with license, usage restrictions, and NOTICE per Gemma terms. Set Actions variables HUNTER_MODEL_URL, HUNTER_MODEL_SHA256 and HUNTER_MODEL_BYTES together, then rebuild the preview. That configuration activates a fine-tune candidate; do not label it approved until reviewed.

Google license: https://ai.google.dev/gemma/terms . This project does not claim ownership of the underlying Gemma weights. The trained derivative remains subject to those terms. The current workflow does not upload or publish weights automatically. Keep original APK and back up data because preview debug signatures may differ.
