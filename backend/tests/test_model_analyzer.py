"""model_analyzer 测试：masterwork_2 不在仓库里，用假模块代替，只验证调用方式。"""
import sys
import types
import unittest
from unittest import mock


class ModelAnalyzerTest(unittest.TestCase):
    def setUp(self):
        self.extract = mock.Mock(return_value={"embedding": [0.1, 0.2]})
        self.inference_cls = mock.Mock()
        self.inference_cls.return_value.generate_reviews.return_value = ["好听"]
        self.scorer_cls = mock.Mock()
        self.scorer_cls.return_value.predict_score.return_value = 4.26
        modules = {
            "masterwork_2": types.ModuleType("masterwork_2"),
            "masterwork_2.extract_music": types.SimpleNamespace(extract_music_embedding=self.extract),
            "masterwork_2.infer_music_reviews": types.SimpleNamespace(MusicReviewInference=self.inference_cls),
            "masterwork_2.infer_music_score": types.SimpleNamespace(MusicReviewScorer=self.scorer_cls),
        }
        patcher = mock.patch.dict(sys.modules, modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules.pop("model_analyzer", None)
        import model_analyzer
        self.model_analyzer = model_analyzer

    def test_models_loaded_once_across_requests(self):
        first = self.model_analyzer.analyze("a.mp3", "uploads/x.mp3")
        second = self.model_analyzer.analyze("b.mp3", "uploads/y.mp3")
        self.assertEqual(first, {"track_name": "a", "rating": 4.3, "comment": "好听"})
        self.assertEqual(second["track_name"], "b")
        self.inference_cls.assert_called_once_with(weights_path=self.model_analyzer.REVIEW_MODEL_PATH)
        self.scorer_cls.assert_called_once_with(model_path=self.model_analyzer.SCORE_MODEL_PATH)
        self.assertEqual(self.inference_cls.return_value.generate_reviews.call_count, 2)

    def test_load_failure_returns_error_and_retries(self):
        self.inference_cls.side_effect = [RuntimeError("权重缺失"), mock.DEFAULT]
        self.assertIn("error", self.model_analyzer.analyze("a.mp3", "uploads/x.mp3"))
        self.assertNotIn("error", self.model_analyzer.analyze("a.mp3", "uploads/x.mp3"))
        self.assertEqual(self.inference_cls.call_count, 2)

    def test_unreadable_audio_returns_error(self):
        self.extract.return_value = None
        self.assertEqual(self.model_analyzer.analyze("a.mp3", "uploads/x.mp3"), {"error": "无法处理该音频文件。"})
        self.inference_cls.assert_not_called()


if __name__ == "__main__":
    unittest.main()
