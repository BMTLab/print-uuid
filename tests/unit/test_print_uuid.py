"""Test print-uuid.py through main(), which takes a command line and writes UUIDs."""

# The tests run on unittest, of the standard library alone, and their names state their rules.
# ruff: file-ignore[pytest-unittest-assertion, undocumented-public-method]

from __future__ import annotations

import contextlib
import io
import runpy
import unittest
from pathlib import Path

# The name of the script holds a hyphen, so no import statement can load it.
PRINT_UUID = runpy.run_path(str(Path(__file__).resolve().parents[2] / "print-uuid.py"))


def run_main(*arguments: str) -> tuple[int | str | None, str, str]:
    """Run main() on a command line, and take its status and output.

    Parameters
    ----------
    *arguments : str
        The command line without the program name.

    Returns
    -------
    tuple[int | str | None, str, str]
        The exit status, which SystemExit may give too, then stdout and stderr.
    """
    out = io.StringIO()
    err = io.StringIO()

    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status: int | str | None = PRINT_UUID["main"](list(arguments))
        except SystemExit as stopped:
            status = stopped.code

    return status, out.getvalue(), err.getvalue()


class PrintUuidTest(unittest.TestCase):
    """What print-uuid writes and returns for a command line."""

    def test_main_should_write_one_uuid_of_the_version_that_is_asked_for(self) -> None:
        # Arrange: a canonical UUID has its version at the start of the third group
        samples = [([], "4"), (["7"], "7"), (["v4"], "4"), (["v7"], "7")]

        for arguments, version in samples:
            with self.subTest(arguments=arguments):
                # Act
                status, out, err = run_main(*arguments)

                # Assert
                self.assertEqual((status, err, out[14]), (0, "", version))
                self.assertRegex(out, r"\A[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}\n\Z")

    # Regression: argparse ended a wrong command line with 2, and the README promises 1.
    def test_main_should_exit_with_a_usage_error_when_the_command_line_is_wrong(self) -> None:
        # Arrange: a version, a format and an option that do not exist, and a count of zero
        samples = [["5"], ["-f", "base64"], ["--bogus"], ["-c", "0"]]

        for arguments in samples:
            with self.subTest(arguments=arguments):
                # Act
                status, out, err = run_main(*arguments)

                # Assert
                self.assertEqual((status, out), (PRINT_UUID["EXIT_USAGE"], ""))
                self.assertIn("error", err.lower())

    # Regression: --upper wrote the prefix of a URN in capitals too, as URN:UUID:.
    def test_main_should_write_only_the_hex_digits_in_capitals_with_upper(self) -> None:
        # Arrange: the pattern of each format, with its digits in capitals
        digits = r"[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}"
        samples = [
            ("hex", digits),
            ("simple", r"[0-9A-F]{32}"),
            ("braced", r"\{" + digits + r"\}"),
            ("urn", "urn:uuid:" + digits),
        ]

        for style, pattern in samples:
            with self.subTest(style=style):
                # Act
                _, out, _ = run_main("--upper", "-f", style)

                # Assert
                self.assertRegex(out, rf"\A{pattern}\n\Z")

    # Regression: \\ before n, r, t or 0 gave a backslash and a control character.
    def test_main_should_read_each_escape_of_the_separator_once_from_the_left(self) -> None:
        # Arrange: each escape, the unknown \x, and \\ before a letter and before an escape
        samples = [
            (r"\n", "\n"),
            (r"\r", "\r"),
            (r"\t", "\t"),
            (r"\0", "\x00"),
            (r"\\", "\\"),
            (r"\\n", "\\n"),
            (r"\\\n", "\\\n"),
            (r"\x", "\\x"),
        ]

        for raw, separator in samples:
            with self.subTest(raw=raw):
                # Act: two UUIDs of 32 digits each, so the separator is what stands between
                _, out, _ = run_main("-c", "2", "-f", "simple", "-n", "-s", raw)

                # Assert
                self.assertEqual(out[32:-32], separator)


if __name__ == "__main__":
    unittest.main()
