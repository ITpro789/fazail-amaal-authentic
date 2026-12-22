package org.fazail.authentic.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.sp
import org.fazail.authentic.R
import org.fazail.authentic.data.ThemeMode

@OptIn(ExperimentalTextApi::class)
private fun literata(w: Int, italic: Boolean = false) = Font(
    if (italic) R.font.literata_italic else R.font.literata,
    FontWeight(w), if (italic) FontStyle.Italic else FontStyle.Normal,
    variationSettings = FontVariation.Settings(FontVariation.weight(w)),
)

/** Literata was drawn for long reading on screens. The interface itself uses the system font. */
val Reading = FontFamily(literata(400), literata(600), literata(400, true), literata(600, true))
val Naskh = FontFamily(Font(R.font.amiri))
val Mushaf = FontFamily(Font(R.font.amiri_quran))

private val Light = lightColorScheme(
    primary = Color(0xFF12594D), onPrimary = Color.White,
    primaryContainer = Color(0xFFD3E8E1), onPrimaryContainer = Color(0xFF06342C),
    secondary = Color(0xFF7A5A1E), onSecondary = Color.White,
    secondaryContainer = Color(0xFFF1E4C6), onSecondaryContainer = Color(0xFF3F2C06),
    tertiary = Color(0xFF9A3F1D), onTertiary = Color.White,
    tertiaryContainer = Color(0xFFFBE3D9), onTertiaryContainer = Color(0xFF4F1B07),
    background = Color(0xFFF7F8F6), onBackground = Color(0xFF1A1F1D),
    surface = Color(0xFFF7F8F6), onSurface = Color(0xFF1A1F1D),
    surfaceVariant = Color(0xFFE6EAE7), onSurfaceVariant = Color(0xFF4A5451),
    surfaceContainerLowest = Color.White, surfaceContainerLow = Color(0xFFFFFFFF),
    surfaceContainer = Color(0xFFEFF2F0), surfaceContainerHigh = Color(0xFFE8ECEA), surfaceContainerHighest = Color(0xFFE1E6E3),
    outline = Color(0xFF75807C), outlineVariant = Color(0xFFD0D7D3),
)

private val Dark = darkColorScheme(
    primary = Color(0xFF8FCFBE), onPrimary = Color(0xFF05372E),
    primaryContainer = Color(0xFF1C4A40), onPrimaryContainer = Color(0xFFC6EBDF),
    secondary = Color(0xFFE2C383), onSecondary = Color(0xFF3F2C06),
    secondaryContainer = Color(0xFF4F3C14), onSecondaryContainer = Color(0xFFF7E3B8),
    tertiary = Color(0xFFF2AF93), onTertiary = Color(0xFF561F08),
    tertiaryContainer = Color(0xFF5B2A14), onTertiaryContainer = Color(0xFFFFDBCD),
    background = Color(0xFF0F1513), onBackground = Color(0xFFE0E6E3),
    surface = Color(0xFF0F1513), onSurface = Color(0xFFE0E6E3),
    surfaceVariant = Color(0xFF2A3330), onSurfaceVariant = Color(0xFFB3BEBA),
    surfaceContainerLowest = Color(0xFF0B100E), surfaceContainerLow = Color(0xFF171E1B),
    surfaceContainer = Color(0xFF1B2320), surfaceContainerHigh = Color(0xFF242D2A), surfaceContainerHighest = Color(0xFF2E3834),
    outline = Color(0xFF87928E), outlineVariant = Color(0xFF37413D),
)

@Composable
fun ThemeMode.isDark() = when (this) {
    ThemeMode.System -> isSystemInDarkTheme()
    ThemeMode.Light -> false
    ThemeMode.Dark -> true
}

@Composable
fun FazailTheme(mode: ThemeMode, content: @Composable () -> Unit) {
    val dark = mode.isDark()
    val base = Typography()
    MaterialTheme(
        colorScheme = if (dark) Dark else Light,
        typography = base.copy(
            headlineMedium = TextStyle(fontFamily = Reading, fontWeight = FontWeight.SemiBold, fontSize = 28.sp, lineHeight = 35.sp),
            headlineSmall = TextStyle(fontFamily = Reading, fontWeight = FontWeight.SemiBold, fontSize = 23.sp, lineHeight = 30.sp),
            titleLarge = TextStyle(fontFamily = Reading, fontWeight = FontWeight.SemiBold, fontSize = 19.sp, lineHeight = 26.sp),
        ),
        // The interface and the book are in English, so the layout runs left to right on every phone. Arabic passages set their own direction.
        content = { CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr, content) },
    )
}
