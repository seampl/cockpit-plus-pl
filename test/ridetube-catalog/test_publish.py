import unittest
from copy import deepcopy

from publish import combine


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.base = "https://github.com/example/media/releases/download/catalog"
        self.artifact = {"name": "media.tgz", "url": self.base + "/media.tgz",
                         "size": 1, "sha256": "a" * 64}
        self.entry = {"id": "jap_ridetube", "version": "1.0", "kind": "app",
                      "artifact": self.artifact}
        self.current = {"schema": 2, "components": [{"id": "cockpit", "version": "2.0"}]}
        self.upstream = {"schema": 2, "components": [self.entry, {"id": "optional-renderer", "version": "1.0"}]}
        self.pins = {"upstream": self.base, "assets": {"media.tgz": {"size": 1, "sha256": "a" * 64}},
                     "components": {"jap_ridetube": "1.0"}}

    def test_existing_unmodified(self):
        previous = deepcopy(self.current)
        result = combine(self.current, self.upstream, self.pins)
        self.assertEqual(self.current, previous)
        self.assertEqual(result["components"][0], previous["components"][0])
        self.assertEqual([x["id"] for x in result["components"]], ["cockpit", "jap_ridetube"])
        self.assertTrue(result["components"][1]["optional"])

    def test_duplicate_rejected(self):
        self.current["components"].append(self.entry)
        with self.assertRaises(ValueError):
            combine(self.current, self.upstream, self.pins)

    def test_wrong_hash_rejected(self):
        self.artifact["sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            combine(self.current, self.upstream, self.pins)

    def test_wrong_origin_rejected(self):
        self.artifact["url"] = "https://example.test/media.tgz"
        with self.assertRaises(ValueError):
            combine(self.current, self.upstream, self.pins)


if __name__ == "__main__":
    unittest.main()
