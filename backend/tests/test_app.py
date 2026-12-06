"""app.py 路由测试：用假的 model_analyzer 替换真实模型，不需要 masterwork_2 和权重。"""
import io
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock


def import_app(workdir, env=None):
    """在 workdir 下重新导入 app（导入时会在当前目录创建 uploads/），返回 (app 模块, 假 analyze)。"""
    fake = types.ModuleType("model_analyzer")
    fake.analyze = mock.Mock(side_effect=lambda name, path: {"track_name": name.split(".")[0], "rating": 4.0, "comment": "ok"})
    old_cwd = os.getcwd()
    os.chdir(workdir)
    try:
        with mock.patch.dict(sys.modules, {"model_analyzer": fake}), mock.patch.dict(os.environ, env or {}):
            if env is None or "CORS_ORIGINS" not in env:
                os.environ.pop("CORS_ORIGINS", None)
            sys.modules.pop("app", None)
            import app as app_module
            sys.modules.pop("app", None)
    finally:
        os.chdir(old_cwd)
    return app_module, fake.analyze


def upload(client, filename, content=b"abc", headers=None):
    return client.post(
        "/analyze",
        data={"musicFile": (io.BytesIO(content), filename)},
        content_type="multipart/form-data",
        headers=headers,
    )


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.workdir = os.path.join(self.tmp, "work", "deep")
        os.makedirs(self.workdir)
        self.uploads = os.path.join(self.workdir, "uploads")
        old_cwd = os.getcwd()
        os.chdir(self.workdir)
        self.addCleanup(os.chdir, old_cwd)
        self.app_module, self.analyze = import_app(self.workdir)
        self.client = self.app_module.app.test_client()

    def test_health(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"running", r.data)

    def test_missing_file(self):
        self.assertEqual(self.client.post("/analyze", data={}).status_code, 400)

    def test_empty_filename(self):
        self.assertEqual(upload(self.client, "", b"").status_code, 400)
        self.analyze.assert_not_called()

    def test_analyze_ok_and_cleanup(self):
        seen = []
        self.analyze.side_effect = lambda name, path: seen.append(os.path.exists(path)) or {"track_name": "song", "rating": 4.0, "comment": "ok"}
        r = upload(self.client, "song.mp3")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json(), {"track_name": "song", "rating": 4.0, "comment": "ok"})
        self.assertEqual(self.analyze.call_args[0][0], "song.mp3")
        self.assertEqual(seen, [True])
        self.assertEqual(os.listdir(self.uploads), [])

    def test_path_traversal_filename_stays_in_uploads(self):
        saved = []
        self.analyze.side_effect = lambda name, path: saved.append(os.path.realpath(path)) or {"track_name": "evil", "rating": 1.0, "comment": "ok"}
        r = upload(self.client, "../../evil.mp3")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(saved), 1)
        self.assertEqual(os.path.dirname(saved[0]), os.path.realpath(self.uploads))
        self.assertTrue(saved[0].endswith(".mp3"))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "evil.mp3")))

    def test_max_content_length_and_413_json(self):
        self.assertEqual(self.app_module.app.config["MAX_CONTENT_LENGTH"], 50 * 1024 * 1024)
        self.app_module.app.config["MAX_CONTENT_LENGTH"] = 1024
        r = upload(self.client, "song.mp3", b"x" * 2048)
        self.assertEqual(r.status_code, 413)
        body = r.get_json()
        self.assertIsInstance(body, dict)
        self.assertIn("error", body)
        self.analyze.assert_not_called()
        self.assertEqual(os.listdir(self.uploads), [])

    def test_audio_extension_whitelist(self):
        for bad_name in ("notes.txt", "malware.exe", "song.mp3.exe", "noext"):
            r = upload(self.client, bad_name, b"abc")
            self.assertEqual(r.status_code, 400, msg=bad_name)
            self.assertIn("error", r.get_json())
        self.analyze.assert_not_called()
        self.assertEqual(os.listdir(self.uploads), [])

        for ok_name in ("SONG.MP3", "track.WAV", "audio.flac", "clip.m4a", "voice.ogg"):
            r = upload(self.client, ok_name, b"abc")
            self.assertEqual(r.status_code, 200, msg=ok_name)

    def test_cors_default_allows_only_pages_origin(self):
        allowed = upload(self.client, "song.mp3", headers={"Origin": "https://qua-drant.github.io"})
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.headers.get("Access-Control-Allow-Origin"), "https://qua-drant.github.io")

        blocked = upload(self.client, "song.mp3", headers={"Origin": "https://evil.example.com"})
        self.assertEqual(blocked.status_code, 200)
        self.assertIsNone(blocked.headers.get("Access-Control-Allow-Origin"))

    def test_cors_env_multiple_origins(self):
        custom_app, _ = import_app(
            self.workdir,
            env={"CORS_ORIGINS": "https://app.example.com, http://localhost:5173/"},
        )
        custom_client = custom_app.app.test_client()

        r1 = upload(custom_client, "song.mp3", headers={"Origin": "https://app.example.com"})
        self.assertEqual(r1.headers.get("Access-Control-Allow-Origin"), "https://app.example.com")

        r2 = upload(custom_client, "song.mp3", headers={"Origin": "http://localhost:5173"})
        self.assertEqual(r2.headers.get("Access-Control-Allow-Origin"), "http://localhost:5173")

        r3 = upload(custom_client, "song.mp3", headers={"Origin": "https://qua-drant.github.io"})
        self.assertIsNone(r3.headers.get("Access-Control-Allow-Origin"))

    def test_upload_removed_when_analyze_raises(self):
        self.analyze.side_effect = RuntimeError("模型崩溃: /secret/weights.pt")
        with self.assertLogs(self.app_module.app.logger, level="ERROR") as logs:
            r = upload(self.client, "song.mp3")
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.get_json(), {"error": self.app_module.GENERIC_500_MESSAGE})
        self.assertNotIn("secret", r.get_data(as_text=True))
        self.assertNotIn("模型崩溃", r.get_data(as_text=True))
        self.assertIn("/secret/weights.pt", "\n".join(logs.output))
        self.assertEqual(os.listdir(self.uploads), [])

    def test_analyze_error_returns_500(self):
        self.analyze.side_effect = lambda name, path: {"error": "模型处理失败: CUDA internal stack"}
        with self.assertLogs(self.app_module.app.logger, level="ERROR") as logs:
            r = upload(self.client, "song.mp3")
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.get_json(), {"error": self.app_module.GENERIC_500_MESSAGE})
        self.assertNotIn("CUDA internal stack", r.get_data(as_text=True))
        self.assertIn("CUDA internal stack", "\n".join(logs.output))
        self.assertEqual(os.listdir(self.uploads), [])


if __name__ == "__main__":
    unittest.main()
