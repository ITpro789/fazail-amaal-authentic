package org.fazail.authentic.data

import android.content.Context
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.decodeFromStream

/** A section together with where it sits in the book. */
data class Place(val chapter: Chapter, val index: Int) {
    val section get() = chapter.sections[index]
}

class Library(val book: Book) {
    val places: List<Place> = book.chapters.flatMap { c -> c.sections.indices.map { Place(c, it) } }
    private val byId = places.withIndex().associate { it.value.section.id to it.index }
    fun indexOf(sectionId: String): Int? = byId[sectionId]

    fun narrationsIn(s: Section): List<Narration> =
        s.blocks.flatMap { it.narrationIds }.distinct().mapNotNull(book.narrations::get)

    private val searchable: List<Pair<Place, String>> by lazy {
        places.map { p ->
            val s = p.section
            val text = buildString {
                append(s.title).append(' ').append(s.label).append(' ')
                s.blocks.forEach { append(it.text).append(' ').append(it.verse?.let { v -> v.name + " " + v.ar }.orEmpty()).append(' ') }
                narrationsIn(s).forEach { n ->
                    append(n.title).append(' ').append(n.cite).append(' ').append(n.en).append(' ').append(n.ar).append(' ')
                    n.gradings.forEach { append(it.who).append(' ') }
                }
            }
            p to normalise(text)
        }
    }

    /** Every word must occur in the section. Sections with the exact phrase come first. */
    fun search(query: String, grade: String? = null): List<Hit> {
        val q = normalise(query)
        val words = q.split(' ').filter { it.isNotBlank() }
        if (words.isEmpty() || q.length < 2) return emptyList()
        return searchable.asSequence()
            .filter { (p, t) -> words.all(t::contains) && (grade == null || narrationsIn(p.section).any { it.grade == grade }) }
            .sortedByDescending { (_, t) -> t.contains(q) }
            .map { (p, _) -> Hit(p, snippet(p.section, words)) }
            .toList()
    }

    private fun snippet(s: Section, words: List<String>): String {
        val source = s.blocks.map { it.text }.firstOrNull { b -> normalise(b).let { t -> words.any(t::contains) } }
            ?: narrationsIn(s).map { it.en }.firstOrNull { b -> normalise(b).let { t -> words.any(t::contains) } }
            ?: s.blocks.firstOrNull { it.text.isNotBlank() }?.text.orEmpty()
        val at = words.map { source.indexOf(it, ignoreCase = true) }.filter { it >= 0 }.minOrNull() ?: 0
        val from = source.lastIndexOf(' ', (at - 40).coerceAtLeast(0)).coerceAtLeast(0)
        val to = (from + 170).coerceAtMost(source.length)
        return (if (from > 0) "…" else "") + source.substring(from, to).trim() + (if (to < source.length) "…" else "")
    }

    companion object {
        private val json = Json { ignoreUnknownKeys = true }

        @OptIn(kotlinx.serialization.ExperimentalSerializationApi::class)
        fun load(context: Context): Library =
            context.assets.open("app_book.json").use { Library(json.decodeFromStream<Book>(it)) }

        private val marks = Regex("[\\u0610-\\u061a\\u064b-\\u065f\\u0670\\u06d6-\\u06ed\\u0640]")
        private val junk = Regex("[^\\p{L}\\p{N}]+")

        /** Ignores case, punctuation, Arabic vowel marks and the usual Arabic spelling variants. */
        fun normalise(s: String): String = s.lowercase()
            .replace(marks, "")
            .replace(Regex("[إأآٱ]"), "ا").replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
            .replace(Regex("['’‘`ʿʾ]"), "")
            .replace(junk, " ").trim()
    }
}

data class Hit(val place: Place, val snippet: String)
