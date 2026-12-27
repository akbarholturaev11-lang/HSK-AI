package com.pomp.hskai.core.testing

import android.view.View
import androidx.activity.ComponentActivity
import androidx.core.graphics.Insets
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat

/**
 * The system bars of a small phone, for a test that draws a 320×568 page inside a larger one.
 *
 * The page reads the bars of the window it is in. Without this a camera cut-out of the device
 * that runs the test (50 dp on a Pixel 8) is taken from the small page, which no small phone has.
 */
fun ComponentActivity.useSmallPhoneBars(top: Int = 24, bottom: Int = 24) = runOnUiThread {
    val density = resources.displayMetrics.density
    val page = findViewById<View>(android.R.id.content)
    ViewCompat.setOnApplyWindowInsetsListener(page) { _, insets ->
        WindowInsetsCompat.Builder(insets)
            .setInsets(WindowInsetsCompat.Type.statusBars(), Insets.of(0, (top * density).toInt(), 0, 0))
            .setInsets(WindowInsetsCompat.Type.navigationBars(), Insets.of(0, 0, 0, (bottom * density).toInt()))
            .setInsets(WindowInsetsCompat.Type.displayCutout(), Insets.NONE)
            .setDisplayCutout(null)
            .build()
    }
    ViewCompat.requestApplyInsets(page)
}
