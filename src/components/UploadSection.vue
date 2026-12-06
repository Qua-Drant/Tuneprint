<template>
  <div class="upload-section">
    <input type="file" @change="handleFileSelect" ref="fileInput" style="display: none;" accept="audio/*">
    <button @click="triggerFileInput" class="upload-button" :disabled="isLoading || disabled">
      <span v-if="!isLoading">选择音乐文件</span>
      <span v-else>分析中...</span>
    </button>
    <p v-if="selectedFileName" class="file-name">已选择: {{ selectedFileName }}</p>
  </div>
</template>

<script>
export default {
  props: {
    isLoading: { type: Boolean, default: false },
    disabled: { type: Boolean, default: false },
    selectedFileName: { type: String, default: '' },
  },
  emits: ['select'],
  methods: {
    triggerFileInput() {
      this.$refs.fileInput.value = '';
      this.$refs.fileInput.click();
    },

    handleFileSelect(event) {
      const file = event.target.files[0];
      if (file) this.$emit('select', file);
    },
  },
};
</script>
