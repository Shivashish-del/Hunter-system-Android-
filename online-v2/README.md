# Hunter System compact local AI 2.1 preview
This branch retains the existing llama.cpp JNI engine and bundles the 105 MB SmolLM2-135M-Instruct Q4_K_M model. No cloud inference, accounts, API key or separate model download is required. Internet is needed only for advertising and other existing network features. The APK must be under 200,000,000 bytes; installed storage will be larger because Android extracts/copies model and native files. The tiny model is weaker than Qwen 0.5B, English-first, and answers may be inaccurate. It is intended for short learning questions, not a comprehensive tutor. No live web search is implemented.

The AI screen automatically loads its model; it reuses the native engine while the process lives. Local timer commands bypass generation, and work without internet. Timer precision requires Android exact alarm permission and notifications permission. Timers reset on reboot.

Safety: deterministic English input/output rules block or route high-risk topics to fixed safe educational guidance, and the model has a learning/safety prompt. These are limited heuristic protections, not comprehensive moderation; they can miss paraphrases, obfuscations and multilingual or contextual harm. Do not release publicly as a reliably safeguarded AI without adversarial and real-device evaluation. Unit tests cover only selected rules.

Ads use test IDs until a valid AdMob account and approved setup are configured. Only newly saved goals may trigger ads, with persisted frequency caps and consent. No revenue from test ads. Video fill is not guaranteed. Original offline and online branches remain intact. Debug APK signing can prevent installing over a previous independently signed build; back up before uninstalling.

Model source: https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/c6f2d396a5faa22c9722908d47e8da81a5d8cebc ; upstream HuggingFaceTB/SmolLM2-135M-Instruct (Apache-2.0). Preserve upstream license and notices for distribution. Build success and unit tests do not prove runtime accuracy or safety.

## 2.2 learning update
Curated offline six-week roadmaps for mathematics, chemistry, physics, biology, programming, communication and learning skills. Other subjects receive an explicitly generic study framework. Existing safety routes take precedence. General AI replies use a larger context, a longer generation budget, native repetition penalties and one retry for detected loops. The model remains very small, English-first, and must be evaluated on real devices. Roadmaps are templates, not AI-generated personalized curricula.
