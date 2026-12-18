package com.example.localai

/** In-process llama.cpp JNI facade. All inference runs on this device. */
class NativeLlama : AutoCloseable {
    private var handle: Long = 0L

    fun interface TokenSink { fun onPartial(text: String) }

    private external fun nativeLoad(modelPath: String, contextTokens: Int, threads: Int): Long
    private external fun nativeGenerate(handle: Long, prompt: String, maxTokens: Int,
                                        temperature: Float, sink: TokenSink?): String?
    private external fun nativeUnload(handle: Long)
    private external fun nativeLastError(): String?

    @Synchronized
    fun load(modelPath: String, contextTokens: Int = 512, threads: Int = 2) {
        close()
        handle = nativeLoad(modelPath, contextTokens.coerceIn(128, 2048), threads.coerceIn(1, 4))
        check(handle != 0L) { nativeLastError() ?: "Unable to load local GGUF model" }
    }

    @Synchronized
    fun generate(prompt: String, maxTokens: Int = 160, temperature: Float = 0.7f,
                 onPartial: ((String) -> Unit)? = null): String {
        check(handle != 0L) { "Load a GGUF model before generating" }
        val sink = onPartial?.let { callback -> TokenSink { text -> callback(text) } }
        return nativeGenerate(handle, prompt, maxTokens.coerceIn(1, 512),
                              temperature.coerceIn(0.05f, 1.5f), sink)
            ?: error(nativeLastError() ?: "Local inference failed")
    }

    @Synchronized
    override fun close() {
        if (handle != 0L) { nativeUnload(handle); handle = 0L }
    }

    companion object {
        init { System.loadLibrary("hunter_llama_jni") }
    }
}
