package com.pomp.hskai.feature.ad.scene

import com.pomp.hskai.data.api.ShopGlyphDto
import com.pomp.hskai.data.api.ShopLayerDto
import com.pomp.hskai.data.api.ShopSceneDto
import com.pomp.hskai.data.api.ShopStepDto
import com.pomp.hskai.data.api.ShopStopDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SceneClockTest {
    private val near = .5f
    private val word = ShopLayerDto(kind = "strokes", id = "one", box = listOf(100f, 100f, 1024f),
        steps = listOf(ShopStepDto("write", 1f, 2f), ShopStepDto("wipe", 5f, 1f)))
    private val pen = ShopLayerDto(kind = "tool",
        path = listOf(ShopStopDto(to = listOf(0f, 0f), at = 0f), ShopStopDto(follow = "one"), ShopStopDto(to = listOf(900f, 900f), at = 7f)))
    private fun clock(glyph: ShopGlyphDto?) = SceneClock(ShopSceneDto(seconds = 8f, layers = listOf(word, pen), glyph = glyph))
    /** Two level strokes, 900 is the top of the grid. */
    private val two = ShopGlyphDto(listOf("M0 0Z", "M0 0Z"),
        listOf(listOf(listOf(0f, 800f), listOf(1000f, 800f)), listOf(listOf(0f, 300f), listOf(1000f, 300f))))

    @Test fun `strokes come one after another and all are there at the end`() {
        val clock = clock(two)
        assertEquals(0f, clock.stroke(word, 0, 1f), .001f)
        assertEquals(1f, clock.stroke(word, 0, 2f), .001f)
        assertEquals(0f, clock.stroke(word, 1, 2f), .001f)
        assertEquals(1f, clock.stroke(word, 1, 3f), .001f)
        assertEquals("a layer without writing stands complete", 1f, clock.stroke(ShopLayerDto(kind = "strokes"), 1, 0f), 0f)
    }

    @Test fun `the pen rests, goes over, follows the brush and leaves`() {
        val clock = clock(two)
        fun at(t: Float) = clock.tool(pen, t)
        assertEquals(Spot(0f, 0f), at(.3f))
        at(1f).let { assertEquals(100f, it.x, near); assertEquals(200f, it.y, near) }
        at(1f + SceneClock.DRAWN / 2).let { assertEquals("half of the first stroke", 600f, it.x, near); assertEquals(200f, it.y, near) }
        at(3f).let { assertEquals(1100f, it.x, near); assertEquals(700f, it.y, near) }
        assertEquals("it waits where it wrote", at(3f), at(6f))
        assertEquals(Spot(900f, 900f), at(7f))
        assertEquals(Spot(900f, 900f), at(60f))
    }

    @Test fun `a glyph without routes neither writes nor breaks`() {
        for (glyph in listOf(null, ShopGlyphDto(listOf("M0 0Z"), emptyList()), ShopGlyphDto(listOf("M0 0Z"), listOf(listOf(listOf(1f, 2f)))))) {
            for (t in listOf(0f, 1f, 2f, 3f, 9f)) assertNotNull(clock(glyph).tool(pen, t))
        }
        assertEquals(Spot(0f, 0f), clock(two).tool(ShopLayerDto(kind = "tool"), 2f))
    }

    @Test fun `what is wiped fades, a mark pops and settles, a card turns over, a button waves once`() {
        val clock = clock(two)
        assertEquals(1f, clock.alpha(word, 4f), 0f); assertEquals(.5f, clock.alpha(word, 5.5f), .001f); assertEquals(0f, clock.alpha(word, 6f), 0f)
        val mark = ShopLayerDto(steps = listOf(ShopStepDto("pop", 1f, 1f)))
        assertEquals(0f, clock.pop(mark, 1f), 0f)
        assertTrue((1..9).any { clock.pop(mark, 1 + it / 10f) > 1f })
        assertEquals(1f, clock.pop(mark, 2f), .001f)
        val card = ShopLayerDto(steps = listOf(ShopStepDto("flip", 0f, 1f)))
        assertEquals(1f, clock.face(card, 0f), .001f); assertEquals(-1f, clock.face(card, 1f), .001f); assertEquals(0f, clock.lift(card, 1f), .001f)
        val ring = ShopLayerDto(steps = listOf(ShopStepDto("press", 1f, 1f)))
        assertNull(clock.wave(ring, .5f)); assertEquals(.5f, clock.wave(ring, 1.5f)!!, .001f); assertNull(clock.wave(ring, 2f))
    }
}
