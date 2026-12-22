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
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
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
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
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
import kotlinx.coroutines.flow.filterNot
import kotlinx.coroutines.launch
import org.fazail.authentic.data.Block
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
    val startAt = remember { if (library.places[startIndex].section.id == prefs.lastSection) prefs.lastOffset else 0 }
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
        HorizontalPager(pager, Modifier.weight(1f), key = { library.places[it].section.id }) {
            SectionPage(library, prefs, library.places[it], if (it == startIndex) startAt else 0, active = it == pager.settledPage)
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        Row(Modifier.fillMaxWidth().navigationBarsPadding().padding(horizontal = 8.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
            TextButton({ scope.launch { pager.animateScrollToPage(pager.currentPage - 1) } }, enabled = pager.currentPage > 0) { Text("Previous") }
            Text("${place.index + 1} of ${place.chapter.sections.size}", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelLarge)
            TextButton({ scope.launch { pager.animateScrollToPage(pager.currentPage + 1) } }, enabled = pager.currentPage < library.places.lastIndex) { Text("Next") }
        }
    }
    if (settings) ModalBottomSheet({ settings = false }) {
        Column(Modifier.verticalScroll(rememberScrollState()).padding(start = 24.dp, end = 24.dp, bottom = 32.dp)) { ReadingSettings(prefs) }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SectionPage(library: Library, prefs: Prefs, place: Place, startAt: Int, active: Boolean) {
    val s = place.section
    val c = MaterialTheme.colorScheme
    val body = TextStyle(fontFamily = Reading, fontSize = (17 * prefs.textScale).sp, lineHeight = (27 * prefs.textScale).sp, color = c.onSurface)
    val scroll = rememberScrollState(startAt)
    var opened by rememberSaveable { mutableStateOf<String?>(null) }
    LaunchedEffect(active) { if (active) snapshotFlow { scroll.isScrollInProgress }.filterNot { it }.collect { prefs.rememberOffset(s.id, scroll.value) } }
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val wide = maxWidth >= 720.dp
        SelectionContainer {
            Column(Modifier.fillMaxWidth().verticalScroll(scroll), horizontalAlignment = Alignment.CenterHorizontally) {
                Column(Modifier.widthIn(max = if (wide) 960.dp else 640.dp).fillMaxWidth().padding(PagePadding), Arrangement.spacedBy(16.dp)) {
                    Column(Modifier.padding(top = 12.dp)) {
                        if (s.path.isNotEmpty()) Text(s.path.joinToString("  ·  "), color = c.onSurfaceVariant, style = MaterialTheme.typography.labelLarge)
                        Text(s.title, Modifier.padding(top = 4.dp).semantics { heading() }, style = MaterialTheme.typography.headlineSmall)
                        if (s.label.isNotEmpty()) Text(s.label, Modifier.padding(top = 4.dp), style = MaterialTheme.typography.titleMedium)
                        Text("Book page ${s.page}", Modifier.padding(top = 4.dp), color = c.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)
                    }
                    s.blocks.forEach { b ->
                        Passage(library, prefs, b, body) { opened = it }
                        b.evidence.mapNotNull(library.book.narrations::get).forEach { Evidence(it, prefs, body, wide) }
                    }
                }
            }
        }
    }
    opened?.let(library.book.narrations::get)?.let { n ->
        ModalBottomSheet({ opened = null }) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, bottom = 32.dp), Arrangement.spacedBy(12.dp)) {
                Text(n.title, Modifier.padding(horizontal = 4.dp).semantics { heading() }, style = MaterialTheme.typography.titleLarge)
                Evidence(n, prefs, body, wide = false)
            }
        }
    }
}

/** One paragraph of the book. Whatever rests on a narration names it here, unless its evidence card follows directly. */
@Composable
private fun Passage(library: Library, prefs: Prefs, b: Block, body: TextStyle, onOpen: (String) -> Unit) {
    val c = MaterialTheme.colorScheme
    val named = (b.narrationIds.filter { it !in b.evidence } + b.basis).mapNotNull(library.book.narrations::get)
    val under: @Composable () -> Unit = {
        named.forEach { n ->
            Row(
                Modifier.clickable(onClickLabel = "Show the source and gradings") { onOpen(n.id) }.padding(vertical = 8.dp),
                Arrangement.spacedBy(8.dp), Alignment.CenterVertically,
            ) {
                GradePill(n.grade)
                Text(if (b.type == "narration") n.cite else "Rests on ${n.cite}", Modifier.weight(1f, fill = false), color = c.primary, style = MaterialTheme.typography.bodyMedium)
                Icon(Icons.AutoMirrored.Outlined.KeyboardArrowRight, null, Modifier.widthIn(max = 18.dp), tint = c.primary)
            }
        }
        if (b.note.isNotBlank()) Text("Project note: ${b.note}", Modifier.padding(top = 4.dp), color = c.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
    }
    val verse = b.verse
    if (verse != null) Column(Modifier.fillMaxWidth().background(c.surfaceContainer, RoundedCornerShape(12.dp)).padding(18.dp), Arrangement.spacedBy(10.dp)) {
        Arabic(verse.ar, prefs, quran = true)
        if (b.text.isNotBlank()) Text(b.text, style = body)
        SourceLink(verse.name, verse.url)
        under()
    } else if (b.text.isNotBlank()) Column {
        Text(b.text, style = if (b.quoted == 1 && b.type == "narration") body.copy(fontWeight = FontWeight.SemiBold) else body)
        under()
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
                    val grading = g.norm in accepted
                    Text("${g.who}: ${g.grade}", style = MaterialTheme.typography.bodyLarge, fontWeight = if (grading) FontWeight.Medium else FontWeight.Normal)
                    if (!grading) Text("Supporting remark, not counted as a grading", color = c.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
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

/** Plain text for the share sheet. Source, grade and any warning about the wording stand directly under the words they belong to. */
fun shareText(library: Library, place: Place): String = buildString {
    val s = place.section
    append(place.chapter.title).append(": ").append(s.title)
    if (s.label.isNotEmpty()) append("\n").append(s.label)
    append("\n\n")
    s.blocks.forEach { b ->
        if (b.text.isNotBlank()) append(b.text).append("\n")
        b.verse?.let { append("(").append(it.name).append(")\n") }
        (b.narrationIds + b.basis).distinct().mapNotNull(library.book.narrations::get).forEach { n ->
            if (b.text.isBlank()) append(n.en).append("\n")
            append("[").append(n.cite).append(". ").append(gradeName(n.grade)).append(". ").append(authenticators(n)).append(".")
            if (n.id in b.evidence && n.url.isNotBlank()) append(" ").append(n.url)
            append("]\n")
            if (n.fidelity == "differs" && b.type == "narration") append("The book’s wording differs from the source: ").append(n.note).append("\n")
        }
        append("\n")
    }
}.trim()
