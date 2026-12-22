package org.fazail.authentic.data

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.content.edit

enum class ThemeMode { System, Light, Dark }

/** Reader settings and bookmarks, kept on the device only. */
class Prefs(context: Context) {
    private val sp = context.getSharedPreferences("reader", Context.MODE_PRIVATE)

    var textScale by mutableFloatStateOf(sp.getFloat("text", 1f)); private set
    var arabicScale by mutableFloatStateOf(sp.getFloat("arabic", 1f)); private set
    var theme by mutableStateOf(runCatching { ThemeMode.valueOf(sp.getString("theme", null)!!) }.getOrDefault(ThemeMode.System)); private set
    var showQuotes by mutableStateOf(sp.getBoolean("quotes", false)); private set
    var saved by mutableStateOf(sp.getString("saved", "").orEmpty().split(',').filter { it.isNotEmpty() }); private set
    var lastSection by mutableStateOf(sp.getString("last", null)); private set

    fun changeTextScale(v: Float) { textScale = v; sp.edit { putFloat("text", v) } }
    fun changeArabicScale(v: Float) { arabicScale = v; sp.edit { putFloat("arabic", v) } }
    fun changeTheme(v: ThemeMode) { theme = v; sp.edit { putString("theme", v.name) } }
    fun changeShowQuotes(v: Boolean) { showQuotes = v; sp.edit { putBoolean("quotes", v) } }
    /** How far down the last page the reader had scrolled, in pixels. */
    var lastOffset = sp.getInt("offset", 0); private set
    fun rememberPlace(id: String) { if (id != lastSection) { lastSection = id; lastOffset = 0; sp.edit { putString("last", id); putInt("offset", 0) } } }
    fun rememberOffset(id: String, px: Int) { if (id == lastSection && px != lastOffset) { lastOffset = px; sp.edit { putInt("offset", px) } } }

    fun toggleSaved(id: String) {
        saved = if (id in saved) saved - id else listOf(id) + saved
        sp.edit { putString("saved", saved.joinToString(",")) }
    }
}
