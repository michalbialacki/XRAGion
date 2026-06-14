package com.mibia.xragion

import androidx.compose.ui.window.Window
import androidx.compose.ui.window.application

fun main() = application {
    Window(
        onCloseRequest = ::exitApplication,
        title = "XRAGion",
    ) {
        App()
    }
}