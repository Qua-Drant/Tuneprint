# backend/app.py

import os
import re
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
import model_analyzer

app = Flask(__name__)
CORS(app)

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
    """只保留形如 .mp3 的扩展名，其余（含路径分隔符等）一律丢弃。"""
    suffix = os.path.splitext(filename)[1].lower()
    return suffix if re.fullmatch(r'\.[a-z0-9]{1,10}', suffix) else ''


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

    # 3. 用随机文件名保存，避免客户端文件名里的 ../ 写到 uploads 之外
    filepath = os.path.join(UPLOAD_FOLDER, uuid.uuid4().hex + _safe_suffix(file.filename))
    file.save(filepath)
    try:
        # 4. 调用核心分析逻辑，返回包含评分和评论（或 error）的字典
        analysis_result = model_analyzer.analyze(file.filename, filepath)
    finally:
        # 5. 无论分析成功与否都删掉临时文件
        os.remove(filepath)

    if 'error' in analysis_result:
        return jsonify(analysis_result), 500
    return jsonify(analysis_result)
