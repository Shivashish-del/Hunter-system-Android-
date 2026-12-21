package com.example.localai

import java.net.URI

/**
 * Accept only HTTPS references from the public research providers used by Hunter.
 * This prevents model output or malformed API data from turning into arbitrary links.
 */
internal object ResearchSourcePolicy {
    private val allowedHosts = setOf(
        "en.wikipedia.org",
        "www.wikidata.org",
        "doi.org",
        "openalex.org"
    )

    fun verifiedUrls(raw: String): List<String> = raw.lineSequence()
        .map { it.trim() }
        .filter { it.isNotEmpty() }
        .mapNotNull { candidate ->
            runCatching {
                val uri = URI(candidate)
                val host = uri.host?.lowercase()
                if (uri.scheme.equals("https", true) &&
                    host in allowedHosts &&
                    uri.userInfo == null &&
                    (uri.port == -1 || uri.port == 443) &&
                    (uri.query == null || host == "en.wikipedia.org") &&
                    uri.fragment == null &&
                    uri.path.orEmpty().startsWith("/") &&
                    candidate.length <= 500
                ) uri.toASCIIString() else null
            }.getOrNull()
        }
        .distinct()
        .take(8)
        .toList()
}
