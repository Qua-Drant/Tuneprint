# REFACTOR_REPORT：music-analyzer-backend

日期：2026-12-06｜分支：`refactor/auto-cleanup`（基于 `main` 的 `cf3748b`）

## 分类
纯练习，**建议归档**（2025-06 课程项目的 Flask 后端，0 星）。

## 检查级别
L2：`py_compile` 全部 .py，加 mock 掉 `model_analyzer` 的 Flask 路由测试（健康检查、缺文件、空文件名、正常上传并清理临时文件，共 5 项）。
检查脚本放在仓库外：`D:/01_Research/_repo-cleanup/_checks/backend_l2.py`，用 conda 环境 `WebApp`（Python 3.8、Flask 3.0.3）。
**未覆盖真实推理**：仓库缺 `masterwork_2/` 模块和 `weights/` 权重，模型部分无法运行。
基线结果：通过。

## 本次自动执行（最多 5 项）
1. 删除误提交的 `__pycache__/model_analyzer.cpython-38.pyc`
2. 新增 `.gitignore`（忽略 `__pycache__/`、`*.pyc`、`uploads/`、`weights/`）
3. `requirements.txt` 去掉 BOM：原文件是带 BOM 的 UTF-16LE，转为无 BOM 的 UTF-8，内容和版本号不变

## 高风险仅建议
1. **没有 LICENSE**：仓库公开但没有许可证。是否补由 Justin 决定，本次不自动添加。
2. **缺少核心代码和权重**：`model_analyzer.py:6-8` 导入的 `masterwork_2` 包和 `weights/best_model_new.pt`、`weights/final_model_score.pth` 都不在仓库里，克隆后无法运行；README 写的是 `masterwork_new`，与代码不一致。
3. **路径穿越**：`app.py:42` 直接 `os.path.join(UPLOAD_FOLDER, file.filename)`，文件名带 `../` 时可写到 uploads 之外。修法是用 `werkzeug.utils.secure_filename` 或随机文件名，本次不改。
4. **异常时临时文件不删**：`app.py:43-50` 的 `file.save` 之后若 `analyze` 抛异常，`os.remove` 不会执行；模型出错时返回的 JSON 状态码仍是 200。
5. `CORS(app)` 允许任意来源；`requirements.txt` 缺 numpy 等模型依赖。

## 建议
做完上面 3 项轻量清理后，仍建议在 GitHub 上归档；本地分支可不推送。

## 后续处理（2026-12-06，按 OPTIMIZATION_MENU 推送分支开 PR）
- 已补 MIT LICENSE；上面「高风险仅建议」第 2、3、4 项已修（README 写明缺模块和权重；随机文件名防路径穿越；finally 删临时文件，出错返回 500）。
- 依赖已拆成 `requirements.txt`（Web）与 `requirements-model.txt`（加 torch）；`masterwork_2` 自身依赖仍未列全。
- 检查改为仓库内 `tests/`，由 GitHub Actions 运行；CORS 限制来源本次未做。
