# backend/app.py

import os
import re
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge
import model_analyzer

MAX_CONTENT_LENGTH = 50 * 1024 * 1024
DEFAULT_CORS_ORIGIN = 'https://qua-drant.github.io'
ALLOWED_AUDIO_EXTENSIONS = {
    '.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac', '.wma', '.opus', '.webm',
}
GENERIC_500_MESSAGE = '服务器内部错误，请稍后重试'


def _parse_cors_origins(raw_origins):
    """解析逗号分隔的允许跨域来源列表，默认仅允许 GitHub Pages 域名。"""
    if not raw_origins:
        return [DEFAULT_CORS_ORIGIN]
    origins = [item.strip().rstrip('/') for item in raw_origins.split(',') if item.strip()]
    return origins or [DEFAULT_CORS_ORIGIN]


app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
CORS(app, origins=_parse_cors_origins(os.environ.get('CORS_ORIGINS')))

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ===============================================================
# 【新增的诊断路由】
# 这是一个最简单的路由，用于测试服务器是否在正常运行。
# ===============================================================
@app.route('/')
def health_check():
    return "Backend is running!"

def _safe_suffix(filename):
    """提取小写扩展名并校验是否在允许的音频格式白名单内。"""
    suffix = os.path.splitext(filename)[1].lower()
    if re.fullmatch(r'\.[a-z0-9]{1,10}', suffix) and suffix in ALLOWED_AUDIO_EXTENSIONS:
        return suffix
    return ''


@app.errorhandler(413)
@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(err):
    return jsonify({"error": "上传文件过大，最大支持 50 MB"}), 413


@app.errorhandler(500)
def handle_internal_error(err):
    app.logger.error("未处理的服务器内部错误: %s", err)
    return jsonify({"error": GENERIC_500_MESSAGE}), 500


@app.route('/analyze', methods=['POST'])
def analyze_music():
    """
    接收上传的音乐文件，调用模型进行分析，并返回结果。
    """
    # 1. 检查是否有文件被上传
    if 'musicFile' not in request.files:
        return jsonify({"error": "没有文件部分"}), 400

    file = request.files['musicFile']

    # 2. 检查文件名是否为空
    if file.filename == '':
        return jsonify({"error": "未选择文件"}), 400

    # 3. 校验音频文件后缀白名单，并用随机文件名保存，避免路径穿越
    suffix = _safe_suffix(file.filename)
    if not suffix:
        return jsonify({"error": "不支持的音频文件格式"}), 400

    filepath = os.path.join(UPLOAD_FOLDER, uuid.uuid4().hex + suffix)
    file.save(filepath)
    try:
        # 4. 调用核心分析逻辑，返回包含评分和评论（或 error）的字典
        analysis_result = model_analyzer.analyze(file.filename, filepath)
    except Exception:
        app.logger.exception("调用模型分析音频时发生异常: filename=%s", file.filename)
        return jsonify({"error": GENERIC_500_MESSAGE}), 500
    finally:
        # 5. 无论分析成功与否都删掉临时文件
        if os.path.exists(filepath):
            os.remove(filepath)

    if 'error' in analysis_result:
        app.logger.error("模型分析失败: filename=%s, detail=%s", file.filename, analysis_result['error'])
        return jsonify({"error": GENERIC_500_MESSAGE}), 500
    return jsonify(analysis_result)
