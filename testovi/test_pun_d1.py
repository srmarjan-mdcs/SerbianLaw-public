"""mcp/skripte/pun_d1.py: punjenje D1 u delovima uz Time Travel tačku povratka (wrangler je lažan)."""
import importlib.util
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("pun_d1", ROOT / "mcp" / "skripte" / "pun_d1.py")
pun_d1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pun_d1)

# lažni `npx wrangler …`: beleži argumente; `time-travel info` vraća bookmark; deo čije ime sadrži
# PADNI vraća grešku
LAZNI_NPX = """#!/bin/sh
echo "$@" >> "$LOG"
case "$*" in
  *"time-travel info"*) echo 'upozorenje pre JSON-a'; echo '{"bookmark": "00000085-0000024c-00004c6d-8e61117bf38d7adb71b934ebbf891683"}';;
  *PADNI*) exit 1;;
esac
exit 0
"""


@unittest.skipIf(os.name == "nt", "lažni npx je sh skripta")
class TestPunD1(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        npx = self.tmp / "npx"
        npx.write_text(LAZNI_NPX)
        npx.chmod(npx.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "log"
        self.env = mock.patch.dict(os.environ, {"PATH": f"{self.tmp}:{os.environ['PATH']}", "LOG": str(self.log),
                                                "GITHUB_STEP_SUMMARY": str(self.tmp / "summary")})
        self.env.start()
        self.build = mock.patch.object(pun_d1, "MCP", self.tmp)
        self.build.start()

    def tearDown(self):
        self.env.stop()
        self.build.stop()

    def sql(self, ime: str, naredbi: int = 30) -> Path:
        f = self.tmp / ime
        # ~40 KB po naredbi; sa --mb 1 to daje više delova
        f.write_text("DROP TABLE IF EXISTS t;\nCREATE TABLE t (x);\n" +
                     "".join(f"INSERT INTO t (x) VALUES\n('{'a' * 40_000}');\n" for _ in range(naredbi)))
        return f

    def pozivi(self) -> list[str]:
        return self.log.read_text().splitlines()

    def test_bookmark_pre_punjenja_pa_svi_delovi(self):
        f = self.sql("korpus.sql")
        self.assertEqual(pun_d1.main(["serbianlaw-korpus", str(f), "--remote", "--mb", "1"]), 0)
        p = self.pozivi()
        self.assertIn("time-travel info serbianlaw-korpus --json", p[0])
        delovi = [x for x in p if "d1 execute" in x]
        self.assertGreater(len(delovi), 1)
        self.assertTrue(all("--remote" in x and ".sql" in x for x in delovi))
        # delovi su redom i svaki počinje celom naredbom
        imena = [x.split("--file ")[1].split()[0] for x in delovi]
        self.assertEqual(imena, sorted(imena))
        for ime in imena:
            self.assertTrue(Path(ime).read_text().startswith(("DROP", "INSERT")))
        self.assertIn("--bookmark=00000085", (self.tmp / "summary").read_text())
        self.assertIn("time-travel restore", (self.tmp / "build" / "serbianlaw-korpus-povratak.txt").read_text())

    def test_greska_u_delu_vraca_bazu(self):
        f = self.sql("PADNI.sql", naredbi=5)
        self.assertEqual(pun_d1.main(["serbianlaw-korpus", str(f), "--remote", "--vrati-na-gresku"]), 1)
        p = self.pozivi()
        self.assertEqual(sum("d1 execute" in x for x in p), 1)  # deo se ne ponavlja
        self.assertIn("time-travel restore serbianlaw-korpus --bookmark=00000085", p[-1])

    def test_bez_bookmarka_nema_punjenja(self):
        (self.tmp / "npx").write_text("#!/bin/sh\necho \"$@\" >> \"$LOG\"\nexit 1\n")
        f = self.sql("korpus.sql", naredbi=2)
        with self.assertRaises(SystemExit):
            pun_d1.main(["serbianlaw-korpus", str(f), "--remote"])
        self.assertFalse(any("d1 execute" in x for x in self.pozivi()))

    def test_lokalno_bez_bookmarka(self):
        f = self.sql("korpus.sql", naredbi=2)
        self.assertEqual(pun_d1.main(["serbianlaw-korpus", str(f), "--lokalno"]), 0)
        p = self.pozivi()
        self.assertFalse(any("time-travel" in x for x in p))
        self.assertTrue(all("--env lokalno --local" in x for x in p))


if __name__ == "__main__":
    unittest.main()
