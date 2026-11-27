import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('pages_artifact', Path(__file__).with_name('wait-pages-artifact.py'))
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class PagesArtifactTests(unittest.TestCase):
    def test_waits_for_exact_artifact_after_initial_missing_metadata(self):
        correct = {'id': 123, 'name': 'github-pages', 'expired': False, 'size_in_bytes': 500}
        values = iter([{'artifacts': []}, {'artifacts': [{**correct, 'id': 456}]}, {'artifacts': [correct]}])
        pauses = []
        self.assertTrue(catalog.wait(lambda: next(values), 123, pauses.append))
        self.assertEqual(pauses, [2, 2, 2])
        for edit in [{'expired': True}, {'size_in_bytes': 0}, {'name': 'other'}]:
            self.assertFalse(catalog.ready({'artifacts': [{**correct, **edit}]}, 123))

    def test_unavailable_catalog_is_bounded_and_does_not_publish(self):
        pauses = []
        def unavailable():
            raise OSError('synthetic_network_failure')
        self.assertFalse(catalog.wait(unavailable, 123, pauses.append))
        self.assertEqual(len(pauses), 12)
