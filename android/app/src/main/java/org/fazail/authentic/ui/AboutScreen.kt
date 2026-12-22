package org.fazail.authentic.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.dp
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs
import org.fazail.authentic.data.ThemeMode
import kotlin.math.roundToInt

const val REPO = "https://github.com/ITpro789/fazail-amaal-authentic"

@Composable
fun AboutScreen(library: Library, prefs: Prefs) {
    val st = library.book.meta.stats
    val context = LocalContext.current
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(PagePadding)) {
        ScreenTitle("About")
        Head("What this is")
        Para("A selection from the abridged English Fazail-e-Amaal of Shaykh Muhammad Zakariyya Kandhlawi, reduced to narrations that recognised hadith scholars graded sahih or hasan. It is not the complete book, and the author did not make this selection.")
        Para("The book’s own words are exactly as printed. The mark […] shows where a sentence was removed from a paragraph. Arabic, source translations, gradings and notes were added.")
        Head("How it was checked")
        Para("${st.narrationsChecked} narrations were looked up. ${st.narrationsKept} are included: ${st.sahih} sahih and ${st.hasan} hasan. ${st.narrationsRejected} were rejected as weak, fabricated, disputed between scholars, or without a source." +
            if (st.narrationsUnused > 0) " Another ${st.narrationsUnused} are authentic, but the sentence that used them was removed for a different reason." else "")
        Para("One AI agent looked up the published gradings, a second agent checked its work, and a program confirmed that each quoted Arabic grading appears on the cited page.")
        Head("Please keep in mind")
        Para("The lookups were done by AI, not by a hadith scholar, and mistakes are possible. Open the linked source to check anything important, and ask a qualified scholar before relying on it for a ruling.")
        Para("Absence from this app does not prove a narration is false. It means no undisputed authentic grading was found.")
        Row(Modifier.padding(top = 4.dp)) {
            TextButton({ context.openLink("$REPO/tree/HEAD/markdown") }) { Text("Full evidence") }
            TextButton({ context.openLink("$REPO/issues/new") }) { Text("Report a mistake") }
        }
        Head("Display")
        ReadingSettings(prefs)
        Head("Credits")
        Para("Qur’an text: Tanzil Uthmani text. Hadith texts and English translations: open hadith-api and hadith-json collections. Scholars’ works: al-Maktabah al-Shamilah. Fonts: Literata, Amiri and Amiri Quran (SIL Open Font License).")
        Para("Version ${library.book.meta.version}. The app works offline, collects nothing and asks for no permissions.")
    }
}

@Composable
private fun Head(t: String) = Text(t, Modifier.padding(top = 24.dp, bottom = 6.dp).semantics { heading() }, style = MaterialTheme.typography.titleLarge)

@Composable
private fun Para(t: String) = Text(t, Modifier.padding(vertical = 5.dp), style = MaterialTheme.typography.bodyLarge)

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ReadingSettings(prefs: Prefs) {
    Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(10.dp)) {
        Scale("English text size", prefs.textScale, prefs::changeTextScale)
        Scale("Arabic text size", prefs.arabicScale, prefs::changeArabicScale)
        Row(
            Modifier.fillMaxWidth().toggleable(prefs.showQuotes, role = Role.Switch, onValueChange = prefs::changeShowQuotes).padding(vertical = 6.dp),
            Arrangement.spacedBy(16.dp), Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text("Show the scholar’s Arabic wording", style = MaterialTheme.typography.bodyLarge)
                Text("Quotes the line where each grading appears", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
            }
            Switch(prefs.showQuotes, null)
        }
        Text("Theme", style = MaterialTheme.typography.bodyLarge)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            ThemeMode.entries.forEach { m -> FilterChip(prefs.theme == m, { prefs.changeTheme(m) }, { Text(m.name) }) }
        }
    }
}

@Composable
private fun Scale(label: String, value: Float, onChange: (Float) -> Unit) = Column {
    Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) {
        Text(label, style = MaterialTheme.typography.bodyLarge)
        Text("${(value * 100).roundToInt()}%", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodyLarge)
    }
    Slider(value, { onChange((it * 10).roundToInt() / 10f) }, Modifier.semantics { contentDescription = label; stateDescription = "${(value * 100).roundToInt()}%" }, valueRange = 0.8f..1.8f, steps = 9)
}
