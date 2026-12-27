package com.pomp.hskai.core.navigation

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.dp

/** The two signs of the approved mock that no icon font has; the web draws the same paths (`hskTabs`). */
internal object NavIcons {
    val Reel: ImageVector by lazy {
        icon("Reel", "M8 3H16A4 4 0 0 1 20 7V17A4 4 0 0 1 16 21H8A4 4 0 0 1 4 17V7A4 4 0 0 1 8 3Z", filled = "M10 8.5v7l5.5-3.5z")
    }
    val Barbell: ImageVector by lazy {
        icon(
            "Barbell",
            "M2 12h1M6 8H4a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2M6 7v10a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1V7a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1" +
                "M9 12h6M15 7v10a1 1 0 0 0 1 1h1a1 1 0 0 0 1-1V7a1 1 0 0 0-1-1h-1a1 1 0 0 0-1 1M18 8h2a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1h-2M22 12h-1",
        )
    }

    private fun icon(name: String, line: String, filled: String? = null) =
        ImageVector.Builder(name, 24.dp, 24.dp, 24f, 24f).apply {
            listOfNotNull(line, filled).forEach { path ->
                addPath(
                    PathParser().parsePathString(path).toNodes(),
                    fill = if (path == filled) SolidColor(Color.Black) else null,
                    stroke = SolidColor(Color.Black),
                    strokeLineWidth = 2f,
                    strokeLineCap = StrokeCap.Round,
                    strokeLineJoin = StrokeJoin.Round,
                )
            }
        }.build()
}
