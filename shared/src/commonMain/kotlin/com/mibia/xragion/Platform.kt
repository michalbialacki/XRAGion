package com.mibia.xragion

interface Platform {
    val name: String
}

expect fun getPlatform(): Platform