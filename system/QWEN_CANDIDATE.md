# Qwen2.5 0.5B Q4 candidate for 4 GB phones

This is a separate offline comparison build. It does not use paid APIs, accounts, or a developer server. Its APK contains the native llama.cpp engine but no model weights. Chat requires a one-time import of the GGUF file below. All inference then stays on the phone.

- Model: official Qwen2.5-0.5B-Instruct-GGUF, Q4_K_M
- Revision: `9217f5db79a29953eb74d5343926648285ec7e67`
- File: `qwen2.5-0.5b-instruct-q4_k_m.gguf`
- Size: 491,400,032 bytes
- SHA-256: `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`
- License: Apache 2.0 (copy in `system/licenses/Qwen-LICENSE.txt`)
- Download: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf

Install the `Hunter-Qwen-0.5B-Candidate-APK` artifact from the candidate workflow. Tap **Local AI → Import local model** and select the downloaded GGUF. The app checks its exact byte size and SHA-256 before using it. The build uses Qwen's ChatML prompt format. It does not change ranks, quests, or the offline System.

Compare this build with the Gemma baseline using the same three Moon prompts, then at least three unseen questions from different subjects. Record correctness, repetition, crashes, and elapsed time. Phone RAM still requires device measurement; no 4 GB support claim is made from an APK build alone.
