package org.fazail.authentic.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowForward
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import org.fazail.authentic.data.Chapter
import org.fazail.authentic.data.Hit
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs

@Composable
fun HomeScreen(library: Library, prefs: Prefs, onChapter: (String) -> Unit, onOpen: (String) -> Unit) {
    val c = MaterialTheme.colorScheme
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PagePadding) {
        item {
            ScreenTitle("Fazail-e-Amaal", "Authenticated selections. Every narration here is graded sahih or hasan, with its source and the scholar who authenticated it.")
        }
        prefs.lastSection?.let(library::indexOf)?.let { i ->
            val p = library.places[i]
            item {
                Card(
                    onClick = { onOpen(p.section.id) }, Modifier.fillMaxWidth().padding(bottom = 20.dp),
                    colors = CardDefaults.cardColors(c.primary, c.onPrimary),
                ) {
                    Row(Modifier.padding(18.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("Continue reading", style = MaterialTheme.typography.labelLarge)
                            Text(p.section.label.ifEmpty { p.section.title }, Modifier.padding(top = 4.dp), maxLines = 3, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.titleLarge)
                            Text(p.chapter.title, Modifier.padding(top = 2.dp), style = MaterialTheme.typography.bodyMedium)
                        }
                        Icon(Icons.AutoMirrored.Outlined.ArrowForward, null)
                    }
                }
            }
        }
        items(library.book.chapters, key = { it.id }) { ch ->
            val n = ch.sections.flatMap(library::narrationsIn).distinct().size
            Column(Modifier.fillMaxWidth().clickable { onChapter(ch.id) }.padding(vertical = 16.dp)) {
                Text(ch.title, style = MaterialTheme.typography.titleLarge)
                Text("$n authenticated narrations", Modifier.padding(top = 2.dp), color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
            }
            HorizontalDivider(color = c.outlineVariant)
        }
    }
}

@Composable
fun ChapterScreen(library: Library, chapter: Chapter, onBack: () -> Unit, onOpen: (String) -> Unit) {
    Column(Modifier.fillMaxSize()) {
        BackBar(chapter.title, onBack)
        LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 32.dp)) {
            itemsIndexed(chapter.sections, key = { _, s -> s.id }) { i, s ->
                val path = s.path.joinToString("  ·  ")
                if (path.isNotEmpty() && (i == 0 || chapter.sections[i - 1].path != s.path)) {
                    Text(
                        path, Modifier.padding(start = 20.dp, end = 20.dp, top = 28.dp, bottom = 6.dp).semantics { heading() },
                        color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold,
                    )
                }
                SectionRow(library, s) { onOpen(s.id) }
            }
        }
    }
}

@Composable
fun SearchScreen(library: Library, onOpen: (String) -> Unit) {
    var query by rememberSaveable { mutableStateOf("") }
    var grade by rememberSaveable { mutableStateOf<String?>(null) }
    val hits by produceState<List<Hit>?>(null, query, grade) {
        delay(180)
        value = if (query.trim().length < 2) null else withContext(Dispatchers.Default) { library.search(query, grade) }
    }
    val keyboard = LocalSoftwareKeyboardController.current
    Column(Modifier.fillMaxSize().imePadding()) {
        Column(Modifier.padding(horizontal = 20.dp)) {
            ScreenTitle("Search")
            OutlinedTextField(
                query, { query = it }, Modifier.fillMaxWidth(), singleLine = true,
                placeholder = { Text("English, Arabic, narrator or scholar") },
                leadingIcon = { Icon(Icons.Outlined.Search, null) },
                trailingIcon = { if (query.isNotEmpty()) IconButton({ query = "" }) { Icon(Icons.Outlined.Close, "Clear search") } },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search), keyboardActions = KeyboardActions { keyboard?.hide() },
            )
            Row(Modifier.padding(vertical = 8.dp), Arrangement.spacedBy(8.dp)) {
                listOf(null to "All", "sahih" to "Sahih", "hasan" to "Hasan").forEach { (g, label) ->
                    FilterChip(grade == g, { grade = g }, { Text(label) })
                }
            }
        }
        val h = hits
        when {
            query.trim().length < 2 -> Hint("Type at least two letters. Vowel marks and punctuation are ignored, so الصلاة finds الصَّلَاةُ.")
            h == null -> Hint("Searching…")
            h.isEmpty() -> Hint("Nothing found for “${query.trim()}”. Try fewer words, or another spelling such as “salaah”.")
            else -> LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 32.dp)) {
                item { Text("${h.size} ${if (h.size == 1) "section" else "sections"}", Modifier.padding(horizontal = 20.dp, vertical = 6.dp), color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelLarge) }
                items(h, key = { it.place.section.id }) { hit -> SectionRow(library, hit.place.section, hit.place.chapter.title, hit.snippet) { onOpen(hit.place.section.id) } }
            }
        }
    }
}

@Composable
fun SavedScreen(library: Library, prefs: Prefs, onOpen: (String) -> Unit) {
    val places = prefs.saved.mapNotNull { library.indexOf(it)?.let(library.places::get) }
    LazyColumn(Modifier.fillMaxSize()) {
        item { Column(Modifier.padding(horizontal = 20.dp)) { ScreenTitle("Saved") } }
        if (places.isEmpty()) item { Hint("Nothing saved yet. Tap the bookmark at the top of any page to keep it here.") }
        items(places, key = { it.section.id }) { SectionRow(library, it.section, it.chapter.title) { onOpen(it.section.id) } }
    }
}

@Composable
private fun Hint(text: String) =
    Text(text, Modifier.padding(horizontal = 20.dp, vertical = 12.dp), color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodyLarge)
