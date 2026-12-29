import unittest
import sys
from unittest.mock import patch

from app import MODEL_FEATURES, app


class AppDependencyTests(unittest.TestCase):
    def test_app_starts_without_pandas_and_reports_prediction_dependency(self):
        client = app.test_client()
        values = {name: "1" for name in MODEL_FEATURES}

        with patch.dict("sys.modules", {"pandas": None}):
            response = client.post("/ckd", data=values)

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"The prediction feature requires pandas", response.data)
        self.assertIn(sys.executable.encode(), response.data)
