"""The staged runner must retain a virtual environment's interpreter identity."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.experiments.continue_learning import option_path


class ServingPathTests(unittest.TestCase):
    def test_venv_interpreter_keeps_its_packages_prefix(self):
        with tempfile.TemporaryDirectory(prefix="serving paths ") as temporary:
            environment = Path(temporary) / "environment"
            subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(environment)], check=True)
            executable = option_path("serving_python", environment / "bin/python")
            result = subprocess.check_output([str(executable), "-c", "import json,sys; print(json.dumps(sys.prefix))"], text=True)
            self.assertEqual(Path(json.loads(result)).resolve(), environment.resolve())


if __name__ == "__main__":
    unittest.main()
