import unittest
from copy import deepcopy
from build import merge_catalog, PINS


class LocalCatalogTests(unittest.TestCase):
    def setUp(self):
        self.core = {"id": "id7_cockpit_plus", "version": "0.9.39", "artifact": {"url": "keep"}}
        self.app = {"id": "jap_ridetube", "version": "0.7.4", "requires": {"mgu-render": "0.6.11", "jap-ridetube-d": "0.5.15"}}
        self.svc = {"id": "jap-ridetube-d", "version": "0.5.15"}
        self.node = {"id": "jap-node22", "version": "22.23.4"}
        self.catalog = {"schema": 2, "components": [self.core, self.app, self.svc, self.node]}
        self.assets = {e["id"]: {"url": "owned", "sha256": "x"} for e in (self.app, self.svc, self.node)}

    def test_only_test_entries_updated(self):
        before = deepcopy(self.catalog)
        result = merge_catalog(self.catalog, self.assets)
        self.assertEqual(self.catalog, before)
        self.assertEqual(result["components"][0], self.core)
        self.assertEqual(result["components"][1]["version"], PINS["app_version"])
        self.assertEqual(result["components"][1]["requires"]["mgu-render"], "0.6.11")
        self.assertEqual(result["components"][1]["requires"]["jap-ridetube-d"], PINS["service_version"])
        self.assertTrue(all(e["artifact"]["url"] == "owned" for e in result["components"][1:]))

    def test_missing_component_rejected(self):
        self.catalog["components"].pop()
        with self.assertRaises(ValueError):
            merge_catalog(self.catalog, self.assets)

    def test_unexpected_version_rejected(self):
        self.app["version"] = "9.0.0"
        with self.assertRaises(ValueError):
            merge_catalog(self.catalog, self.assets)


if __name__ == "__main__":
    unittest.main()
