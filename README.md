# Tuneprint · 声纹

上传一段音乐，由深度学习模型给出 AI 评论和星级评分。2025 年课程项目「音乐智能分析平台」的前端（Vue 3 + Vite）和后端（Flask）合并后的仓库。

**线上 Demo：<https://qua-drant.github.io/Tuneprint/>**（演示后端已下线，只能浏览界面）

## 目录结构

```
Tuneprint/
├── frontend/              # Vue 3 + Vite 前端，部署到 GitHub Pages
├── backend/               # Flask 后端：POST /analyze 上传音频并返回评论和评分
├── .github/workflows/
│   ├── frontend.yml       # 只在 frontend/ 变动时：lint、构建，main 上部署 Pages
│   └── backend.yml        # 只在 backend/ 变动时：语法检查和单元测试
└── LICENSE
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

[MIT](LICENSE)
