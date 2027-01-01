package com.pomp.hskai.feature.ad.scene

import com.pomp.hskai.data.api.ShopLayerDto
import com.pomp.hskai.data.api.ShopSceneDto
import com.pomp.hskai.data.api.ShopStepDto
import kotlin.math.PI
import kotlin.math.hypot
import kotlin.math.pow
import kotlin.math.sin

/** A place in the scene's own units; free of Compose, so the motion is tested on the JVM. */
internal data class Spot(val x: Float, val y: Float) {
    fun to(other: Spot, part: Float) = Spot(x + (other.x - x) * part, y + (other.y - y) * part)
}

internal fun List<Float>.spot() = Spot(getOrElse(0) { 0f }, getOrElse(1) { 0f })

private fun unit(value: Float) = value.coerceIn(0f, 1f)

private fun ease(value: Float): Float {
    val x = unit(value)
    return if (x < .5f) 2 * x * x else 1 - (-2 * x + 2).pow(2) / 2
}

/**
 * Where everything stands at a moment of the scene. The same rules as
 * `shop-scene.js`, so one `scene.json` moves alike on the web and here.
 */
internal class SceneClock(private val scene: ShopSceneDto) {
    /** Only strokes whose route is known can be written. */
    private val strokes = scene.glyph?.let { glyph -> minOf(glyph.strokes.size, glyph.medians.count { it.size > 1 }) } ?: 0

    private fun step(layer: ShopLayerDto, act: String): ShopStepDto? = layer.steps.firstOrNull { it.act == act }
    private fun part(step: ShopStepDto, t: Float) = unit((t - step.at) / step.lasts.coerceAtLeast(.01f))

    /** How much of stroke [index] is there: each takes its equal turn, with a short lift of the pen between two. */
    fun stroke(layer: ShopLayerDto, index: Int, t: Float): Float {
        val write = step(layer, "write") ?: return 1f
        return ease((part(write, t) * strokes - index) / DRAWN)
    }

    /** Fades with `wipe` and `hide`, comes with `show`. */
    fun alpha(layer: ShopLayerDto, t: Float): Float {
        val shown = step(layer, "show")?.let { part(it, t) } ?: 1f
        val gone = (step(layer, "wipe") ?: step(layer, "hide"))?.let { part(it, t) } ?: 0f
        return shown * (1 - gone)
    }

    /** A mark jumps out a little larger than it stays. */
    fun pop(layer: ShopLayerDto, t: Float): Float {
        val x = step(layer, "pop")?.let { part(it, t) } ?: 1f
        return if (x == 0f) 0f else (1 + 2.2f * (x - 1).pow(3) + 1.2f * (x - 1).pow(2)).coerceAtLeast(0f)
    }

    /** From 1 (the back) through 0 (the edge) to -1 (the front). */
    fun face(layer: ShopLayerDto, t: Float): Float =
        kotlin.math.cos(PI * ease(step(layer, "flip")?.let { part(it, t) } ?: 0f)).toFloat()

    /** The height of a card in the middle of its turn, 0 to 1. */
    fun lift(layer: ShopLayerDto, t: Float): Float = sin(PI * (step(layer, "flip")?.let { part(it, t) } ?: 0f)).toFloat()

    /** The wave around a pressed button, or null when it rests. */
    fun wave(layer: ShopLayerDto, t: Float): Float? = step(layer, "press")?.let { part(it, t) }?.takeIf { it > 0 && it < 1 }

    /** The tool's point: on the brush while a character is written, gliding between two stops otherwise. */
    fun tool(layer: ShopLayerDto, t: Float): Spot {
        val stops = layer.path.mapNotNull { stop ->
            val written = stop.follow?.let { name -> scene.layers.firstOrNull { it.kind == "strokes" && it.id == name } }
            val write = written?.let { step(it, "write") }
            when {
                write != null -> Leg(write.at, write.at + write.lasts, tip(written, write.at), tip(written, write.at + write.lasts), written)
                stop.to != null -> (stop.at ?: 0f).let { Leg(it, it, stop.to.spot(), stop.to.spot(), null) }
                else -> null
            }
        }
        if (stops.isEmpty()) return Spot(0f, 0f)
        val here = stops.lastOrNull { it.from <= t } ?: return stops.first().start
        if (t <= here.until && here.written != null) return tip(here.written, t)
        val next = stops.firstOrNull { it.from > t } ?: return here.end
        val wait = next.from - here.until
        // It rests first and then goes, so a pause looks like a pause.
        val glide = GLIDE.coerceAtMost(wait).coerceAtLeast(.01f)
        return here.end.to(next.start, ease((t - (next.from - glide)) / glide))
    }

    private class Leg(val from: Float, val until: Float, val start: Spot, val end: Spot, val written: ShopLayerDto?)

    private fun tip(layer: ShopLayerDto, t: Float): Spot {
        val write = step(layer, "write") ?: return layer.box.spot()
        if (strokes == 0) return layer.box.spot()
        val along = part(write, t) * strokes
        val index = along.toInt().coerceAtMost(strokes - 1)
        val route = route(layer, index)
        val lifted = (along - index - DRAWN) / (1 - DRAWN)
        val at = onRoute(route, ease((along - index) / DRAWN))
        if (lifted <= 0 || index == strokes - 1) return at
        val over = ease(lifted)
        val next = at.to(route(layer, index + 1).first(), over)
        return next.copy(y = next.y - layer.box.getOrElse(2) { 0f } * .11f * sin(PI * over).toFloat())
    }

    private fun route(layer: ShopLayerDto, index: Int): List<Spot> {
        val (x, y) = layer.box.spot()
        val scale = layer.box.getOrElse(2) { 0f } / GRID
        return scene.glyph!!.medians[index].map { Spot(x + it[0] * scale, y + (TOP - it[1]) * scale) }
    }

    private fun onRoute(route: List<Spot>, part: Float): Spot {
        val lengths = route.zipWithNext { a, b -> hypot(b.x - a.x, b.y - a.y) }
        var left = lengths.sum() * part
        lengths.forEachIndexed { i, length ->
            if (left <= length || i == lengths.lastIndex) return route[i].to(route[i + 1], if (length > 0) unit(left / length) else 1f)
            left -= length
        }
        return route.last()
    }

    companion object {
        /** The part of a stroke's turn in which it is drawn; in the rest the pen goes to the next one. */
        const val DRAWN = .82f
        private const val GLIDE = .5f
        const val GRID = 1024f
        const val TOP = 900f
    }
}
