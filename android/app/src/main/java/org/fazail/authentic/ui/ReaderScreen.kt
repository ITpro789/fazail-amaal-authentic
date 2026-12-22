package org.fazail.authentic.ui

import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.OpenInNew
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.FormatSize
import androidx.compose.material.icons.outlined.Share
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.intl.LocaleList
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Narration
import org.fazail.authentic.data.Place
import org.fazail.authentic.data.Prefs

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ReaderScreen(library: Library, prefs: Prefs, startIndex: Int, onBack: () -> Unit) {
    val pager = rememberPagerState(startIndex) { library.places.size }
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val place = library.places[pager.settledPage]
    val id = place.section.id
    var settings by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(id) { prefs.rememberPlace(id) }

    Column(Modifier.fillMaxSize()) {
        BackBar(place.chapter.title, onBack) {
            IconButton({
                val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, shareText(library, place))
                context.startActivity(Intent.createChooser(send, null))
            }) { Icon(Icons.Outlined.Share, "Share this page") }
            IconButton({ settings = true }) { Icon(Icons.Outlined.FormatSize, "Text size and display") }
            val on = id in prefs.saved
            IconButton({ prefs.toggleSaved(id) }) {
                Icon(if (on) Icons.Filled.Bookmark else Icons.Outlined.BookmarkBorder, if (on) "Remove from saved" else "Save this page")
            }
        }
        HorizontalPager(pager, Modifier.weight(1f), key = { library.places[it].section.id }) { SectionPage(library, prefs, library.places[it]) }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        Row(Modifier.fillMaxWidth().navigationBarsPadding().padding(horizontal = 8.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
            TextButton({ scope.launch { pager.animateScrollToPage(pager.currentPage - 1) } }, enabled = pager.currentPage > 0) { Text("Previous") }
            Text("${place.index + 1} of ${place.chapter.sections.size}", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelLarge)
            TextButton({ scope.launch { pager.animateScrollToPage(pager.currentPage + 1) } }, enabled = pager.currentPage < library.places.lastIndex) { Text("Next") }
        }
    }
    if (settings) ModalBottomSheet({ settings = false }) {
        Column(Modifier.padding(start = 24.dp, end = 24.dp, bottom = 32.dp)) { ReadingSettings(prefs) }
    }
}

@Composable
private fun SectionPage(library: Library, prefs: Prefs, place: Place) {
    val s = place.section
    val c = MaterialTheme.colorScheme
    val body = TextStyle(fontFamily = Reading, fontSize = (17 * prefs.textScale).sp, lineHeight = (27 * prefs.textScale).sp, color = c.onSurface)
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val wide = maxWidth >= 720.dp
        SelectionContainer {
            Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), horizontalAlignment = Alignment.CenterHorizontally) {
                Column(Modifier.widthIn(max = if (wide) 960.dp else 640.dp).fillMaxWidth().padding(PagePadding), Arrangement.spacedBy(16.dp)) {
                    Column(Modifier.padding(top = 12.dp)) {
                        if (s.path.isNotEmpty()) Text(s.path.joinToString("  ·  "), color = c.onSurfaceVariant, style = MaterialTheme.typography.labelLarge)
                        Text(s.title, Modifier.padding(top = 4.dp).semantics { heading() }, style = MaterialTheme.typography.headlineSmall)
                        if (s.label.isNotEmpty()) Text(s.label, Modifier.padding(top = 4.dp), style = MaterialTheme.typography.titleMedium)
                        Text("Book page ${s.page}", Modifier.padding(top = 4.dp), color = c.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)
                    }
                    s.blocks.forEach { b ->
                        when (b.type) {
                            "verse" -> b.verse?.let { v ->
                                Column(Modifier.fillMaxWidth().background(c.surfaceContainer, RoundedCornerShape(12.dp)).padding(18.dp), Arrangement.spacedBy(10.dp)) {
                                    Arabic(v.ar, prefs, quran = true)
                                    if (b.text.isNotBlank()) Text(b.text, style = body)
                                    SourceLink(v.name, v.url)
                                    if (b.note.isNotBlank()) Text("Project note: ${b.note}", color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
                                }
                            }
                            else -> Text(b.text, style = if (b.quoted == 1 && b.type == "narration") body.copy(fontWeight = FontWeight.SemiBold) else body)
                        }
                        b.evidence.mapNotNull(library.book.narrations::get).forEach { Evidence(it, prefs, body, wide) }
                    }
                }
            }
        }
    }
}

/** Source wording, grade and authenticating scholars for one narration. */
@Composable
private fun Evidence(n: Narration, prefs: Prefs, body: TextStyle, wide: Boolean) {
    val c = MaterialTheme.colorScheme
    val long = n.ar.length > 900 || n.en.length > 1100
    var full by rememberSaveable(n.id) { mutableStateOf(!long) }
    Column(Modifier.fillMaxWidth().border(1.dp, c.outlineVariant, RoundedCornerShape(12.dp)).background(c.surfaceContainerLow, RoundedCornerShape(12.dp)).padding(18.dp), Arrangement.spacedBy(14.dp)) {
        Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                SourceLink(n.cite, n.url, strong = true)
                Text(authenticators(n), color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
            }
            GradePill(n.grade)
        }
        val arabic: @Composable () -> Unit = { Arabic(if (full) n.ar else n.ar.cut(600), prefs) }
        val english: @Composable () -> Unit = {
            Column {
                Text(if (n.enBy == "published") "Translation of the source" else "Translation of the source, made for this app", color = c.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)
                Text(if (full) n.en else n.en.cut(700), Modifier.padding(top = 4.dp), style = body.copy(fontSize = body.fontSize * 0.94f, lineHeight = body.lineHeight * 0.94f))
            }
        }
        if (wide) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(24.dp)) {
            Column(Modifier.weight(1f)) { english() }
            Column(Modifier.weight(1f)) { arabic() }
        } else { arabic(); english() }
        if (long) TextButton({ full = !full }) { Text(if (full) "Show less" else "Show the full source text") }
        if (n.fidelity == "differs") Column(Modifier.fillMaxWidth().background(c.tertiaryContainer, RoundedCornerShape(8.dp)).padding(12.dp)) {
            Text("The book’s wording differs from the source", color = c.onTertiaryContainer, style = MaterialTheme.typography.labelLarge)
            Text(n.note, Modifier.padding(top = 2.dp), color = c.onTertiaryContainer, style = MaterialTheme.typography.bodyMedium)
        } else if (n.note.isNotBlank()) Text("Wording: ${n.note}", color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
        HorizontalDivider(color = c.outlineVariant)
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Gradings, and where each can be read", color = c.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)
            n.gradings.forEach { g ->
                Column {
                    Text("${g.who}: ${g.grade}", style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Medium)
                    SourceLink(g.work, g.url)
                    if (prefs.showQuotes && g.quote.isNotBlank()) Arabic("«${g.quote}»", prefs, small = true)
                }
            }
            if (n.also.isNotEmpty()) Text("Also in: ${n.also.joinToString("; ")}", color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

private val accepted = setOf("sahih", "hasan")

/** "Authenticated by al-Tirmidhi, al-Albani and Shu'ayb al-Arna'ut" */
fun authenticators(n: Narration): String {
    val who = n.gradings.filter { it.norm in accepted }.map { it.who }.distinct()
    return "Authenticated by " + if (who.size < 2) who.joinToString() else who.dropLast(1).joinToString(", ") + " and " + who.last()
}

private fun String.cut(n: Int) = if (length <= n) this else take(lastIndexOf(' ', n).coerceAtLeast(1)) + "…"

@Composable
private fun Arabic(text: String, prefs: Prefs, quran: Boolean = false, small: Boolean = false) {
    val size = (if (quran) 25 else if (small) 18 else 23) * prefs.arabicScale
    Text(
        text, Modifier.fillMaxWidth(),
        style = TextStyle(
            fontFamily = if (quran) Mushaf else Naskh, fontSize = size.sp, lineHeight = (size * if (quran) 2.1f else 1.75f).sp,
            textDirection = TextDirection.Rtl, textAlign = TextAlign.Start, localeList = LocaleList("ar"), color = MaterialTheme.colorScheme.onSurface,
        ),
    )
}

@Composable
private fun SourceLink(text: String, url: String, strong: Boolean = false) {
    val context = LocalContext.current
    val c = MaterialTheme.colorScheme
    val style = if (strong) MaterialTheme.typography.titleMedium else MaterialTheme.typography.bodyMedium
    if (url.isBlank()) Text(text, style = style)
    else Row(Modifier.clickable(onClickLabel = "Open the source in the browser") { context.openLink(url) }.padding(vertical = 4.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
        Text(text, Modifier.weight(1f, fill = false), color = c.primary, style = style)
        Icon(Icons.AutoMirrored.Outlined.OpenInNew, null, Modifier.widthIn(max = 16.dp), tint = c.primary)
    }
}

/** Plain text for the share sheet. The grade and source always travel with the hadith. */
fun shareText(library: Library, place: Place): String = buildString {
    val s = place.section
    append(place.chapter.title).append(": ").append(s.label.ifEmpty { s.title }).append("\n\n")
    s.blocks.filter { it.type != "commentary" && it.text.isNotBlank() }.forEach {
        append(it.text); it.verse?.let { v -> append(" (").append(v.name).append(")") }; append("\n\n")
    }
    library.narrationsIn(s).forEach { n ->
        append("Source: ").append(n.cite).append(". Grade: ").append(gradeName(n.grade))
        n.gradings.filter { it.norm in accepted }.takeIf { it.isNotEmpty() }?.let { g ->
            append(". Authenticated by ").append(g.joinToString("; ") { "${it.who} (${it.grade})" })
        }
        append(".\n"); if (n.url.isNotBlank()) append(n.url).append("\n")
    }
}.trim()
