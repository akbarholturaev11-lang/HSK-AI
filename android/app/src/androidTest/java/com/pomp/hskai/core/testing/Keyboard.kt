package com.pomp.hskai.core.testing

import android.accessibilityservice.AccessibilityServiceInfo
import android.graphics.Rect
import android.os.SystemClock
import android.view.accessibility.AccessibilityWindowInfo
import androidx.test.platform.app.InstrumentationRegistry

/**
 * Where the keyboard begins on the screen once it has stopped sliding, or null when none comes.
 * The system says it, not the window under test: a window that knows nothing of the keyboard is the fault to find.
 */
fun standingKeyboardTop(waits: Long = 10_000, stands: Long = 1_000, frame: () -> Unit): Int? {
    val automation = InstrumentationRegistry.getInstrumentation().uiAutomation
    automation.serviceInfo = automation.serviceInfo.apply { flags = flags or AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS }
    val screen = InstrumentationRegistry.getInstrumentation().targetContext.resources.displayMetrics.heightPixels
    val end = SystemClock.uptimeMillis() + waits
    var top: Int? = null
    var since = 0L
    while (SystemClock.uptimeMillis() < end) {
        frame()
        val now = automation.windows.firstOrNull { it.type == AccessibilityWindowInfo.TYPE_INPUT_METHOD }
            ?.let { Rect().also(it::getBoundsInScreen).top }?.takeIf { it < screen * 0.8f }
        if (now != top) {
            top = now
            since = SystemClock.uptimeMillis()
        } else if (now != null && SystemClock.uptimeMillis() - since >= stands) return now
        SystemClock.sleep(50)
    }
    return null
}
