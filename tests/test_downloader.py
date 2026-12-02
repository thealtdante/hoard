"""Unit tests verifying every frontend option routes cleanly to yt-dlp backend."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baixar.deps import DepResult, DepStatus
from baixar.deps.updater import _parse_ver_tuple
from baixar.downloader import (
    AdvancedOptions,
    DownloadRequest,
    build_command,
    count_batch_links,
    parse_progress_line,
)
from baixar.downloader.parser import format_batch_summary, humanize_ytdlp_error
from baixar.downloader.postprocess_rescue import rescue_completed_media


def _fake_deps(with_aria2: bool = True) -> dict[str, DepResult]:
    deps = {
        "yt-dlp": DepResult("yt-dlp", "yt-dlp", DepStatus.OK, True, "2026.1", "sistema", Path("yt-dlp")),
        "ffmpeg": DepResult("ffmpeg", "ffmpeg", DepStatus.OK, True, "7.0", "sistema", Path("ffmpeg")),
        "ffprobe": DepResult("ffprobe", "ffprobe", DepStatus.OK, True, "7.0", "sistema", Path("ffprobe")),
        "js_runtime": DepResult("js_runtime", "JS Runtime", DepStatus.OK, False, "node 22.0", "sistema", Path("/usr/bin/node")),
    }
    if with_aria2:
        deps["aria2"] = DepResult("aria2", "aria2", DepStatus.OK, False, "1.37", "sistema", Path("aria2c"))
    return deps


class TestCommandBuilder(unittest.TestCase):
    def test_video_quality_and_turbo_enabled(self) -> None:
        req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MP4",
            quality="1080p",
            output_dir=Path("Downloads"),
            turbo_enabled=True,
        )
        argv, _env = build_command(req, _fake_deps(with_aria2=True))
        self.assertIn("bv*+ba/b/best", argv)
        self.assertIn("res:1080,ext:mp4:m4a", argv)
        self.assertIn("--merge-output-format", argv)
        self.assertIn("mp4", argv)
        self.assertIn("http,https:aria2c", argv)
        self.assertIn("--no-playlist", argv)
        self.assertIn("--windows-filenames", argv)
        self.assertIn("--force-overwrites", argv)
        self.assertIn("%(title).100B [%(id)s 1080p].%(ext)s", argv)
        self.assertIn("--js-runtimes", argv)
        self.assertIn("node:/usr/bin/node", argv)

    def test_clip_disables_aria2_automatically(self) -> None:
        adv = AdvancedOptions(clip_start="00:15", clip_end="01:30")
        req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MKV",
            quality="best",
            output_dir=Path("Downloads"),
            turbo_enabled=True,
            advanced=adv,
        )
        argv, _env = build_command(req, _fake_deps(with_aria2=True))
        self.assertIn("--download-sections", argv)
        self.assertIn("*00:15-01:30", argv)
        self.assertIn("%(title).100B [%(id)s best 00-15_01-30].%(ext)s", argv)
        self.assertIn("--force-keyframes-at-cuts", argv)
        self.assertNotIn("http,https:aria2c", argv)
        self.assertNotIn("--embed-metadata", argv)
        self.assertNotIn("--embed-thumbnail", argv)

        fast_req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MKV",
            quality="best",
            output_dir=Path("Downloads"),
            turbo_enabled=True,
            advanced=AdvancedOptions(clip_start="00:15", clip_end="01:30", clip_precise=False),
        )
        fast_argv, _ = build_command(fast_req, _fake_deps(with_aria2=True))
        self.assertIn("--download-sections", fast_argv)
        self.assertNotIn("--force-keyframes-at-cuts", fast_argv)

    def test_audio_mp3_and_lossless_wav(self) -> None:
        req_mp3 = DownloadRequest(
            url="https://example.com/a",
            mode="audio",
            fmt="MP3",
            quality="320k",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
        )
        argv_mp3, _ = build_command(req_mp3, _fake_deps(with_aria2=False))
        self.assertIn("-x", argv_mp3)
        self.assertIn("mp3", argv_mp3)
        self.assertIn("320K", argv_mp3)
        self.assertIn("--embed-thumbnail", argv_mp3)

        req_wav = DownloadRequest(
            url="https://example.com/a",
            mode="audio",
            fmt="WAV",
            quality="24bit",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
        )
        argv_wav, _ = build_command(req_wav, _fake_deps(with_aria2=False))
        self.assertIn("wav", argv_wav)
        self.assertNotIn("--embed-thumbnail", argv_wav)
        self.assertIn("ExtractAudio:-ar 48000 -sample_fmt s32", argv_wav)

    def test_all_advanced_options_mapped(self) -> None:
        adv = AdvancedOptions(
            cookies_source="firefox",
            subtitles=True,
            subtitles_lang="pt",
            embed_metadata=True,
            sponsorblock=True,
            playlist_mode="all",
            playlist_items="1-3",
            codec_preset="compat",
            extra_args="--limit-rate 5M",
        )
        req = DownloadRequest(
            url="https://example.com/list",
            mode="video",
            fmt="MP4",
            quality="720p",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
            advanced=adv,
        )
        argv, _ = build_command(req, _fake_deps(with_aria2=False))
        self.assertIn("--cookies-from-browser", argv)
        self.assertIn("firefox", argv)
        self.assertIn("--write-subs", argv)
        self.assertIn("--embed-subs", argv)
        self.assertIn("--sponsorblock-remove", argv)
        self.assertIn("--yes-playlist", argv)
        self.assertIn("1-3", argv)
        self.assertIn("res:720,vcodec:h264,acodec:aac,ext:mp4:m4a", argv)
        self.assertIn("--limit-rate", argv)
        self.assertIn("5M", argv)

    def test_batch_txt_file_command_and_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            txt = Path(tmp) / "links.txt"
            txt.write_text(
                "# comentario\nhttps://example.com/1\n\nhttps://example.com/2\n",
                encoding="utf-8",
            )
            self.assertEqual(count_batch_links(txt), 2)

            req = DownloadRequest(
                url="",
                mode="audio",
                fmt="MP3",
                quality="320k",
                output_dir=Path(tmp),
                turbo_enabled=False,
                batch_file=txt,
            )
            argv, _ = build_command(req, _fake_deps(with_aria2=False))
            self.assertIn("--ignore-errors", argv)
            self.assertIn("--batch-file", argv)
            self.assertIn(str(txt), argv)

    def test_mov_remux_and_webm_skips_embed_subs(self) -> None:
        mov_req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MOV",
            quality="1080p",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
        )
        mov_argv, _ = build_command(mov_req, _fake_deps(with_aria2=False))
        self.assertIn("--remux-video", mov_argv)
        self.assertIn("mov", mov_argv)
        self.assertNotIn("--embed-thumbnail", mov_argv)

        webm_req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="WEBM",
            quality="1080p",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
            advanced=AdvancedOptions(subtitles=True, embed_subtitles=True),
        )
        webm_argv, _ = build_command(webm_req, _fake_deps(with_aria2=False))
        self.assertIn("--write-subs", webm_argv)
        self.assertNotIn("--embed-subs", webm_argv)

    def test_filename_presets_rate_limit_proxy_and_version_cmp(self) -> None:
        req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MP4",
            quality="1080p",
            output_dir=Path("Downloads"),
            turbo_enabled=False,
            filename_preset="title_only",
            rate_limit="5M",
            proxy_url="http://127.0.0.1:8080",
            temp_dir=Path("CacheWork"),
        )
        argv, _ = build_command(req, _fake_deps(with_aria2=False))
        self.assertIn("home:Downloads", argv)
        self.assertIn("temp:CacheWork", argv)
        self.assertIn("%(title).120B.%(ext)s", argv)
        self.assertIn("--limit-rate", argv)
        self.assertIn("5M", argv)
        self.assertIn("--proxy", argv)
        self.assertIn("http://127.0.0.1:8080", argv)
        self.assertIn("--impersonate", argv)
        self.assertEqual(argv[argv.index("--impersonate") + 1], "chrome")
        self.assertGreater(_parse_ver_tuple("2026.12.01"), _parse_ver_tuple("2026.11.23"))

        ff_req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MP4",
            quality="best",
            output_dir=Path("Downloads"),
            advanced=AdvancedOptions(cookies_source="firefox"),
        )
        ff_argv, _ = build_command(ff_req, _fake_deps(with_aria2=False))
        self.assertIn("--cookies-from-browser", ff_argv)
        self.assertIn("firefox", ff_argv)
        self.assertIn("--impersonate", ff_argv)
        idx = ff_argv.index("--impersonate")
        self.assertEqual(ff_argv[idx + 1], "firefox")

        import sys
        from unittest.mock import patch
        from baixar.downloader.command import _yt_dlp_python_cmd

        with patch.object(sys, "frozen", True, create=True):
            self.assertEqual(_yt_dlp_python_cmd(), [sys.executable, "--yt-dlp-cli"])

    def test_hls_concurrency_timeout_and_rescue_completed_media(self) -> None:
        turbo_req = DownloadRequest(
            url="https://example.com/v",
            mode="video",
            fmt="MP4",
            quality="best",
            output_dir=Path("Downloads"),
            turbo_enabled=True,
        )
        turbo_argv, _ = build_command(turbo_req, _fake_deps(with_aria2=True))
        idx = turbo_argv.index("--concurrent-fragments")
        self.assertEqual(turbo_argv[idx + 1], "12")
        self.assertIn("--socket-timeout", turbo_argv)
        self.assertIn("--fragment-retries", turbo_argv)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job_temp = root / "temp"
            out_dir = root / "out"
            job_temp.mkdir()
            media = job_temp / "Sample [123 best].mp4"
            media.write_bytes(b"mp4data")
            (job_temp / "Sample [123 best].mp4.part").write_bytes(b"partial")
            (job_temp / "Sample [123 best].avif").write_bytes(b"avif")

            rescued = rescue_completed_media(job_temp, out_dir, ffmpeg_path=None)
            self.assertEqual(rescued, "Sample [123 best].mp4")
            self.assertTrue((out_dir / "Sample [123 best].mp4").is_file())
            self.assertFalse((out_dir / "Sample [123 best].avif").exists())


class TestProgressParser(unittest.TestCase):
    def test_parses_ytdlp_and_aria2_progress(self) -> None:
        p1 = parse_progress_line("[download]  42.5% of 50.00MiB at 8.12MiB/s ETA 00:04")
        self.assertIsNotNone(p1)
        assert p1 is not None
        self.assertAlmostEqual(p1.percent or 0.0, 42.5)
        self.assertEqual(p1.speed, "8.12MiB/s")
        self.assertEqual(p1.eta, "00:04")

        p2 = parse_progress_line("[#a1b2c3 12MiB/50MiB(24%) CN:16 DL:9.4MiB ETA:4s]")
        self.assertIsNotNone(p2)
        assert p2 is not None
        self.assertAlmostEqual(p2.percent or 0.0, 24.0)
        self.assertEqual(p2.speed, "9.4MiB")
        self.assertEqual(p2.eta, "4s")

    def test_parses_ffmpeg_clip_progress(self) -> None:
        line = "frame=  342 fps= 68 q=28.0 size=    4352kB time=00:00:30.00 bitrate=2501.2kbits/s speed=2.84x"
        prog = parse_progress_line(line, clip_duration_sec=60.0)
        self.assertIsNotNone(prog)
        assert prog is not None
        self.assertAlmostEqual(prog.percent or 0.0, 50.0)
        self.assertIn("4352kB", prog.stage)
        self.assertEqual(prog.speed, "2.84x")

    def test_humanize_and_format_batch_summary(self) -> None:
        errs = [
            humanize_ytdlp_error("[vimeo] 56015672: Got HTTP Error 403 when using impersonate"),
            humanize_ytdlp_error("[Reddit] 6rrwyj: Account authentication is required."),
            humanize_ytdlp_error("[Bandcamp] test: Got client challenge webpage response"),
            humanize_ytdlp_error("[Rumble] x: HTTP Error 403: Forbidden"),
        ]
        self.assertEqual(errs[0], "vimeo: bloqueado (403)")
        self.assertEqual(errs[1], "reddit: requer login/cookies")
        self.assertEqual(errs[2], "bandcamp: bloqueio anti-bot")
        self.assertEqual(errs[3], "rumble: bloqueado (403)")
        summary = format_batch_summary(30, errs)
        self.assertIn("26/30 concluídos", summary)
        self.assertIn("4 falharam", summary)
        self.assertIn("reddit: requer login/cookies", summary)


if __name__ == "__main__":
    unittest.main()
