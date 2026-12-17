package com.example.system.model

/** Implementations return raw text; the contract layer must validate it. */
fun interface SystemModel {
    suspend fun generate(instruction: String): String
}
