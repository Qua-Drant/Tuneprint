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
            sys.modules.pop("app", None)
            import app as app_module
            sys.modules.pop("app", None)
    finally:
        os.chdir(old_cwd)
    return app_module, fake.analyze


def upload(client, filename, content=b"abc"):
    return client.post("/analyze", data={"musicFile": (io.BytesIO(content), filename)}, content_type="multipart/form-data")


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

    def test_upload_removed_when_analyze_raises(self):
        self.analyze.side_effect = RuntimeError("模型崩溃")
        r = upload(self.client, "song.mp3")
        self.assertEqual(r.status_code, 500)
        self.assertEqual(os.listdir(self.uploads), [])

    def test_analyze_error_returns_500(self):
        self.analyze.side_effect = lambda name, path: {"error": "模型处理失败"}
        r = upload(self.client, "song.mp3")
        self.assertEqual(r.status_code, 500)
        self.assertEqual(r.get_json(), {"error": "模型处理失败"})
        self.assertEqual(os.listdir(self.uploads), [])


if __name__ == "__main__":
    unittest.main()
