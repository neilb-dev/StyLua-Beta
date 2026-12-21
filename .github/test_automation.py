import unittest
from pathlib import Path
from unittest.mock import patch
import tempfile

import beta
import propose


class Automation(unittest.TestCase):
    def test_versions(self):
        files = {p: Path(p).read_text() for p in ("Cargo.toml", "Cargo.lock")}
        old, new, changed = beta.bump(files)
        self.assertEqual(int(new.split(".")[-1]), int(old.split(".")[-1]) + 1)
        for p, data in changed.items():
            self.assertIn(f'name = "stylua"\nversion = "{new}"', data)

    def test_patch_policy(self):
        old = ('[[package]]\nname = "example"\nversion = "1.2.3"\n'
               'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
               f'checksum = "{"a"*64}"\n')
        new = old.replace("1.2.3", "1.2.4").replace("a"*64, "b"*64)
        self.assertTrue(beta.patch_only(old, new))
        for other in [old, new.replace("1.2.4", "1.3.0"), new.replace("1.2.4", "1.2.2"),
                      new + 'dependencies = ["extra"]', new + old]:
            self.assertFalse(beta.patch_only(old, other))
        self.assertFalse(beta.patch_only(old.replace("example", "full_moon"),
                                         new.replace("example", "full_moon")))

    def test_edits_stay_local(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d, "source")
            test = Path(d, "test")
            source.write_text(propose.SOURCE.read_text())
            test.write_text("")
            edit = dict(old="pub fn format_exported_type_declaration(", new="replacement",
                        test='#[test]\nfn example() { check("", ""); }')
            with patch.multiple(propose, SOURCE=source, TEST=test):
                with self.assertRaises(ValueError):
                    propose.apply(edit)
                propose.apply(dict(edit, old="fn format_export_token("))
                self.assertIn("replacement", source.read_text())
                self.assertEqual(test.read_text().strip(), edit["test"])


if __name__ == "__main__":
    unittest.main()
