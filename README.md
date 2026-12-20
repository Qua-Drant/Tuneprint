# Tuneprint · 声纹

[![Online Demo](https://img.shields.io/badge/Online_Demo-GitHub_Pages-1DB954?logo=github)](https://qua-drant.github.io/Tuneprint/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-blue.svg)](LICENSE)

上传一段音乐，由基于 [MuQ-MuLan](https://github.com/tencent-ailab/MuQ) 音频-文本联合表征训练的深度学习模型给出星级评分与 AI 乐评。本项目为**中山大学 SGES 2025 机器学习课程作业**「音乐智能分析平台」的前端（Vue 3 + Vite）与后端（Flask）合并仓库。

**Tuneprint** is an AI-powered music rating and critique web application developed as a 2025 Machine Learning course project at SGES, Sun Yat-sen University. Given an uploaded audio track, it generates a star rating and a natural-language music review using custom downstream models built upon [MuQ-MuLan](https://github.com/tencent-ailab/MuQ) audio-text representations, combining a Vue 3 + Vite frontend with a Flask inference backend. While the live inference server is currently offline, you can preview built-in sample analyses directly in the [online demo](https://qua-drant.github.io/Tuneprint/).

**线上 Demo：<https://qua-drant.github.io/Tuneprint/>**（演示后端已下线，可在页面点击「查看示例结果」体验内置多风格评分与乐评）

| 深色主题 (Dark) | 浅色主题 (Light) |
| :---: | :---: |
| ![深色主题界面截图](frontend/docs/screenshots/dark.png) | ![浅色主题界面截图](frontend/docs/screenshots/light.png) |

## 目录结构

```
Tuneprint/
├── frontend/              # Vue 3 + Vite 前端，部署到 GitHub Pages
├── backend/               # Flask 后端：POST /analyze 上传音频并返回评论和评分
├── .github/workflows/
│   ├── frontend.yml       # 只在 frontend/ 变动时：lint、构建，main 上部署 Pages
│   └── backend.yml        # 只在 backend/ 变动时：语法检查和单元测试
└── LICENSE                # MITNC-1.0（MIT + NO CLAUDE License）
```

## 前端

需要 Node.js 20+。

```bash
cd frontend
npm ci
npm run dev          # 本地开发，默认 http://localhost:5173
npm run lint:check   # 只读检查
npm run build        # 产物在 frontend/dist，资源路径前缀 /Tuneprint/
```

后端地址通过构建时的环境变量 `VITE_API_BASE` 配置，详见 [frontend/README.md](frontend/README.md)。

## 后端

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows：venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -t . -v
```

> **注意：后端无法独立跑真实推理。** 模型代码 `masterwork_2/` 包和权重文件 `weights/best_model_new.pt`、`weights/final_model_score.pth` 都不在本仓库里；单元测试用假模型代替，可以独立运行。自备模型代码和权重后的启动方式和 API 见 [backend/README.md](backend/README.md)。

## 许可证

本项目采用源码可见（source-available）许可协议 [MITNC-1.0（MIT + NO CLAUDE License）](LICENSE)（`LicenseRef-MITNC-1.0`），详见 [LICENSE](LICENSE)。
