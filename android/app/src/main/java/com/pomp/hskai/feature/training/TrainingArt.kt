package com.pomp.hskai.feature.training

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.intl.LocaleList
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.sp
import com.pomp.hskai.core.design.PompColors

/** What each card of Trenirovka is, said without its name. The drawings are the approved mock's (`course-training.js`). */
internal enum class TrainingSign { DICTIONARY, TEST, RECOGNITION, PRONUNCIATION, MISTAKES }

private val Line = Color(0xFF2B1D18)

/** One drawing in its own 110×100 box; paths are parsed once. */
private class SignPen(private val scope: DrawScope, private val paths: MutableMap<String, Path>, private val texts: TextMeasurer) {
    fun path(d: String, fill: Color? = null, line: Color? = Line, width: Float = 3.5f, dash: PathEffect? = null) {
        val path = paths.getOrPut(d) { PathParser().parsePathString(d).toPath() }
        if (fill != null) scope.drawPath(path, fill)
        if (line != null) scope.drawPath(path, line, style = Stroke(width, cap = StrokeCap.Round, join = StrokeJoin.Round, pathEffect = dash))
    }

    fun box(x: Float, y: Float, w: Float, h: Float, r: Float, fill: Color?, line: Color = Line, width: Float = 3.5f) {
        if (fill != null) scope.drawRoundRect(fill, Offset(x, y), Size(w, h), CornerRadius(r))
        scope.drawRoundRect(line, Offset(x, y), Size(w, h), CornerRadius(r), style = Stroke(width))
    }

    fun circle(x: Float, y: Float, r: Float, fill: Color) {
        scope.drawCircle(fill, r, Offset(x, y))
        scope.drawCircle(Line, r, Offset(x, y), style = Stroke(3.5f))
    }

    /** Centred on [x], standing on [y] like SVG text. */
    fun text(value: String, x: Float, y: Float, size: Float, color: Color = Line) {
        val laid = with(scope) {
            texts.measure(value, TextStyle(color = color, fontSize = (size / fontScale / density).sp, fontWeight = FontWeight.Bold, localeList = LocaleList("zh-CN")))
        }
        scope.drawText(laid, topLeft = Offset(x - laid.size.width / 2f, y - laid.firstBaseline))
    }

    fun turned(degrees: Float, x: Float, y: Float, draw: SignPen.() -> Unit) = scope.rotate(degrees, Offset(x, y)) { SignPen(this, paths, texts).draw() }
}

@Composable
internal fun TrainingArt(sign: TrainingSign, modifier: Modifier) {
    val texts = rememberTextMeasurer()
    val paths = remember { mutableMapOf<String, Path>() }
    val ink = PompColors.Ink
    Canvas(modifier) {
        withTransform({
            val fit = minOf(size.width / 110f, size.height / 100f)
            translate((size.width - 110f * fit) / 2, (size.height - 100f * fit) / 2)
            scale(fit, fit, Offset.Zero)
        }) { SignPen(this, paths, texts).draw(sign, ink) }
    }
}

private fun SignPen.draw(sign: TrainingSign, ink: Color) {
    val white = Color.White
    val red = Color(0xFFE04A40)
    val sand = Color(0xFFC9B99B)
    when (sign) {
        TrainingSign.DICTIONARY -> {
            path("M4 24v66q28-10 51 4q23-14 51-4V24z", red)
            path("M55 22Q38 8 10 14v64q26-6 45 8z", white)
            path("M55 22Q72 8 100 14v64q-26-6-45 8z", Color(0xFFFFF3DB))
            text("字", 33f, 58f, 32f)
            path("M66 32q12-6 24-5M66 45q8-4 14-4", line = Color(0xFFB9A68A))
            circle(83f, 62f, 17f, Color(0xFFCFEAFF))
            path("M76 58q3-6 9-6", line = white)
            path("M96 75l11 12", width = 11f)
            path("M96 75l11 12", line = Color(0xFFFFC83D), width = 5f)
        }
        TrainingSign.TEST -> {
            box(14f, 5f, 66f, 90f, 10f, white)
            box(26f, 14f, 42f, 19f, 6f, red, width = 3f)
            text("HSK", 47f, 28.5f, 13f, white)
            path("M25 48l5 5 8-10M25 66l5 5 8-10", line = Color(0xFF23935D), width = 5f)
            path("M47 49h22M47 67h14M47 84h10", line = sand, width = 4f)
            box(26f, 79f, 10f, 10f, 3f, null, sand)
            turned(32f, 84f, 58f) {
                path("M76 24h16v46l-8 15-8-15z", white)
                path("M76 24h16v46H76z", Color(0xFF2E86C1))
                path("M76 24h16v-5a6 6 0 0 0-6-6h-4a6 6 0 0 0-6 6z", Color(0xFFFF9C8F))
            }
        }
        TrainingSign.RECOGNITION -> {
            box(6f, 6f, 66f, 66f, 13f, white)
            path("M39 11v56M11 39h56", line = Color(0xFFF0A49B), width = 2f, dash = PathEffect.dashPathEffect(floatArrayOf(4f, 5f)))
            text("火", 39f, 56f, 46f)
            box(54f, 42f, 50f, 52f, 13f, Color(0xFFFFE3B3))
            path("M80 48q2 10 9 16t6 15a15 15 0 0 1-31 1q0-8 6-13q2 5 5 5q4-9 5-24z", Color(0xFFFF7A3D), width = 3f)
            path("M80 72q7 6 5 12a6 6 0 0 1-11 0q0-6 6-12z", Color(0xFFFFD23F), line = null)
        }
        TrainingSign.PRONUNCIATION -> {
            box(39f, 5f, 32f, 54f, 16f, red)
            path("M39 26h11M39 38h11", width = 3f)
            path("M28 42v4a27 27 0 0 0 54 0v-4M55 73v18M38 93h34", line = ink, width = 5f)
            path("M16 26q-7 15 0 30M94 26q7 15 0 30", line = Color(0xFFD0670B), width = 5f)
        }
        TrainingSign.MISTAKES -> {
            box(8f, 6f, 70f, 78f, 12f, white)
            path("M26 24l28 28M54 24L26 52", line = red, width = 9f)
            path("M24 69h20", line = sand, width = 4f)
            circle(78f, 68f, 25f, Color(0xFF2FA06A))
            path("M67 69l8 8 15-17", line = white, width = 7f)
        }
    }
}
