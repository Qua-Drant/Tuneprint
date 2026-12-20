# Tuneprint · 声纹 - 后端

本项目是 2025 年课程项目「音乐智能分析平台」的 Flask 后端：接收前端上传的音频文件，调用深度学习模型生成评论和评分，以 JSON 返回。前端见 [frontend/](../frontend)。

> **注意：克隆后无法独立跑出真实分析结果。**
> 模型代码 `masterwork_2/` 包和两个权重文件 `weights/best_model_new.pt`、`weights/final_model_score.pth` 都**不在仓库里**。仓库里只有 Web 层（`app.py`）和调用模型的胶水代码（`model_analyzer.py`）；单元测试用假模型代替，可以独立运行。

## 目录

| 文件 | 作用 |
|---|---|
| `app.py` | Flask 应用：`GET /` 健康检查，`POST /analyze` 上传并分析 |
| `model_analyzer.py` | 调用 `masterwork_2` 提取音频嵌入、生成评论、打分；两个模型在首次请求时加载一次 |
| `requirements.txt` | Web 层依赖（Flask、Flask-Cors、gunicorn） |
| `requirements-model.txt` | 真实推理依赖：Web 层依赖 + `torch==2.4.1`；`masterwork_2` 自身的其余依赖需按该模块补齐 |
| `tests/` | 单元测试，模型部分已 mock |

## 运行环境

- Python：本机用 3.8.20 实测通过，GitHub Actions 用 3.10 和 3.12 跑测试。
- 仅跑 Web 层和测试只需 `requirements.txt`；真实推理还需要 `requirements-model.txt`、`masterwork_2/` 和 `weights/`。

## 本地运行

```bash
git clone https://github.com/Qua-Drant/Tuneprint.git
cd Tuneprint/backend
python -m venv venv
source venv/bin/activate          # Windows：venv\Scripts\activate
pip install -r requirements.txt   # 只跑测试时用这个
python -m unittest discover -s tests -t . -v
```

真实推理（需要自备模型代码和权重）：

1. 把 `masterwork_2/` 包放到项目根目录，把两个权重文件放进 `weights/`。
2. `pip install -r requirements-model.txt`，并安装 `masterwork_2` 需要的其余依赖。
3. 启动服务：
   - 开发：`flask run --port=5000`
   - 部署：`gunicorn --bind 0.0.0.0:5000 --timeout 300 app:app`

上传的文件以随机文件名临时保存在运行目录下的 `uploads/`，分析结束（无论成功与否）后立即删除。

## API

### `GET /`

返回 `Backend is running!`，用于确认服务在线。

### `POST /analyze`

- 请求：`multipart/form-data`，字段 `musicFile` 为音频文件（支持 `.mp3`、`.wav`、`.flac`、`.ogg`、`.m4a`、`.aac`、`.wma`、`.opus`、`.webm`，单文件上限 50 MB）。
- 成功（200）：

  ```json
  {"track_name": "示例曲目", "rating": 4.5, "comment": "这是一段由 AI 生成的评论。"}
  ```

- 失败：`{"error": "错误描述"}`。缺少文件、文件名为空或格式不在白名单内返回 400；超过 50 MB 返回 413；模型处理失败返回通用提示文案（500），异常详情写入服务端日志。

调用示例：

```bash
curl -F "musicFile=@song.mp3" http://localhost:5000/analyze
```

## 跨域

使用 Flask-Cors，默认仅允许 `https://qua-drant.github.io` 访问；可通过环境变量 `CORS_ORIGINS` 配置允许的来源（多个来源用逗号分隔，例如 `CORS_ORIGINS=https://qua-drant.github.io,http://localhost:5173`）。

## 许可证

本项目采用源码可见（source-available）许可协议 [MITNC-1.0（MIT + NO CLAUDE License）](../LICENSE)（`LicenseRef-MITNC-1.0`），详见 [LICENSE](../LICENSE)。
