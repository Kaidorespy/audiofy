import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path


SOURCE = Path(__file__).parents[1] / "audiofy.pyw"
loader = importlib.machinery.SourceFileLoader("audiofy", str(SOURCE))
spec = importlib.util.spec_from_loader(loader.name, loader)
audiofy = importlib.util.module_from_spec(spec)
loader.exec_module(audiofy)


class OutputPathTests(unittest.TestCase):
    def test_uses_requested_extension_when_available(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "clip.mp4"
            self.assertEqual(audiofy.get_output_path(source, "mp3"), Path(directory) / "clip.mp3")

    def test_never_returns_same_format_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "song.wav"
            self.assertEqual(audiofy.get_output_path(source, "wav"), Path(directory) / "song (1).wav")

    def test_increments_past_existing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source = directory / "clip.mp4"
            (directory / "clip.mp3").touch()
            (directory / "clip (1).mp3").touch()
            self.assertEqual(audiofy.get_output_path(source, "mp3"), directory / "clip (2).mp3")


class DurationTests(unittest.TestCase):
    def test_formats_seconds_minutes_and_hours(self):
        self.assertEqual(audiofy.format_duration(9.6), "10s")
        self.assertEqual(audiofy.format_duration(125), "2m 05s")
        self.assertEqual(audiofy.format_duration(3725), "1h 02m")

    def test_formats_unknown_duration(self):
        self.assertEqual(audiofy.format_duration(-1), "--")


class CommandTests(unittest.TestCase):
    def test_mp3_uses_bitrate_and_never_overwrites(self):
        args = audiofy.build_ffmpeg_args("ffmpeg", "in.mp4", "out.mp3", "mp3", "256")
        self.assertIn("256k", args)
        self.assertIn("-n", args)
        self.assertNotIn("-y", args)

    def test_lossless_format_ignores_bitrate(self):
        args = audiofy.build_ffmpeg_args("ffmpeg", "in.mp4", "out.flac", "flac", "128")
        self.assertNotIn("128k", args)
        self.assertIn("-compression_level", args)

    def test_rejects_unknown_format(self):
        with self.assertRaises(ValueError):
            audiofy.build_ffmpeg_args("ffmpeg", "in", "out", "aac", "128")


if __name__ == "__main__":
    unittest.main()
