<template>
  <div id="app-container" :class="theme === 'light' ? 'light-theme' : ''">
    <header class="spotify-header">
      <div class="header-content">
        <h1>Tuneprint · 声纹 ✨</h1>
        <p>上传你的音乐，即刻获得AI生成的评分与评论</p>
      </div>
      <ThemeSwitcher :theme="theme" @toggle="toggleTheme" />
    </header>

    <main class="content-area">
      <div v-if="!apiBase" class="backend-notice">
        <div class="backend-notice-header">
          <p class="backend-notice-text">演示后端已下线，当前无法上传实时分析。可点击右侧按钮预览内置示例效果，或自行部署后端并设置环境变量 VITE_API_BASE。</p>
          <button type="button" class="sample-toggle-button" @click="toggleSampleMode">
            {{ isSampleMode ? '收起示例结果' : '查看示例结果' }}
          </button>
        </div>
        <div v-if="isSampleMode" class="sample-tracks-bar" role="group" aria-label="切换示例曲目">
          <span class="sample-tracks-label">示例曲目：</span>
          <button
            v-for="(item, index) in sampleList"
            :key="item.id"
            type="button"
            class="sample-track-chip"
            :class="{ active: selectedSampleIndex === index }"
            @click="selectSample(index)"
          >
            {{ item.genre }} · {{ item.track_name }}
          </button>
        </div>
      </div>

      <UploadSection :is-loading="isLoading" :disabled="!apiBase" :selected-file-name="selectedFileName" @select="analyzeFile" />

      <div v-if="isLoading" class="loading-spinner"></div>

      <div v-if="error" class="error-message">
        <p>出错了: {{ error }}</p>
      </div>

      <div v-if="isSampleMode && result" class="sample-result-banner" role="status">
        <span class="sample-badge">示例结果</span>
        <span>当前展示为内置示例数据（{{ sampleList[selectedSampleIndex].genre }}），并非实时上传分析结果</span>
      </div>

      <ResultCard v-if="result" :result="result" :audio-url="musicObjectURL" :album-art-url="albumArtUrl" />
    </main>

    <footer class="app-footer">
      <p>中山大学 SGES 2025 机器学习课程作业</p>
      <p><strong>制作团队：王怡潇、冯昱嘉、蔡意娴、刘奕志、胡育诚</strong></p>
      <p>
        音乐分析技术基于 MuQ-MuLan 自训练模型 ·
        <a href="https://github.com/Qua-Drant/Tuneprint" target="_blank" rel="noopener noreferrer">GitHub 仓库</a>
      </p>
    </footer>

  </div>
</template>

<script>
import axios from 'axios';
// 经打包工具引入时，jsmediatags 走模块导出，不会挂到 window 上，要用默认导入
import jsmediatags from 'jsmediatags/dist/jsmediatags.min.js';

import placeholderImage from './assets/vinyl-placeholder.jpg';
import sampleResults from './data/sampleResults.json';
import ResultCard from './components/ResultCard.vue';
import ThemeSwitcher from './components/ThemeSwitcher.vue';
import UploadSection from './components/UploadSection.vue';
import { createCoverObjectUrl, replaceAlbumArtUrl, revokeIfBlobUrl } from './utils/albumArt';

// 后端地址来自构建时的环境变量，见 .env.example；为空表示没有可用的后端
const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/+$/, '');

export default {
  components: { ResultCard, ThemeSwitcher, UploadSection },
  data() {
    return {
      selectedFile: null,
      selectedFileName: '',
      result: null,
      isSampleMode: false,
      sampleList: sampleResults,
      selectedSampleIndex: 0,
      isLoading: false,
      error: null,
      apiBase: API_BASE,
      musicObjectURL: null,
      albumArtUrl: placeholderImage,
      isUnmounted: false,
      theme: 'dark',
    };
  },
  methods: {
    async analyzeFile(file) {
      this.selectedFile = file;
      this.isSampleMode = false;

      this.result = null;
      this.error = null;
      this.isLoading = true;
      this.selectedFileName = this.selectedFile.name;

      revokeIfBlobUrl(this.musicObjectURL);
      this.albumArtUrl = replaceAlbumArtUrl(this.albumArtUrl, null, placeholderImage);

      this.musicObjectURL = URL.createObjectURL(this.selectedFile);

      new jsmediatags.Reader(this.selectedFile)
        .setTagsToRead(['picture'])
        .read({
          onSuccess: (tag) => {
            const nextCoverUrl = createCoverObjectUrl(tag.tags.picture);
            if (!nextCoverUrl) return;
            // 标签里的图片数据可能是坏的：能显示才换上，否则保留默认封面
            const image = new Image();
            image.onerror = () => revokeIfBlobUrl(nextCoverUrl);
            image.onload = () => {
              if (this.isUnmounted || this.selectedFile !== file) {
                revokeIfBlobUrl(nextCoverUrl);
                return;
              }
              this.albumArtUrl = replaceAlbumArtUrl(this.albumArtUrl, nextCoverUrl, placeholderImage);
            };
            image.src = nextCoverUrl;
          },
          onError: (error) => {
            if (this.isUnmounted || this.selectedFile !== file) return;
            console.error('无法读取音频元数据:', error);
            this.albumArtUrl = replaceAlbumArtUrl(this.albumArtUrl, null, placeholderImage);
          }
        });

      const formData = new FormData();
      formData.append('musicFile', this.selectedFile);

      try {
        const response = await axios.post(`${this.apiBase}/analyze`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        });
        this.result = response.data;
      } catch (err) {
        this.error = err.response ? (err.response.data.error || '分析失败') : '演示后端已下线（无法连接到服务器）';
        console.error(err);
      } finally {
        this.isLoading = false;
      }
    },

  toggleTheme() {
    // 在 'dark' 和 'light' 之间切换
    this.theme = this.theme === 'dark' ? 'light' : 'dark';
    // 将用户的选择保存到 localStorage
    localStorage.setItem('theme', this.theme);
  },

  toggleSampleMode() {
    if (this.isSampleMode) {
      this.isSampleMode = false;
      this.result = null;
      return;
    }
    revokeIfBlobUrl(this.musicObjectURL);
    this.musicObjectURL = null;
    this.albumArtUrl = replaceAlbumArtUrl(this.albumArtUrl, null, placeholderImage);
    this.selectedFile = null;
    this.selectedFileName = '';
    this.error = null;
    this.isSampleMode = true;
    this.result = this.sampleList[this.selectedSampleIndex];
  },

  selectSample(index) {
    this.selectedSampleIndex = index;
    this.isSampleMode = true;
    this.result = this.sampleList[index];
  },
},

  mounted() {
    // 组件加载时，尝试从 localStorage 读取已保存的主题
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme) {
      this.theme = savedTheme;
    }
  },

  beforeUnmount() {
    this.isUnmounted = true;
    revokeIfBlobUrl(this.musicObjectURL);
    revokeIfBlobUrl(this.albumArtUrl);
  },
};
</script>

<style>
/* =================================================================
   CSS 变量定义
 ================================================================= */
:root {
  /* 深色模式 */
  --color-background: #121212;
  --color-surface: #181818;
  --color-card: #282828;
  --color-text-primary: #FFFFFF;
  --color-text-secondary: #b3b3b3;
  --color-accent: #1DB954;
  --color-accent-hover: #1ED760;
  --color-star: #f5b32a;
  --color-error-bg: rgba(255, 77, 77, 0.1);
  --color-error-text: #ff4d4d;
  --color-shadow: rgba(0, 0, 0, 0.5);
  --color-button-disabled: #535353;
  --color-player-bg: #333;
}

#app-container.light-theme {
  /* 浅色模式 */
  --color-background: #f4f4f4;
  --color-surface: #ffffff;
  --color-card: #ffffff;
  --color-text-primary: #000000;
  --color-text-secondary: #5f5f5f;
  --color-accent: #1DB954;
  --color-accent-hover: #1aa34a;
  --color-star: #f5b32a;
  --color-error-bg: rgba(220, 53, 69, 0.1);
  --color-error-text: #dc3545;
  --color-shadow: rgba(0, 0, 0, 0.1);
  --color-button-disabled: #bDBDBD;
  --color-player-bg: #E0E0E0;
}

/* =================================================================
   全局和布局样式
 ================================================================= */

body {
  color: var(--color-text-primary);
  font-family: Roboto, -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  margin: 0;
  padding: 0;
  transition: background-color 0.3s ease, color 0.3s ease;

  /* 动态渐变背景 */
  background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
  background-size: 400% 400%;
  animation: animate-gradient 15s ease infinite;
}

@keyframes animate-gradient {
  0% {
    background-position: 0% 50%;
  }
  50% {
    background-position: 100% 50%;
  }
  100% {
    background-position: 0% 50%;
  }
}


#app-container {
  width: 100%;
  min-height: 100vh;
  padding: 5vh 0;
  box-sizing: border-box;
  /* 半透明背景与毛玻璃效果 */
  background-color: rgba(18, 18, 18, 0.6);
  backdrop-filter: blur(10px);
  transition: background-color 0.3s ease;
}

#app-container.light-theme {
  background-color: rgba(255, 255, 255, 0.6);
}

.spotify-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 90%;
  margin-left: auto;
  margin-right: auto;
  padding: 0 2rem;
  box-sizing: border-box;
}

.content-area {
  width: 90%;
  margin-left: auto;
  margin-right: auto;
  margin-top: 4rem;
  padding: 0 2rem;
  box-sizing: border-box;
}

.spotify-header h1 {
  font-size: 2.5em;
  font-weight: 700;
  margin-bottom: 8px;
  letter-spacing: 0.03em;
  color: var(--color-text-primary);
}

.spotify-header p {
  line-height: 1.7;
  letter-spacing: 0.01em;
  color: var(--color-text-secondary);
}

/* =================================================================
   组件样式
 ================================================================= */
.theme-switcher { background: none; border: none; color: var(--color-text-secondary); cursor: pointer; padding: 8px; border-radius: 50%; display: flex; align-items: center; justify-content: center; transition: color 0.3s ease, background-color 0.3s ease; }
.theme-switcher:hover { color: var(--color-text-primary); background-color: var(--color-card); }
.upload-button { background-color: var(--color-accent); color: #ffffff; border: none; padding: 15px 30px; border-radius: 500px; font-size: 1em; font-weight: 700; cursor: pointer; transition: background-color 0.2s, transform 0.2s; }
.upload-button:hover { background-color: var(--color-accent-hover); transform: scale(1.05); }
.upload-button:disabled { background-color: var(--color-button-disabled); cursor: not-allowed; }
.file-name { color: var(--color-text-secondary); margin-top: 15px; font-size: 0.9em; }
.loading-spinner { border: 4px solid rgba(128, 128, 128, 0.2); border-left-color: var(--color-accent); border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 40px auto; }
@keyframes spin { to { transform: rotate(360deg); } }
.backend-notice { margin-bottom: 20px; color: var(--color-text-secondary); background-color: var(--color-card); padding: 14px 18px; border-radius: 8px; }
.backend-notice-header { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.backend-notice-text { margin: 0; flex: 1; min-width: 240px; line-height: 1.6; }
.sample-toggle-button { background-color: var(--color-accent); color: #ffffff; border: none; padding: 10px 20px; border-radius: 500px; font-size: 0.95em; font-weight: 700; cursor: pointer; white-space: nowrap; transition: background-color 0.2s, transform 0.2s; }
.sample-toggle-button:hover { background-color: var(--color-accent-hover); transform: scale(1.03); }
.sample-tracks-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; margin-top: 14px; padding-top: 12px; border-top: 1px solid rgba(128, 128, 128, 0.25); }
.sample-tracks-label { font-size: 0.9em; color: var(--color-text-secondary); }
.sample-track-chip { background: transparent; color: var(--color-text-primary); border: 1px solid rgba(128, 128, 128, 0.45); padding: 6px 14px; border-radius: 500px; font-size: 0.9em; cursor: pointer; transition: all 0.2s ease; }
.sample-track-chip:hover { border-color: var(--color-accent); color: var(--color-accent); }
.sample-track-chip.active { background-color: var(--color-accent); border-color: var(--color-accent); color: #ffffff; font-weight: 600; }
.sample-result-banner { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; margin-top: 32px; margin-bottom: -24px; padding: 10px 16px; border-radius: 8px; background-color: var(--color-card); border: 1px solid var(--color-accent); color: var(--color-text-primary); font-size: 0.95em; }
.sample-badge { display: inline-block; background-color: var(--color-accent); color: #ffffff; font-weight: 700; font-size: 0.85em; padding: 3px 10px; border-radius: 500px; letter-spacing: 0.04em; }
.error-message { margin-top: 20px; color: var(--color-error-text); background-color: var(--color-error-bg); padding: 15px; border-radius: 8px; }
.result-card { margin-top: 40px; background-color: var(--color-card); padding: 24px; border-radius: 8px; box-shadow: 0 4px 20px var(--color-shadow); transition: transform 0.3s ease, box-shadow 0.3s ease, background-color 0.3s ease; animation: slide-fade-in 0.6s ease-out; }
.result-card:hover { transform: translateY(-8px); box-shadow: 0 10px 30px var(--color-shadow), 0 0 25px var(--color-accent-hover); }
.card-content { display: flex; gap: 30px; align-items: center; }
.info-section { flex: 1; min-width: 0; }
.cover-section { flex-shrink: 0; }
@keyframes slide-fade-in { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.track-title { font-size: 1.8em; margin: 0 0 10px 0; color: var(--color-text-primary); }
.rating { display: flex; align-items: center; gap: 15px; margin-bottom: 20px; }
.stars { font-size: 1.5em; color: var(--color-star); }
.score { font-size: 1.2em; color: var(--color-text-secondary); }
.comment { font-size: 1.1em; line-height: 1.6; font-style: italic; color: var(--color-text-secondary); }
.audio-player { width: 100%; margin: 20px 0; }
audio::-webkit-media-controls-panel { background-color: var(--color-player-bg); }
audio::-webkit-media-controls-play-button { background-color: var(--color-accent); border-radius: 50%; }
audio::-webkit-media-controls-current-time-display, audio::-webkit-media-controls-time-remaining-display { color: var(--color-text-primary); }
.vinyl-wrapper { width: 200px; height: 200px; position: relative; }
.vinyl-cover { width: 100%; height: 100%; border-radius: 50%; object-fit: cover; box-shadow: 0 0 20px var(--color-shadow); animation-name: rotate-vinyl; animation-duration: 3s; animation-iteration-count: infinite; animation-timing-function: linear; animation-play-state: paused; }
.vinyl-cover::after { content: ''; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: 20px; height: 20px; background-color: var(--color-surface); border: 2px solid var(--color-player-bg); }
.vinyl-cover.playing { animation-play-state: running; }
@keyframes rotate-vinyl { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

/* =================================================================
   页脚样式
 ================================================================= */

.app-footer {
  width: 100%;
  text-align: center;
  margin-top: 6rem; /* 与上方内容拉开足够的距离 */
  padding: 2rem 0;
  color: var(--color-text-secondary);
  font-size: 0.85em; /* 使用稍小的字体 */
  opacity: 0.6; /* 让页脚信息更柔和，不那么显眼 */
}

.app-footer p {
  margin: 0.5rem 0; /* 为多行文本提供一些间距 */
  line-height: 1.5;
}

.app-footer a {
  color: var(--color-accent);
  font-weight: 600;
  padding: 0;
}

.app-footer a:hover {
  text-decoration: underline;
  background-color: transparent;
}

/* =================================================================
   响应式样式
 ================================================================= */
@media (max-width: 768px) {
  #app-container { padding: 2rem 0; }
  .spotify-header, .content-area { width: 100%; padding: 0 1rem; }
  .spotify-header { flex-direction: column; align-items: flex-start; gap: 1rem; }
  .spotify-header h1 { font-size: 2em; }
  .card-content { flex-direction: column; }
  .cover-section { margin-bottom: 20px; }
  .vinyl-wrapper { width: 180px; height: 180px; }
  .track-title { font-size: 1.5em; text-align: center; }
  .rating { justify-content: center; }
  .comment { text-align: center; }
}
</style>
