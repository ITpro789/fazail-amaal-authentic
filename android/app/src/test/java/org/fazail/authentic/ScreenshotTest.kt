package org.fazail.authentic

import androidx.activity.ComponentActivity
import androidx.compose.material3.Surface
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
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
}
