package com.pomp.hskai.data.api

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * The newest scene format this build can draw (`app/services/shop_scenes.py`).
 * The server sends nothing newer, so a product added later appears in an
 * installed app, and one that needs a new kind of layer waits for a release.
 */
const val SHOP_SCENE_FORMAT = 1

/** One product advised for the learner's own difficulty: its screen and its real card. */
@Serializable
data class ShopOfferDto(
    @SerialName("ref") val ref: String = "",
    @SerialName("title") val title: String = "",
    @SerialName("price") val price: String = "",
    @SerialName("photo_url") val photoUrl: String = "",
    /** The product's page at its seller, LakLak or the Shop, and the button that names the place. */
    @SerialName("link_url") val linkUrl: String = "",
    @SerialName("button") val button: String = "",
    @SerialName("preorder") val preorder: Boolean = false,
    /** Free practice of the same difficulty is open now. */
    @SerialName("practice") val practice: Boolean = false,
    @SerialName("scene") val scene: ShopSceneDto = ShopSceneDto(),
)

/** Every word and place is ready to draw; the app holds no text or picture of a product. */
@Serializable
data class ShopSceneDto(
    @SerialName("id") val id: String = "",
    @SerialName("format") val format: Int = 0,
    @SerialName("say") val say: String = "",
    @SerialName("tip") val tip: String = "",
    @SerialName("back") val back: List<String> = emptyList(),
    @SerialName("ink") val ink: String = "",
    @SerialName("soft") val soft: String = "",
    @SerialName("button") val button: List<String> = emptyList(),
    @SerialName("panda") val panda: String = "",
    @SerialName("seconds") val seconds: Float = 0f,
    @SerialName("size") val size: List<Float> = emptyList(),
    @SerialName("turn") val turn: Float = 0f,
    @SerialName("layers") val layers: List<ShopLayerDto> = emptyList(),
    @SerialName("glyph") val glyph: ShopGlyphDto? = null,
)

/** The learner's character: outlines and brush routes, one of each for a stroke. */
@Serializable
data class ShopGlyphDto(
    @SerialName("strokes") val strokes: List<String> = emptyList(),
    @SerialName("medians") val medians: List<List<List<Float>>> = emptyList(),
)

/** One layer; which fields it has depends on [kind]. */
@Serializable
data class ShopLayerDto(
    @SerialName("kind") val kind: String = "",
    @SerialName("id") val id: String = "",
    @SerialName("url") val url: String = "",
    @SerialName("box") val box: List<Float> = emptyList(),
    @SerialName("at") val at: List<Float> = emptyList(),
    @SerialName("text") val text: String = "",
    @SerialName("hanzi") val hanzi: Boolean = false,
    @SerialName("size") val size: Float = 0f,
    @SerialName("width") val width: Float = 0f,
    @SerialName("ink") val ink: String = "",
    @SerialName("glow") val glow: Boolean = false,
    @SerialName("good") val good: Boolean = false,
    @SerialName("turn") val turn: Float = 0f,
    @SerialName("back") val back: List<ShopLayerDto> = emptyList(),
    @SerialName("front") val front: List<ShopLayerDto> = emptyList(),
    @SerialName("area") val area: List<Float> = emptyList(),
    @SerialName("tip") val tip: List<Float> = emptyList(),
    @SerialName("path") val path: List<ShopStopDto> = emptyList(),
    @SerialName("steps") val steps: List<ShopStepDto> = emptyList(),
)

@Serializable
data class ShopStepDto(
    @SerialName("do") val act: String = "",
    @SerialName("at") val at: Float = 0f,
    @SerialName("lasts") val lasts: Float = 0.3f,
)

@Serializable
data class ShopStopDto(
    @SerialName("follow") val follow: String? = null,
    @SerialName("to") val to: List<Float>? = null,
    @SerialName("at") val at: Float? = null,
)
