package org.fazail.authentic

import android.app.Application
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs
import org.fazail.authentic.ui.FazailApp
import org.fazail.authentic.ui.isDark

class App : Application() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    val prefs by lazy { Prefs(this) }

    /** Parsed once, off the main thread, and kept for the life of the process. */
    val library by lazy { scope.async { Library.load(this@App) } }
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        val app = application as App
        setContent {
            val library by produceState<Library?>(null) { value = app.library.await() }
            // the status bar icons follow the theme chosen in the app, which may differ from the phone's
            val dark = app.prefs.theme.isDark()
            LaunchedEffect(dark) {
                val bars = SystemBarStyle.auto(Color.TRANSPARENT, Color.TRANSPARENT) { dark }
                enableEdgeToEdge(bars, bars)
            }
            FazailApp(library, app.prefs)
        }
    }
}
