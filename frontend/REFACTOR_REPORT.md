# REFACTOR_REPORT：music-analyzer-frontend

日期：2026-12-06｜分支：`refactor/auto-cleanup`（基于 `main` 的 `232687d`）

## 分类
纯练习，**建议归档**（2025-06 课程项目的 Vue 3 + Vite 前端，配套 music-analyzer-backend）。

## 检查级别
L1：`npm ci` + 只读 `npx eslint .`（不带 `--fix`）+ `vite build`。
检查脚本放在仓库外：`D:/01_Research/_repo-cleanup/_checks/frontend_l1.sh`（本机 Node v24.22.0、npm 11.19.1）。
基线结果：通过（eslint 0 问题，build 成功）。

## 本次自动执行（最多 5 项）
1. 删除 Vue 脚手架残留、代码里没有引用的文件：`src/components/` 下 HelloWorld、TheWelcome、WelcomeItem 和 5 个 icons 组件，以及 `src/assets/logo.svg`
2. `package.json` 新增只检查不改文件的脚本 `"lint:check": "eslint ."`（原 `lint` 带 `--fix` 会改文件，保留不动）

## 高风险仅建议
1. **没有 LICENSE**：仓库公开但没有许可证。是否补由 Justin 决定，本次不自动添加。
2. **绝不推送到 main**：`.github/workflows/deploy.yml` 在推送 main 时自动构建并强制覆盖 gh-pages（`force_orphan: true`）。本分支只在本地。
3. **后端地址写死且已失效**：`src/App.vue:149` 调用一个临时 ngrok 地址，线上 Demo 实际已无法分析；如要保留 Demo，应改成环境变量（`import.meta.env`）。
4. **workflow 版本过旧**：`actions/checkout@v3`、`setup-node@v3`、`peaceiris/actions-gh-pages@v3`、Node 18 均已过维护期；用的是 `npm install` 而不是 `npm ci`。升级属于改 CI，本次不做。
5. `package.json` 的 `name` 是 `music_analise`（拼写），README 链接的 Demo 地址依赖已失效后端。

## 建议
清理后仍建议在 GitHub 上归档；若想保留线上 Demo，先处理第 3 项。分支不推送。

## 后续处理（2026-12-06，按 OPTIMIZATION_MENU 推送分支开 PR）
- 已补 MIT LICENSE；上面「高风险仅建议」第 3、4、5 项已处理（后端地址改环境变量 VITE_API_BASE；deploy.yml 升级并改用 deploy-pages；package 名改正）。
- Vite `base` 改为 `/music-analyzer-frontend/`，修复改名后线上 Demo 白屏；App.vue 拆成 3 个组件；去掉 Google Fonts 外链。
- 新发现未修：生产构建里 `window.jsmediatags` 为空，读取封面功能从未生效（main 上同样如此）。
