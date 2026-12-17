package com.example.system.model

import android.content.Context
import com.example.localai.CompactAi

class CompactSystemModel(context: Context) : SystemModel {
    private val appContext = context.applicationContext
    override suspend fun generate(instruction: String): String =
        CompactAi.systemGenerate(appContext, instruction)
}
