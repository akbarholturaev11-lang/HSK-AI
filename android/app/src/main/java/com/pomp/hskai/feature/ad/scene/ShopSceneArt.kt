package com.pomp.hskai.feature.ad.scene

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Matrix
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import com.pomp.hskai.core.hanzi.BRUSH_WIDTH_RATIO
import com.pomp.hskai.core.hanzi.HanziGrid
import com.pomp.hskai.core.hanzi.medianPath
import com.pomp.hskai.core.hanzi.parseStroke
import com.pomp.hskai.core.hanzi.partial
import com.pomp.hskai.data.api.ShopLayerDto
import com.pomp.hskai.data.api.ShopSceneDto
import kotlin.math.abs

/** `#RRGGBB`, checked by the server; anything else is drawn black rather than breaking the screen. */
internal fun sceneColour(hex: String): Color =
    runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(Color.Black)

/**
 * The second zone: the product at work on the learner's own character or words.
 * Only the drawing reads [time], so a frame costs no recomposition.
 */
@Composable
internal fun ShopSceneArt(
    scene: ShopSceneDto,
    pictures: Map<String, ImageBitmap>,
    time: () -> Float,
    modifier: Modifier = Modifier,
) {
    val clock = remember(scene) { SceneClock(scene) }
    val outlines = remember(scene) { scene.glyph?.strokes.orEmpty().map(::parseStroke) }
    val routes = remember(scene) {
        scene.glyph?.medians.orEmpty().map { points -> medianPath(points.map { Offset(it[0], it[1]) }) }
    }
    val texts = rememberTextMeasurer()
    val (width, height) = scene.size.spot()
    if (width <= 0f || height <= 0f) return
    Canvas(modifier) {
        val scale = minOf(size.width / width, size.height / height)
        withTransform({
            translate((size.width - width * scale) / 2, (size.height - height * scale) / 2)
            scale(scale, scale, Offset.Zero)
            rotate(scene.turn, Offset(width / 2, height / 2))
        }) { SceneBrush(this, clock, pictures, outlines, routes, texts, time()).draw(scene.layers) }
    }
}

private class SceneBrush(
    private val scope: DrawScope,
    private val clock: SceneClock,
    private val pictures: Map<String, ImageBitmap>,
    private val outlines: List<Path?>,
    private val routes: List<Path?>,
    private val texts: TextMeasurer,
    private val t: Float,
) {
    fun draw(layers: List<ShopLayerDto>) = layers.forEach { layer ->
        when (layer.kind) {
            "image" -> picture(layer.url, layer.box.spot(), Size(layer.box[2], layer.box[3]), clock.alpha(layer, t))
            "text" -> text(layer)
            "strokes" -> strokes(layer)
            "mark" -> mark(layer)
            "ring" -> ring(layer)
            "card" -> card(layer)
            "tool" -> clock.tool(layer, t).let { at ->
                val tip = layer.tip.spot()
                picture(layer.url, Spot(at.x - tip.x, at.y - tip.y), Size(layer.area[0], layer.area[1]), 1f)
            }
        }
    }

    private fun picture(url: String, at: Spot, area: Size, alpha: Float) {
        val image = pictures[url] ?: return
        scope.withTransform({
            translate(at.x, at.y)
            scale(area.width / image.width, area.height / image.height, Offset.Zero)
        }) { drawImage(image, dstOffset = IntOffset.Zero, dstSize = IntSize(image.width, image.height), alpha = alpha) }
    }

    private fun text(layer: ShopLayerDto) = with(scope) {
        val style = TextStyle(
            color = sceneColour(layer.ink),
            fontSize = layer.size.toSp(),
            fontWeight = if (layer.hanzi) FontWeight.Normal else FontWeight.Bold,
        )
        val line = texts.measure(layer.text, style, softWrap = false, maxLines = 1)
        val fit = (layer.width / line.size.width.coerceAtLeast(1)).coerceAtMost(1f)
        val middle = layer.at.spot()
        withTransform({
            translate(middle.x, middle.y)
            scale(fit, fit, Offset.Zero)
        }) {
            drawText(line, topLeft = Offset(-line.size.width / 2f, -line.size.height / 2f), alpha = clock.alpha(layer, t))
        }
    }

    private fun strokes(layer: ShopLayerDto) {
        val side = layer.box[2]
        val alpha = clock.alpha(layer, t)
        if (alpha <= 0f) return
        val ink = sceneColour(layer.ink)
        scope.withTransform({ translate(layer.box[0], layer.box[1]) }) {
            outlines.forEachIndexed { index, source ->
                val part = clock.stroke(layer, index, t)
                if (source == null || part <= 0f) return@forEachIndexed
                val matrix = HanziGrid.matrix(side)
                val outline = source.on(matrix)
                if (part >= 1f || routes.getOrNull(index) == null) {
                    if (layer.glow) GLOW.forEach { (width, light) ->
                        drawPath(outline, ink.copy(alpha = light * alpha), style = Stroke(side * width, join = StrokeJoin.Round))
                    }
                    drawPath(outline, ink, alpha)
                } else {
                    val brush = routes[index]!!.on(matrix)
                    clipPath(outline) {
                        drawPath(partial(brush, part), ink, alpha,
                            Stroke(side * BRUSH_WIDTH_RATIO, cap = StrokeCap.Round, join = StrokeJoin.Round))
                    }
                }
            }
        }
    }

    private fun mark(layer: ShopLayerDto) {
        val pop = clock.pop(layer, t)
        if (pop <= 0f) return
        val at = layer.at.spot()
        scope.withTransform({
            translate(at.x, at.y)
            scale(pop, pop, Offset.Zero)
        }) {
            drawCircle(Color.White, 19f, Offset.Zero)
            drawCircle(if (layer.good) GOOD else BAD, 15f, Offset.Zero)
            val sign = Path().apply {
                if (layer.good) { moveTo(-7f, 0f); lineTo(-2f, 5f); lineTo(7f, -5f) }
                else { moveTo(-6f, -6f); lineTo(6f, 6f); moveTo(6f, -6f); lineTo(-6f, 6f) }
            }
            drawPath(sign, Color.White, style = Stroke(4f, cap = StrokeCap.Round, join = StrokeJoin.Round))
        }
    }

    private fun ring(layer: ShopLayerDto) {
        val wave = clock.wave(layer, t) ?: return
        val at = layer.at.spot()
        scope.drawCircle(sceneColour(layer.ink), layer.size + 26f * wave, Offset(at.x, at.y), 1 - wave, Stroke(3f))
    }

    private fun card(layer: ShopLayerDto) {
        val face = clock.face(layer, t)
        val lift = clock.lift(layer, t)
        val at = layer.at.spot()
        scope.withTransform({
            translate(at.x, at.y)
            rotate(layer.turn, Offset.Zero)
            translate(0f, -10f * lift)
            scale(abs(face).coerceAtLeast(.02f), 1f + .05f * lift, Offset.Zero)
        }) { SceneBrush(this, clock, pictures, outlines, routes, texts, t).draw(if (face > 0) layer.back else layer.front) }
    }

    private fun Path.on(matrix: Matrix) = Path().also { it.addPath(this); it.transform(matrix) }

    private companion object {
        val GOOD = Color(0xFF1FAE78)
        val BAD = Color(0xFFE04A40)
        /** Width against the character's side, and light. */
        val GLOW = listOf(.12f to .07f, .07f to .10f, .03f to .16f)
    }
}
