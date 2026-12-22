package org.fazail.authentic

import androidx.activity.ComponentActivity
import androidx.compose.material3.Surface
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.hasSetTextAction
import androidx.test.core.app.ApplicationProvider
import com.github.takahirom.roborazzi.captureRoboImage
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs
import org.fazail.authentic.data.ThemeMode
import org.fazail.authentic.ui.FazailApp
import org.fazail.authentic.ui.FazailTheme
import org.fazail.authentic.ui.ReaderScreen
import org.fazail.authentic.ui.authenticators
import org.fazail.authentic.ui.gradeName
import org.fazail.authentic.ui.shareText
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Drives the real screens with the real book and saves pictures to app/build/shots. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [36], qualifiers = "w400dp-h860dp-xhdpi", application = android.app.Application::class)
class ScreenshotTest {
    @get:Rule val rule = createAndroidComposeRule<ComponentActivity>()
    private val context = ApplicationProvider.getApplicationContext<android.app.Application>()
    private val library = Library.load(context)
    private val prefs = Prefs(context)

    private fun show(route: String = "home") = rule.setContent { FazailApp(library, prefs, route) }
    private fun shot(name: String) { rule.waitForIdle(); rule.onRoot().captureRoboImage("build/shots/$name.png") }
    private val first get() = library.places.first { p -> p.section.blocks.any { it.evidence.isNotEmpty() } }

    @Test fun homeThenChapterThenReader() {
        prefs.rememberPlace(first.section.id)
        show(); shot("home")
        rule.onNodeWithText("Virtues of Salaah").performClick(); shot("chapter")
        rule.onNodeWithContentDescription("Back").performClick()
        rule.onNodeWithText("Continue reading").performClick(); shot("reader")
        rule.onNodeWithContentDescription("Save this page").performClick()
        rule.onNodeWithContentDescription("Remove from saved").assertExists()
        rule.onNodeWithText("Next").performClick(); rule.waitForIdle(); shot("reader-next")
    }

    @Test fun readerDark() { prefs.changeTheme(ThemeMode.Dark); prefs.rememberPlace(first.section.id); show(); rule.onNodeWithText("Continue reading").performClick(); shot("reader-dark") }

    @Test fun search() {
        show("search")
        rule.onNode(hasSetTextAction()).performTextInput("salaah")
        rule.mainClock.advanceTimeBy(600)
        rule.waitUntil(8000) { runCatching { rule.onNodeWithText("sections", substring = true).assertExists() }.isSuccess }
        shot("search")
    }

    @Test fun savedEmptyAndAbout() { show("saved"); shot("saved"); rule.onNodeWithText("About").performClick(); shot("about") }

    @Test @Config(qualifiers = "w900dp-h700dp-land-mdpi")
    fun tablet() { prefs.rememberPlace(first.section.id); show(); rule.onNodeWithText("Continue reading").performClick(); shot("reader-tablet") }

    /** Tall enough to show whole evidence cards: a long page, one with a warning about the wording, and one with a verse. */
    @Test @Config(qualifiers = "w400dp-h2600dp-mdpi")
    fun wholePages() {
        val narrations = library.book.narrations
        val pages = listOf(
            "whole-many-scholars" to library.places.maxBy { p -> p.section.blocks.flatMap { it.evidence }.take(1).sumOf { narrations.getValue(it).gradings.size } },
            "whole-differs" to library.places.first { p -> p.section.blocks.any { b -> b.evidence.any { narrations.getValue(it).fidelity == "differs" } } },
            "whole-verse" to library.places.first { p -> p.section.blocks.any { it.type == "verse" } },
        )
        prefs.changeShowQuotes(true)
        var at by mutableStateOf(0)
        rule.setContent { FazailTheme(prefs.theme) { Surface { key(at) { ReaderScreen(library, prefs, library.places.indexOf(pages[at].second)) {} } } } }
        pages.forEachIndexed { i, (name, _) -> at = i; shot(name) }
    }

    @Test fun largeText() { prefs.changeTextScale(1.8f); prefs.changeArabicScale(1.8f); prefs.changeShowQuotes(true); prefs.rememberPlace(first.section.id); show(); rule.onNodeWithText("Continue reading").performClick(); shot("reader-large") }

    /** The promise on the home screen, checked on the screen itself: source, grade and scholars stand on the page of every narration. */
    @Test fun everyCardShowsSourceGradeAndScholars() {
        val pages = library.places.filter { it.section.blocks.any { b -> b.evidence.isNotEmpty() } }.let { all -> all.filterIndexed { i, _ -> i % (all.size / 16 + 1) == 0 } }
        var at by mutableStateOf(0)
        rule.setContent { FazailTheme(prefs.theme) { Surface { key(at) { ReaderScreen(library, prefs, library.places.indexOf(pages[at])) {} } } } }
        pages.forEachIndexed { i, p ->
            at = i; rule.waitForIdle()
            fun shown(text: String) = assertTrue("${p.section.id} does not show: $text", rule.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty())
            library.narrationsIn(p.section).forEach { shown(it.cite); shown(gradeName(it.grade)) }
            p.section.blocks.flatMap { it.evidence }.map(library.book.narrations::getValue).forEach { n ->
                shown(authenticators(n)); n.gradings.forEach { shown("${it.who}: ${it.grade}") }
                if (n.fidelity == "differs") shown(n.note)
            }
            p.section.blocks.forEach { if (it.text.isNotBlank()) shown(it.text) }
        }
    }

    @Test fun commentaryOpensTheNarrationItRestsOn() {
        val (place, id) = library.places.firstNotNullOf { p -> p.section.blocks.firstNotNullOfOrNull { b -> b.basis.firstOrNull() }?.let { p to it } }
        val n = library.book.narrations.getValue(id)
        rule.setContent { FazailTheme(prefs.theme) { Surface { ReaderScreen(library, prefs, library.places.indexOf(place)) {} } } }
        rule.onAllNodesWithText("Rests on ${n.cite}").onFirst().performScrollTo(); shot("rests-on")
        rule.onAllNodesWithText("Rests on ${n.cite}").onFirst().performClick(); rule.waitForIdle()
        rule.onNodeWithText(n.title).assertExists()
    }

    @Test fun sharedTextCarriesSourceGradeAndWarning() = library.places.forEach { p ->
        val text = shareText(library, p)
        library.narrationsIn(p.section).forEach { n ->
            assertTrue("${p.section.id} ${n.id}", "[${n.cite}. ${gradeName(n.grade)}. ${authenticators(n)}." in text)
        }
        p.section.blocks.filter { it.type == "narration" }.flatMap { it.narrationIds }.map(library.book.narrations::getValue).filter { it.fidelity == "differs" }
            .forEach { assertTrue("${p.section.id} ${it.id} warning", it.note in text) }
        assertTrue("${p.section.id} shares only a title", text.lines().size > 2)
    }

    @Test fun aDoubleTapOnBackStopsAtHome() {
        prefs.rememberPlace(first.section.id); show()
        rule.onNodeWithText("Continue reading").performClick(); rule.waitForIdle()
        rule.mainClock.autoAdvance = false
        rule.onNodeWithContentDescription("Back").performClick()
        rule.mainClock.advanceTimeBy(100)
        runCatching { rule.onNodeWithContentDescription("Back").performClick() }
        rule.mainClock.autoAdvance = true; rule.waitForIdle()
        rule.onNodeWithText("Virtues of Salaah").assertExists()
    }

    @Test @Config(qualifiers = "ar-ldrtl-w400dp-h860dp-xhdpi")
    fun englishReadsLeftToRightOnAnArabicPhone() { prefs.rememberPlace(first.section.id); show(); rule.onNodeWithText("Continue reading").performClick(); shot("reader-arabic-phone") }

    /** A small phone on its side, with the largest text: the controls must still be reachable. */
    @Test @Config(qualifiers = "w640dp-h340dp-land-xhdpi")
    fun landscapeWithLargeText() {
        prefs.changeTextScale(1.6f); prefs.rememberPlace(first.section.id); show(); shot("home-landscape")
        rule.onNodeWithText("Continue reading").performScrollTo().performClick(); shot("reader-landscape")
        rule.onNodeWithContentDescription("Text size and display").performClick(); rule.waitForIdle()
        rule.onNodeWithText("Theme").performScrollTo().assertExists()
    }
}
