"""Selection and safety of the maintained Trial71 forecast command."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"Tools"))
import forecast


class ForecastArguments(unittest.TestCase):
    def test_default_matches_explicit_qb_rooms(self):
        output=forecast.PROG/"Build Output"/"unwritten-forecast-test.json"
        opts=["--paths","1","--output",str(output)]
        default=forecast.arguments(opts)
        self.assertEqual(default,forecast.arguments([*opts,"--profile","qb-rooms"]))
        self.assertEqual(forecast.PROFILES[default.profile],"qb_rooms")
        self.assertEqual(default.start_path,0)

    def test_complete_is_explicit(self):
        output=forecast.PROG/"Build Output"/"unwritten-forecast-test.json"
        args=forecast.arguments(["--output",str(output),"--profile","complete"])
        self.assertEqual(forecast.PROFILES[args.profile],"calibrated_joint")

    def test_cli_refuses_existing_path_and_invalid_scenarios(self):
        output=forecast.PROG/"Build Output"/"unwritten-forecast-test.json"
        for flags in (["--output",str(Path(forecast.__file__))],
                      ["--output",str(output),"--paths","0"],
                      ["--output",str(output),"--profile","unregistered"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                forecast.arguments(flags)
            self.assertEqual(error.exception.code,2)


if __name__=="__main__":
    unittest.main()
