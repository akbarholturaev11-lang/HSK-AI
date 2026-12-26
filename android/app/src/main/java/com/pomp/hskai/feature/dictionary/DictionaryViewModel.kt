package com.pomp.hskai.feature.dictionary

import androidx.compose.ui.geometry.Offset
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.pomp.hskai.core.hanzi.CharacterStrokes
import com.pomp.hskai.core.audio.LessonAudioPlayer
import com.pomp.hskai.core.i18n.AppLanguage
import com.pomp.hskai.core.network.ApiError
import com.pomp.hskai.core.network.ApiResult
import com.pomp.hskai.data.repository.CharacterBreakdown
import com.pomp.hskai.data.repository.DictionaryInsightsSource
import com.pomp.hskai.data.repository.DictionaryRepository
import com.pomp.hskai.data.repository.DictionaryWord
import com.pomp.hskai.data.api.SavedWordsDto
import com.pomp.hskai.data.repository.SavedWordsSource
import com.pomp.hskai.data.repository.CourseRepository
import com.pomp.hskai.data.repository.ExampleSentence
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class DictionaryUiState(
    val isLoading: Boolean = true,
    val query: String = "",
    val versionFilter: String = "all",
    val levelFilter: String = "all",
    val words: List<DictionaryWord> = emptyList(),
    val total: Int = 0,
    val error: ApiError? = null,
    val selectedWord: DictionaryWord? = null,
    val characters: List<String> = emptyList(),
    val characterIndex: Int = 0,
    val strokes: CharacterStrokes = CharacterStrokes.EMPTY,
    val isStrokeLoading: Boolean = false,
    val strokeError: ApiError? = null,
    /** Null means full autoplay; otherwise it is the number of visible strokes. */
    val visibleStrokeCount: Int? = null,
    val replayKey: Int = 0,
    val isStrokePlaying: Boolean = false,
    val completedStrokeCount: Int = 0,
    val isAudioLoading: Boolean = false,
    val audioError: ApiError? = null,
    /** Real sentences using the selected word. */
    val examples: List<ExampleSentence> = emptyList(),
    /** What each character of the selected word is made of, in order. */
    val breakdowns: List<CharacterBreakdown> = emptyList(),
    val isInsightsLoading: Boolean = false,
    /** The handwriting practice, while it is open. */
    val writing: WritingUiState? = null,
    /** Entries last opened from a search, newest first; shown when the search box is focused. */
    val history: List<DictionaryWord> = emptyList(),
    /** Words kept with the star here and in Lenta, newest first; null while there is no star. */
    val saved: List<String>? = null,
    /** The list shows only those words, whatever the level filters say. */
    val savedOnly: Boolean = false,
    /** The star could not be kept; said once. */
    val savedError: ApiError? = null,
) {
    /** Nothing stored and nothing to show: the only true empty state. */
    val isUnavailable: Boolean get() = !isLoading && total == 0
    val currentCharacter: String? get() = characters.getOrNull(characterIndex)

    private val selectedIndex: Int get() = words.indexOfFirst { it.hanzi == selectedWord?.hanzi }
    val previousWord: DictionaryWord? get() = selectedIndex.takeIf { it > 0 }?.let { words[it - 1] }
    val nextWord: DictionaryWord? get() = selectedIndex.takeIf { it >= 0 }?.let { words.getOrNull(it + 1) }
    val hasNextCharacter: Boolean get() = characterIndex < characters.lastIndex

    /** Writing needs the brush's route, not only the finished shape. */
    val canWrite: Boolean get() = strokes.isNotEmpty() && strokes.medians.size == strokes.size
}

class DictionaryViewModel(
    private val repository: DictionaryRepository,
    private val courseRepository: CourseRepository,
    private val audioPlayer: LessonAudioPlayer,
    private val language: AppLanguage,
    private val insights: DictionaryInsightsSource? = null,
    private val readHistory: suspend () -> List<String> = { emptyList() },
    private val writeHistory: suspend (List<String>) -> Unit = {},
    private val savedWords: SavedWordsSource? = null,
) : ViewModel() {

    private val _state = MutableStateFlow(DictionaryUiState())
    val state: StateFlow<DictionaryUiState> = _state.asStateFlow()

    private var searchJob: Job? = null
    private var strokeJob: Job? = null
    private var audioJob: Job? = null
    private var insightJob: Job? = null
    private var roundJob: Job? = null

    /** Every entry by its characters, so the history can be shown in the current language. */
    private var entries: Map<String, DictionaryWord> = emptyMap()
    private var historyKeys: List<String> = emptyList()

    /** Saved words the dictionary itself does not have, described by the server. */
    private var described: Map<String, DictionaryWord> = emptyMap()

    /** Grows with every change of the star; an older answer of the server is dropped. */
    private var savedTurn = 0

    init {
        load()
    }

    fun load() {
        _state.update { it.copy(isLoading = true, error = null) }
        viewModelScope.launch {
            // The words on the device are shown first. The server is asked
            // afterwards and only replaces the list if it has a newer one, so
            // no connection — or a slow one — never holds the dictionary up.
            historyKeys = runCatching { readHistory() }.getOrDefault(emptyList())
            val stored = repository.prepare(language)
            if (stored > 0) {
                _state.update { it.copy(total = stored) }
                refreshEntries()
                runSearch(_state.value.query)
                _state.update { it.copy(isLoading = false) }
            }
            when (val result = repository.sync(language)) {
                is ApiResult.Success -> {
                    _state.update { it.copy(total = result.value) }
                    refreshEntries()
                    runSearch(_state.value.query)
                    _state.update { it.copy(isLoading = false) }
                }

                is ApiResult.Failure -> _state.update {
                    if (stored > 0) it.copy(isLoading = false)
                    else it.copy(isLoading = false, error = result.error)
                }
            }
        }
    }

    fun setActiveCourseLevel(level: String) {
        val normalized = level.trim().lowercase()
        val version = if (normalized.startsWith("nhsk")) "hsk30" else "hsk20"
        val levelFilter = when {
            normalized.startsWith("nhsk") -> {
                val band = normalized.filter { it.isDigit() }.toIntOrNull()?.coerceIn(1, 3) ?: 1
                "nhsk$band"
            }
            normalized.startsWith("hsk") -> {
                val band = normalized.filter { it.isDigit() }.toIntOrNull()?.coerceIn(1, 4) ?: 1
                "hsk$band"
            }
            else -> "hsk1"
        }
        val current = _state.value
        if (current.versionFilter == version && current.levelFilter == levelFilter) return
        _state.update { it.copy(versionFilter = version, levelFilter = levelFilter) }
        viewModelScope.launch { runSearch(_state.value.query) }
    }

    fun selectVersionFilter(filter: String) {
        if (filter !in VERSION_FILTERS) return
        val current = _state.value
        val nextLevel = when (filter) {
            "hsk20" -> current.levelFilter.takeIf { it in HSK20_LEVEL_FILTERS } ?: "all"
            "hsk30" -> current.levelFilter.takeIf { it in HSK30_LEVEL_FILTERS } ?: "all"
            else -> current.levelFilter
        }
        _state.update { it.copy(versionFilter = filter, levelFilter = nextLevel) }
        viewModelScope.launch { runSearch(_state.value.query) }
    }

    fun selectLevelFilter(filter: String) {
        if (filter !in LEVEL_FILTERS) return
        val compatible = when (_state.value.versionFilter) {
            "hsk20" -> filter in HSK20_LEVEL_FILTERS
            "hsk30" -> filter in HSK30_LEVEL_FILTERS
            else -> true
        }
        if (!compatible) return
        _state.update { it.copy(levelFilter = filter) }
        viewModelScope.launch { runSearch(_state.value.query) }
    }

    fun onQueryChange(query: String) {
        _state.update { it.copy(query = query) }
        searchJob?.cancel()
        searchJob = viewModelScope.launch {
            // Typing a word should not run a query per keystroke against a
            // 1200-row table; the last keystroke is the one that matters.
            delay(SEARCH_DEBOUNCE_MS)
            runSearch(query)
        }
    }

    /**
     * Opens an entry tapped in the list. One found by searching is what the
     * learner was looking for, so it goes into the history; one picked while
     * browsing the plain list does not.
     */
    fun openWord(word: DictionaryWord) {
        if (_state.value.query.isNotBlank()) addToHistory(word)
        showWord(word)
    }

    /** Opens an entry from the history, which moves it back to the top. */
    fun openRecent(word: DictionaryWord) {
        addToHistory(word)
        showWord(word)
    }

    /** Asked each time the dictionary opens, since a word may have been kept in Lenta or on another device. */
    fun syncSaved(open: Boolean) {
        val source = savedWords
        if (!open || source == null) {
            savedTurn += 1
            showSaved(null)
            return
        }
        val turn = ++savedTurn
        viewModelScope.launch {
            val answer = source.savedWords()
            if (turn == savedTurn && answer is ApiResult.Success) takeSaved(answer.value)
        }
    }

    fun toggleSavedOnly() {
        _state.update { it.copy(savedOnly = it.saved != null && !it.savedOnly) }
        viewModelScope.launch { runSearch(_state.value.query) }
    }

    /** The star of the open word: shown at once, and taken back when the server did not keep it. */
    fun keepWord() {
        val source = savedWords ?: return
        val before = _state.value.saved ?: return
        val word = _state.value.selectedWord ?: return
        val wanted = word.hanzi !in before
        val turn = ++savedTurn
        if (word.hanzi !in entries) described = described + (word.hanzi to word)
        showSaved(if (wanted) listOf(word.hanzi) + before else before - word.hanzi)
        viewModelScope.launch {
            val answer = source.save(word.hanzi, wanted)
            if (turn != savedTurn) return@launch
            when (answer) {
                is ApiResult.Success -> takeSaved(answer.value)
                is ApiResult.Failure -> {
                    showSaved(before)
                    _state.update { it.copy(savedError = answer.error) }
                }
            }
        }
    }

    fun savedErrorShown() = _state.update { it.copy(savedError = null) }

    private fun takeSaved(answer: SavedWordsDto) {
        described = answer.described.mapValues { (hanzi, note) ->
            DictionaryWord(hanzi, note.pinyin, note.meaning[language.backendCode].orEmpty(), level = "")
        }
        showSaved(answer.saved)
    }

    private fun showSaved(saved: List<String>?) {
        val listed = _state.value.savedOnly
        _state.update { it.copy(saved = saved, savedOnly = saved != null && it.savedOnly) }
        if (listed) viewModelScope.launch { runSearch(_state.value.query) }
    }

    private fun addToHistory(word: DictionaryWord) {
        historyKeys = DictionaryHistory.record(historyKeys, word.hanzi)
        publishHistory()
        val saved = historyKeys
        viewModelScope.launch { runCatching { writeHistory(saved) } }
    }

    private fun publishHistory() {
        _state.update { current -> current.copy(history = historyKeys.mapNotNull(entries::get)) }
    }

    private suspend fun refreshEntries() {
        entries = repository.search("").associateBy { it.hanzi }
        publishHistory()
    }

    private fun showWord(word: DictionaryWord) {
        val characters = word.hanzi.codePoints()
            .toArray()
            .map { String(Character.toChars(it)) }
            .filter { it.any(Char::isHanzi) }
        audioJob?.cancel()
        _state.update {
            it.copy(
                selectedWord = word,
                characters = characters,
                characterIndex = 0,
                strokes = CharacterStrokes.EMPTY,
                strokeError = null,
                visibleStrokeCount = null,
                examples = emptyList(),
                breakdowns = emptyList(),
                isInsightsLoading = insights != null,
                writing = null,
                isAudioLoading = false,
                isStrokePlaying = false,
                completedStrokeCount = 0,
            )
        }
        loadCurrentCharacter()
        loadInsights(word, characters)
    }

    fun previousWord() = moveWord(-1)
    fun nextWord() = moveWord(1)

    private fun moveWord(offset: Int) {
        val current = _state.value
        val next = if (offset < 0) current.previousWord else current.nextWord
        // Stepping through the list is browsing, not searching.
        next?.let(::showWord)
    }

    fun closeWord() {
        strokeJob?.cancel()
        audioJob?.cancel()
        insightJob?.cancel()
        roundJob?.cancel()
        audioPlayer.release()
        _state.update {
            it.copy(
                selectedWord = null,
                characters = emptyList(),
                strokes = CharacterStrokes.EMPTY,
                isStrokeLoading = false,
                isAudioLoading = false,
                isStrokePlaying = false,
                completedStrokeCount = 0,
                examples = emptyList(),
                breakdowns = emptyList(),
                isInsightsLoading = false,
                writing = null,
            )
        }
    }

    fun previousCharacter() = moveCharacter(-1)
    fun nextCharacter() = moveCharacter(1)

    private fun moveCharacter(offset: Int, thenWrite: Boolean = false) {
        val current = _state.value
        val next = (current.characterIndex + offset).coerceIn(0, current.characters.lastIndex)
        if (next == current.characterIndex) return
        _state.update {
            it.copy(
                characterIndex = next,
                visibleStrokeCount = null,
                writing = null,
                isStrokePlaying = true,
                completedStrokeCount = 0,
                replayKey = it.replayKey + 1,
            )
        }
        loadCurrentCharacter(thenWrite)
    }

    /** Writes the character stroke by stroke in the big card. */
    fun playStrokeOrder() {
        if (_state.value.strokes.isEmpty()) return
        _state.update {
            it.copy(
                visibleStrokeCount = null,
                replayKey = it.replayKey + 1,
                isStrokePlaying = true,
                completedStrokeCount = 0,
            )
        }
    }

    fun toggleStrokePlayback() {
        val current = _state.value
        if (current.isStrokePlaying) {
            pauseStrokePlayback()
        } else if (current.strokes.isNotEmpty()) {
            if (current.completedStrokeCount >= current.strokes.size) {
                playStrokeOrder()
            } else {
                _state.update { it.copy(visibleStrokeCount = null, isStrokePlaying = true) }
            }
        }
    }

    fun pauseStrokePlayback() {
        _state.update { it.copy(isStrokePlaying = false) }
    }

    fun previousStroke() = stepStroke(-1)

    fun nextStroke() = stepStroke(1)

    private fun stepStroke(offset: Int) {
        val current = _state.value
        if (current.strokes.isEmpty()) return
        val next = (current.completedStrokeCount + offset).coerceIn(0, current.strokes.size)
        _state.update {
            it.copy(
                visibleStrokeCount = next,
                isStrokePlaying = false,
                completedStrokeCount = next,
            )
        }
    }

    fun onStrokeComplete(count: Int) {
        _state.update { current ->
            if (current.isStrokePlaying) current.copy(completedStrokeCount = count) else current
        }
    }

    fun onStrokeAnimationFinished() {
        _state.update { it.copy(isStrokePlaying = false) }
    }

    private fun loadCurrentCharacter(thenWrite: Boolean = false) {
        val character = _state.value.currentCharacter ?: return
        strokeJob?.cancel()
        _state.update {
            it.copy(isStrokeLoading = true, strokes = CharacterStrokes.EMPTY, strokeError = null)
        }
        strokeJob = viewModelScope.launch {
            when (val result = courseRepository.strokes(character)) {
                is ApiResult.Failure -> _state.update {
                    it.copy(isStrokeLoading = false, strokeError = result.error, isStrokePlaying = false)
                }
                is ApiResult.Success -> {
                    _state.update {
                        it.copy(
                            isStrokeLoading = false,
                            strokes = result.value,
                            // The card shows the finished character; the
                            // stroke order plays when it is asked for.
                            visibleStrokeCount = if (it.isStrokePlaying) null else result.value.size,
                            completedStrokeCount = if (it.isStrokePlaying) 0 else result.value.size,
                        )
                    }
                    if (thenWrite) startWriting()
                }
            }
        }
    }

    private fun loadInsights(word: DictionaryWord, characters: List<String>) {
        val source = insights ?: return
        insightJob?.cancel()
        insightJob = viewModelScope.launch {
            val examples = source.examples(word.hanzi, language)
            val breakdowns = characters.distinct().mapNotNull { source.breakdown(it, language) }
            _state.update {
                if (it.selectedWord?.hanzi != word.hanzi) it
                else it.copy(
                    examples = examples,
                    breakdowns = breakdowns,
                    isInsightsLoading = false,
                )
            }
        }
    }

    fun playAudio() {
        val text = _state.value.selectedWord?.hanzi.orEmpty()
        if (text.isBlank() || _state.value.isAudioLoading) return
        audioJob?.cancel()
        _state.update { it.copy(isAudioLoading = true, audioError = null) }
        audioJob = viewModelScope.launch {
            when (val result = courseRepository.ttsAudio(text)) {
                is ApiResult.Failure -> _state.update {
                    it.copy(isAudioLoading = false, audioError = result.error)
                }
                is ApiResult.Success -> runCatching { audioPlayer.play(result.value) }.fold(
                    onSuccess = { _state.update { it.copy(isAudioLoading = false) } },
                    onFailure = { _state.update { it.copy(isAudioLoading = false, audioError = ApiError.Unknown) } },
                )
            }
        }
    }

    // --- handwriting practice ---

    fun startWriting() {
        val current = _state.value
        val character = current.currentCharacter ?: return
        if (!current.canWrite) return
        roundJob?.cancel()
        _state.update { it.copy(writing = HanziWriting.start(character, current.strokes)) }
    }

    fun closeWriting() {
        roundJob?.cancel()
        _state.update { it.copy(writing = null) }
    }

    fun playWritingDemoAgain() = updateWriting(HanziWriting::playDemoAgain)
    fun beginWriting() = updateWriting(HanziWriting::beginWriting)
    fun showWritingHint() = updateWriting(HanziWriting::hint)
    fun restartWritingRound() = updateWriting(HanziWriting::restartRound)
    fun writeAgain() = updateWriting(HanziWriting::again)

    /** [points] are in the character's grid, as the writing canvas reports them. */
    fun submitWritingStroke(points: List<Offset>) {
        updateWriting { HanziWriting.submitStroke(it, points) }
        val writing = _state.value.writing ?: return
        if (!writing.isRoundComplete) return
        roundJob?.cancel()
        roundJob = viewModelScope.launch {
            // The finished character stays on screen for a beat before the
            // next round clears it; otherwise the last stroke never shows.
            delay(ROUND_PAUSE_MS)
            updateWriting(HanziWriting::nextRound)
        }
    }

    /** From the finished practice straight to the word's next character. */
    fun writeNextCharacter() {
        if (!_state.value.hasNextCharacter) return
        roundJob?.cancel()
        moveCharacter(1, thenWrite = true)
    }

    private fun updateWriting(change: (WritingUiState) -> WritingUiState) {
        _state.update { current -> current.writing?.let { current.copy(writing = change(it)) } ?: current }
    }

    private suspend fun runSearch(query: String) {
        val current = _state.value
        val found = repository.search(query)
        val results = if (current.savedOnly) {
            val known = found.associateBy { it.hanzi }
            current.saved.orEmpty().mapNotNull { hanzi ->
                known[hanzi] ?: described[hanzi]?.takeIf { hanzi !in entries && it.has(query) }
            }
        } else found.filter { word ->
            dictionaryWordMatches(
                word = word,
                versionFilter = current.versionFilter,
                levelFilter = current.levelFilter,
            )
        }
        _state.update {
            // A slow old Room query must not overwrite a newer filter/search.
            if (it.query == query && it.versionFilter == current.versionFilter && it.levelFilter == current.levelFilter &&
                it.savedOnly == current.savedOnly && (!it.savedOnly || it.saved == current.saved)
            ) {
                it.copy(words = results)
            } else it
        }
    }

    class Factory(
        private val repository: DictionaryRepository,
        private val courseRepository: CourseRepository,
        private val audioPlayer: LessonAudioPlayer,
        private val language: AppLanguage,
        private val insights: DictionaryInsightsSource? = null,
        private val readHistory: suspend () -> List<String> = { emptyList() },
        private val writeHistory: suspend (List<String>) -> Unit = {},
        private val savedWords: SavedWordsSource? = null,
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            DictionaryViewModel(
                repository,
                courseRepository,
                audioPlayer,
                language,
                insights,
                readHistory,
                writeHistory,
                savedWords,
            ) as T
    }

    override fun onCleared() {
        audioPlayer.release()
        super.onCleared()
    }

    private companion object {
        const val SEARCH_DEBOUNCE_MS = 180L
        const val ROUND_PAUSE_MS = 650L
        val VERSION_FILTERS = setOf("all", "hsk20", "hsk30")
        val HSK20_LEVEL_FILTERS = setOf("all", "hsk1", "hsk2", "hsk3", "hsk4")
        val HSK30_LEVEL_FILTERS = setOf("all", "nhsk1", "nhsk2", "nhsk3")
        val LEVEL_FILTERS = HSK20_LEVEL_FILTERS + HSK30_LEVEL_FILTERS
    }
}

private fun DictionaryWord.has(query: String): Boolean {
    val asked = query.trim()
    return listOf(hanzi, pinyin, meaning).any { it.contains(asked, ignoreCase = true) }
}

internal fun dictionaryWordMatches(
    word: DictionaryWord,
    versionFilter: String,
    levelFilter: String,
): Boolean {
    if (versionFilter == "hsk20" && levelFilter.startsWith("nhsk")) return false
    if (versionFilter == "hsk30" && levelFilter.startsWith("hsk")) return false
    val tags = dictionaryLevelTags(word.level)
    val versionMatches = when (versionFilter) {
        "hsk20" -> tags.any { it.startsWith("HSK") }
        "hsk30" -> tags.any { it.startsWith("N") }
        else -> true
    }
    if (!versionMatches) return false
    return when (levelFilter) {
        "hsk1", "hsk2", "hsk3", "hsk4" -> levelFilter.uppercase() in tags
        "nhsk1", "nhsk2", "nhsk3" -> "N" + levelFilter.takeLast(1) in tags
        else -> true
    }
}

/** Project membership tags onto the selected course version for list/detail badges. */
internal fun dictionaryLevelLabel(level: String, versionFilter: String = "all", levelFilter: String = "all"): String {
    val tags = dictionaryLevelTags(level)
    val visible = when {
        versionFilter == "hsk20" || (versionFilter == "all" && levelFilter.startsWith("hsk")) -> tags.filter { it.startsWith("HSK") }
        versionFilter == "hsk30" || (versionFilter == "all" && levelFilter.startsWith("nhsk")) -> tags.filter { it.startsWith("N") }
        else -> tags
    }
    return visible.joinToString(" · ") { if (it.startsWith("N")) "$it (3.0)" else it }
}

// HSK4 has two authored parts; both are membership in the same HSK band.
private val DICTIONARY_LEVEL_TAG = Regex("^(HSK[1-4]|N[1-3])(?:\\s*\\([^)]*\\))?$")
private fun dictionaryLevelTags(level: String): List<String> = level.split('|').mapNotNull {
    DICTIONARY_LEVEL_TAG.matchEntire(it.trim().uppercase())?.groupValues?.get(1)
}.distinct()

private fun Char.isHanzi(): Boolean = this in '一'..'鿿'
