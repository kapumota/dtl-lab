import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[5]
POST = ROOT / "scripts/research/paper1/postfreeze"


class ReleaseGuards(unittest.TestCase):
    def test_container_copies_repository_and_installs_tools(self):
        docker = (POST / "Dockerfile.experimental").read_text()
        self.assertIn("COPY . .", docker)
        ignore = (ROOT / ".dockerignore").read_text()
        for required in ("src", "scripts", "specs", "docs", "manuscript"):
            self.assertNotIn(required, ignore.splitlines())
        self.assertIn(".git", ignore.splitlines())
        self.assertIn("install_tools.sh", docker)
        self.assertIn('CMD ["make", "paper1-all"]', docker)

    def test_installer_uses_expected_campaign_hashes(self):
        installer = (POST / "install_tools.sh").read_text()
        environment = (POST / "environment.py").read_text()
        for digest in (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88",
            "6037cbeee0e8423c1c468447ed10f5fcf2f2743a2ffc39cb1c81f2905c0fdb9d",
            "6b8c1cb5bc93bedfc7c61435c4e1ab6e688a242dc702a394628d9a9801edb78d",
        ):
            self.assertIn(digest, installer)
            self.assertIn(digest, environment)
        self.assertIn("sha256sum", installer)

    def test_bibliography_has_no_internal_notes(self):
        sqj = ROOT / "manuscript/paper1/sqj"
        for path in sqj.glob("*.bib"):
            self.assertNotRegex(path.read_text().lower(), r"to be checked|pending|todo")

    def test_editorial_material_is_not_in_public_tree(self):
        self.assertFalse((ROOT / "docs/research/paper1/editorial").exists())


if __name__ == "__main__":
    unittest.main()
