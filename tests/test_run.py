import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import clean_file_content as gen  # noqa: E402


def fake_command(writes=True):
    """Stand-in for clicast: succeed and, if asked, create the --output file."""
    def run(command, description):
        if writes and "--output" in command:
            Path(command[command.index("--output") + 1]).write_text("report")
        return True, ""
    return run


class RunTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old_cwd = os.getcwd()
        os.chdir(self.dir.name)
        env = Path(self.dir.name) / "unit.env"
        env.write_text("ENVIRO.NAME: UNIT\n")
        cfg = gen.VectorCastConfig(unit_name="unit", env_file=str(env), output_directory="out")
        with mock.patch.object(gen.ReportGenerator, "_get_vectorcast_directory", return_value="/vc"):
            self.g = gen.ReportGenerator(cfg)

    def tearDown(self):
        os.chdir(self.old_cwd)
        self.dir.cleanup()

    def test_all_reports_and_summary_written(self):
        with mock.patch.object(self.g, "execute_vectorcast_command", side_effect=fake_command()):
            self.assertTrue(self.g.run())

    def test_summary_write_failure_fails_run(self):
        with mock.patch.object(self.g, "execute_vectorcast_command", side_effect=fake_command()), \
             mock.patch.object(self.g, "generate_summary_report", return_value=False):
            self.assertFalse(self.g.run())

    def test_summary_returns_false_on_io_error(self):
        self.assertFalse(self.g.generate_summary_report(os.path.join(self.dir.name, "missing", "s.md")))

    def test_missing_output_file_fails_run(self):
        with mock.patch.object(self.g, "execute_vectorcast_command", side_effect=fake_command(writes=False)):
            self.assertFalse(self.g.run())

    def test_failed_command_fails_run(self):
        with mock.patch.object(self.g, "execute_vectorcast_command", return_value=(False, "timeout")):
            self.assertFalse(self.g.run())


if __name__ == "__main__":
    unittest.main()
