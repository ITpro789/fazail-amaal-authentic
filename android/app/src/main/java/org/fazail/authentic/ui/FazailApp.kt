package org.fazail.authentic.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.MenuBook
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.lifecycle.Lifecycle
import androidx.navigation.NavBackStackEntry
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import org.fazail.authentic.data.Library
import org.fazail.authentic.data.Prefs

private enum class Tab(val route: String, val label: String, val icon: ImageVector) {
    Read("home", "Read", Icons.AutoMirrored.Outlined.MenuBook),
    Find("search", "Search", Icons.Outlined.Search),
    Saved("saved", "Saved", Icons.Outlined.BookmarkBorder),
    About("about", "About", Icons.Outlined.Info),
}

@Composable
fun FazailApp(library: Library?, prefs: Prefs, start: String = Tab.Read.route) {
    FazailTheme(prefs.theme) {
        Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
            if (library == null) {
                Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
                return@Surface
            }
            val nav = rememberNavController()
            val route = nav.currentBackStackEntryAsState().value?.destination?.route
            val open = { id: String -> nav.navigate("read/$id") }
            // a second tap on Back while the page is already closing must not close the page below it too
            val back = { e: NavBackStackEntry -> if (e.lifecycle.currentState == Lifecycle.State.RESUMED && nav.previousBackStackEntry != null) nav.popBackStack() }
            Scaffold(
                Modifier.windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Horizontal)),
                bottomBar = {
                    if (route == null || Tab.entries.any { it.route == route }) NavigationBar {
                        Tab.entries.forEach { t ->
                            NavigationBarItem(
                                selected = route == t.route,
                                onClick = {
                                    nav.navigate(t.route) {
                                        popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                        launchSingleTop = true
                                        restoreState = true
                                    }
                                },
                                icon = { Icon(t.icon, null) },
                                label = { Text(t.label) },
                            )
                        }
                    }
                },
                contentWindowInsets = WindowInsets(0),
            ) { pad ->
                NavHost(nav, startDestination = start, Modifier.padding(pad).consumeWindowInsets(pad)) {
                    composable(Tab.Read.route) { HomeScreen(library, prefs, onChapter = { nav.navigate("chapter/$it") }, onOpen = open) }
                    composable(Tab.Find.route) { SearchScreen(library, open) }
                    composable(Tab.Saved.route) { SavedScreen(library, prefs, open) }
                    composable(Tab.About.route) { AboutScreen(library, prefs) }
                    composable("chapter/{id}") { e ->
                        library.book.chapters.firstOrNull { it.id == e.arguments?.getString("id") }
                            ?.let { ChapterScreen(library, it, onBack = { back(e) }, onOpen = open) }
                    }
                    composable("read/{id}") { e ->
                        library.indexOf(e.arguments?.getString("id").orEmpty())
                            ?.let { ReaderScreen(library, prefs, it, onBack = { back(e) }) }
                    }
                }
            }
        }
    }
}
