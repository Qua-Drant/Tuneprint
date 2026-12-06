<template>
  <div class="result-card">
    <div class="card-content">
      <div class="info-section">
        <h2 class="track-title">🎧 {{ result.track_name }}</h2>
        <div class="rating">
          <span class="stars">{{ '★'.repeat(Math.round(result.rating)) }}{{ '☆'.repeat(5 - Math.round(result.rating)) }}</span>
          <span class="score">{{ result.rating.toFixed(1) }} / 5.0</span>
        </div>

        <audio
          v-if="audioUrl"
          :src="audioUrl"
          @play="isAudioPlaying = true"
          @pause="isAudioPlaying = false"
          @ended="isAudioPlaying = false"
          controls
          class="audio-player">
        </audio>

        <p class="comment">"{{ result.comment }}"</p>
      </div>

      <div class="cover-section">
        <div class="vinyl-wrapper">
          <img
            :src="albumArtUrl"
            alt="Album Cover"
            class="vinyl-cover"
            :class="{ 'playing': isAudioPlaying }"
          >
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  props: {
    result: { type: Object, required: true },
    audioUrl: { type: String, default: null },
    albumArtUrl: { type: String, required: true },
  },
  data() {
    return {
      isAudioPlaying: false,
    };
  },
};
</script>
