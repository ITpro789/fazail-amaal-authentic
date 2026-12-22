package org.fazail.authentic

import kotlinx.serialization.json.Json
import org.fazail.authentic.data.Book
import org.fazail.authentic.data.Library
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Guards the promise the app makes: nothing without a source and an authenticating scholar. */
class BookIntegrityTest {
    private val book = Json { ignoreUnknownKeys = true }.decodeFromString<Book>(File("src/main/assets/app_book.json").readText())
    private val sections = book.chapters.flatMap { it.sections }
    private val accepted = setOf("sahih", "hasan")

    @Test fun allSevenChaptersArePresent() = assertEquals(7, book.chapters.count { it.sections.isNotEmpty() })

    @Test fun everyNarrationHasGradeSourceArabicAndTranslation() = book.narrations.values.forEach { n ->
        assertTrue(n.id, n.grade in accepted)
        assertTrue("${n.id} source", n.cite.isNotBlank() && n.url.startsWith("https://"))
        assertTrue("${n.id} arabic", n.ar.any { it in '\u0621'..'\u064A' })
        assertTrue("${n.id} english", n.en.isNotBlank())
    }

    @Test fun everyNarrationIsAuthenticatedAndNobodyRecordedCallsItWeak() = book.narrations.values.forEach { n ->
        assertTrue("${n.id} has no authenticating scholar", n.gradings.any { it.norm in accepted })
        assertTrue("${n.id} has a dissenting grading", n.gradings.none { it.norm !in accepted && it.norm != "supporting" } || "Bukhari" in n.cite || "Muslim" in n.cite)
    }

    @Test fun everyNarrationInTheTextShowsItsEvidence() = sections.forEach { s ->
        val used = s.blocks.flatMap { it.narrationIds }.toSet()
        val shown = s.blocks.flatMap { it.evidence }
        assertEquals("${s.id} evidence shown once each", used, shown.toSet())
        assertEquals("${s.id} duplicate evidence", shown.size, shown.toSet().size)
        used.forEach { assertTrue("${s.id} -> $it", it in book.narrations) }
    }

    @Test fun hadithTextNeverAppearsWithoutANarration() =
        sections.flatMap { it.blocks }.filter { it.type == "narration" }.forEach { assertTrue(it.id, it.narrationIds.isNotEmpty()) }

    @Test fun versesHaveArabicAndAReference() = sections.flatMap { it.blocks }.filter { it.type == "verse" }.forEach {
        assertTrue(it.id, it.verse != null && it.verse!!.ar.isNotBlank() && Regex("""\d+:\d+(-\d+)?""").matches(it.verse!!.ref))
    }

    @Test fun sectionIdsAreUnique() = assertEquals(sections.size, sections.map { it.id }.toSet().size)

    @Test fun searchIgnoresVowelMarksCaseAndPunctuation() {
        assertEquals(Library.normalise("الصلاه"), Library.normalise("الصَّلَاةُ"))
        assertEquals("quraan", Library.normalise("Qur’aan"))
        val lib = Library(book)
        assertTrue(lib.search("Bukhari").isNotEmpty())
        assertTrue(lib.search("رسول الله").isNotEmpty())
        assertTrue(lib.search("zzzzqqq").isEmpty())
        assertTrue(lib.search("").isEmpty())
    }
}
