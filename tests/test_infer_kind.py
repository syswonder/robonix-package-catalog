import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_catalog


class InferKindTests(unittest.TestCase):
    def test_official_robonix_prefix(self) -> None:
        self.assertEqual(build_catalog.infer_kind("robonix.primitive.orbbec.camera", "package"), "primitive")
        self.assertEqual(build_catalog.infer_kind("robonix.service.mapping", "package"), "service")
        self.assertEqual(build_catalog.infer_kind("robonix.skill.explore", "package"), "skill")
        self.assertEqual(build_catalog.infer_kind("robonix.robot.unitree.go2", "robot"), "robot")

    def test_third_party_org_prefix(self) -> None:
        self.assertEqual(build_catalog.infer_kind("acme.primitive.rover.chassis", "package"), "primitive")
        self.assertEqual(build_catalog.infer_kind("acme.service.warehouse.inventory", "package"), "service")
        self.assertEqual(build_catalog.infer_kind("acme.skill.table_tidy", "package"), "skill")
        self.assertEqual(build_catalog.infer_kind("acme.robot.rover.v1", "robot"), "robot")

    def test_org_prefix_without_layer_falls_back_to_capabilities(self) -> None:
        self.assertEqual(
            build_catalog.infer_kind("acme.rover", "package", ["robonix/primitive/chassis/move"]),
            "primitive",
        )
        self.assertEqual(build_catalog.infer_kind("acme.rover", "package", []), "")


if __name__ == "__main__":
    unittest.main()
