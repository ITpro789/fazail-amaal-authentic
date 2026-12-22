package org.fazail.authentic

import android.app.Application
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs
import org.fazail.authentic.ui.FazailApp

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
            FazailApp(library, app.prefs)
        }
    }
}
