package com.pomp.hskai.feature.ad.scene

import android.content.Context
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineBreak
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.graphics.drawable.toBitmap
import coil.imageLoader
import coil.request.ImageRequest
import coil.request.SuccessResult
import com.pomp.hskai.BuildConfig
import com.pomp.hskai.R
import com.pomp.hskai.core.design.components.PandaCompanion
import com.pomp.hskai.core.design.components.PandaScene
import com.pomp.hskai.core.design.components.hskMotionOff
import com.pomp.hskai.core.network.MediaUrl
import com.pomp.hskai.data.api.ShopLayerDto
import com.pomp.hskai.data.api.ShopOfferDto
import com.pomp.hskai.feature.ad.FilmWindow
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.withTimeoutOrNull

private fun ShopLayerDto.urls(): List<String> = listOf(url).filter(String::isNotEmpty) + (back + front).flatMap { it.urls() }

/** The scene's pictures lie on our own host; the product's photo lies on the Shop's, named by its signed catalogue. */
private fun address(url: String): String? =
    MediaUrl.resolve(url, BuildConfig.API_ORIGIN) ?: url.takeIf { it.startsWith("https://") }

/**
 * Every picture of the screen, from the phone's own copy after the first time:
 * their addresses never change what they hold. Null when one did not come.
 */
internal suspend fun Context.scenePictures(offer: ShopOfferDto): Map<String, ImageBitmap>? = withTimeoutOrNull(WAIT_MILLIS) {
    coroutineScope {
        val urls = (offer.scene.layers.flatMap { it.urls() } + offer.photoUrl).distinct()
        val loaded = urls.map { url ->
            async {
                val from = address(url) ?: return@async null
                val answer = imageLoader.execute(ImageRequest.Builder(this@scenePictures).data(from).size(MAX_PIXELS).build())
                (answer as? SuccessResult)?.drawable?.toBitmap()?.asImageBitmap()?.let { url to it }
            }
        }.awaitAll()
        loaded.filterNotNull().takeIf { it.size == urls.size }?.toMap()
    }
}

private const val WAIT_MILLIS = 8_000L
private const val MAX_PIXELS = 1_080

/**
 * One product advised for the learner's own difficulty (owner, 2026-12-28):
 * the pain with the way out, the product at work on it, the real card with the
 * choice. The learner stays on the course until everything is loaded, and sees
 * nothing at all when something did not come.
 */
@Composable
fun ShopSceneWindow(
    offer: ShopOfferDto,
    onShown: () -> Unit,
    onBroken: () -> Unit,
    onOpen: () -> Unit,
    onPractice: () -> Unit,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    val broken by rememberUpdatedState(onBroken)
    val pictures by produceState<Map<String, ImageBitmap>?>(null, offer) {
        value = context.scenePictures(offer).also { if (it == null) broken() }
    }
    val ready = pictures ?: return
    LaunchedEffect(offer.ref) { onShown() }
    var time by remember(offer) { mutableFloatStateOf(0f) }
    val still = remember(context) { hskMotionOff(context) }
    LaunchedEffect(offer) {
        if (still) { time = offer.scene.seconds; return@LaunchedEffect }
        val began = withFrameNanos { it }
        while (time < offer.scene.seconds) withFrameNanos { time = (it - began) / 1_000_000_000f }
    }
    val dark = sceneColour(offer.scene.back.firstOrNull() ?: "#FFFFFF").luminance() < .3f
    FilmWindow(onBack = onClose, darkBack = dark) { ShopSceneScreen(offer, ready, { time }, onOpen, onPractice, onClose) }
}

@Composable
internal fun ShopSceneScreen(
    offer: ShopOfferDto,
    pictures: Map<String, ImageBitmap>,
    time: () -> Float,
    onOpen: () -> Unit,
    onPractice: () -> Unit,
    onClose: () -> Unit,
) {
    val scene = offer.scene
    val ink = sceneColour(scene.ink)
    val (button, deep) = scene.button.map(::sceneColour).let { (it.getOrNull(0) ?: ink) to (it.getOrNull(1) ?: ink) }
    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(scene.back.map(::sceneColour).ifEmpty { listOf(Color.White) }
        .let { if (it.size == 1) it + it else it })).testTag("shop-scene")) {
        Column(Modifier.fillMaxSize().safeDrawingPadding().widthIn(max = 560.dp).align(Alignment.TopCenter)) {
            // «Later» below closes the screen too, and two buttons for one thing are one too many (owner,
            // 2026-12-28): the cross stands only where the second button leads to the practice.
            if (offer.practice) IconButton(onClick = onClose, modifier = Modifier.padding(start = 14.dp, top = 8.dp).size(48.dp)
                .background(Color.Black.copy(alpha = .16f), CircleShape).testTag("shop-close")) {
                Icon(Icons.Default.Close, stringResource(R.string.hsk_course_pro_offer_watch_close), tint = Color.White)
            } else Spacer(Modifier.height(28.dp))
            Text(scene.say, color = ink, fontSize = 28.sp, lineHeight = 33.sp, fontWeight = FontWeight.Black, textAlign = TextAlign.Center, style = EVEN,
                modifier = Modifier.fillMaxWidth().padding(start = 24.dp, end = 24.dp, top = 6.dp).semantics { heading() })
            Text(scene.tip, color = sceneColour(scene.soft), fontSize = 17.sp, lineHeight = 23.sp, fontWeight = FontWeight.Bold,
                textAlign = TextAlign.Center, style = EVEN, modifier = Modifier.fillMaxWidth().padding(start = 32.dp, end = 32.dp, top = 8.dp))
            // The words and the picture say one thing twice; a screen reader hears the words.
            BoxWithConstraints(Modifier.weight(1f).fillMaxWidth().clearAndSetSemantics {}, contentAlignment = Alignment.Center) {
                val panda = minOf(132.dp, maxHeight * .42f)
                ShopSceneArt(scene, pictures, time, Modifier.size(minOf(maxWidth - 56.dp, maxHeight - 16.dp, 360.dp)))
                PandaCompanion(PANDAS[scene.panda] ?: PandaScene.Wave, cue = offer.ref,
                    modifier = Modifier.align(Alignment.BottomEnd).offset(x = (-4).dp, y = 10.dp).size(panda, panda * 1.1f))
            }
            Goods(offer, pictures, button, deep, onOpen, onPractice, onClose)
        }
    }
}

/** The real card: the Shop's own photo, name and price, then the learner's choice. */
@Composable
private fun Goods(
    offer: ShopOfferDto,
    pictures: Map<String, ImageBitmap>,
    button: Color,
    deep: Color,
    onOpen: () -> Unit,
    onPractice: () -> Unit,
    onClose: () -> Unit,
) = Column(Modifier.padding(horizontal = 14.dp).padding(bottom = 12.dp).fillMaxWidth()
    .shadow(10.dp, RoundedCornerShape(26.dp)).background(Color.White, RoundedCornerShape(26.dp)).padding(14.dp)) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
        pictures[offer.photoUrl]?.let {
            Image(it, null, Modifier.size(76.dp).clip(RoundedCornerShape(18.dp)),
                contentScale = ContentScale.Crop)
        }
        Column(Modifier.weight(1f)) {
            Text(offer.title, color = GOODS_INK, fontSize = 19.sp, lineHeight = 23.sp, fontWeight = FontWeight.ExtraBold, maxLines = 3)
            Text(stringResource(R.string.hsk_course_shop_advice_price).replace("{n}", offer.price), color = deep, fontSize = 17.sp,
                fontWeight = FontWeight.ExtraBold, modifier = Modifier.padding(top = 4.dp))
            if (offer.preorder) Text(stringResource(R.string.hsk_course_shop_advice_preorder), color = GOODS_SOFT, fontSize = 14.sp,
                fontWeight = FontWeight.Bold)
        }
    }
    Button(onClick = onOpen, shape = RoundedCornerShape(16.dp),
        colors = ButtonDefaults.buttonColors(containerColor = button, contentColor = Color.White),
        modifier = Modifier.fillMaxWidth().padding(top = 14.dp).background(deep, RoundedCornerShape(16.dp)).padding(bottom = 4.dp)
            .heightIn(min = 52.dp).testTag("shop-open")) {
        Text(offer.button, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, textAlign = TextAlign.Center)
    }
    TextButton(onClick = if (offer.practice) onPractice else onClose,
        modifier = Modifier.align(Alignment.CenterHorizontally).padding(top = 4.dp).heightIn(min = 48.dp).testTag("shop-free")) {
        Text(stringResource(if (offer.practice) R.string.hsk_course_shop_advice_practice else R.string.hsk_course_shop_advice_later),
            color = GOODS_SOFT, fontSize = 16.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
    }
}

/** Two lines of like length, never one word alone. */
private val EVEN = TextStyle(lineBreak = LineBreak.Heading)
private val GOODS_INK = Color(0xFF211D17)
private val GOODS_SOFT = Color(0xFF665D50)
private val PANDAS = mapOf("wave" to PandaScene.Wave, "think" to PandaScene.Thinking, "read" to PandaScene.Read,
    "write" to PandaScene.Write, "point" to PandaScene.Point)
