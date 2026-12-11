import dataclasses
import os
import pathlib
import subprocess
import sys

import yaml
import yt_dlp
from pathvalidate import sanitize_filename


class Video:
    def __init__(
        self,
        url: str,
        title: str,
        video_formats: dict[str, VideoFormat],
        audio_formats: dict[str, AudioFormat],
    ):
        self.url = url
        self.title = title
        self.video_formats = video_formats
        self.audio_formats = audio_formats
        self.video_format_id = ""
        self.audio_format_id = ""
        self.is_download_subtitles = False

    def __str__(self) -> str:
        line = "=" * (len(self.title) + 10)
        return f"{line}\nTitle: {self.title}\nURL: {self.url}\nVideo Format: {self.video_formats.get(self.video_format_id, '! No video format selected yet')}\nAudio Format: {self.audio_formats.get(self.audio_format_id, '! No audio format selected yet')}\n{'English subtitles selected' if self.is_download_subtitles else 'No subtitles selected'}\n{line}"

    def select_video_format(self):
        formats_str = ""
        for format_id, video_format in self.video_formats.items():
            formats_str += f"[{format_id}]: {video_format}\n"
        print(self)
        selection = ""
        while selection not in self.video_formats:
            print(formats_str)
            selection = input("> ").lower().strip()
        self.video_format_id = selection

    def select_audio_format(self):
        formats_str = ""
        for format_id, audio_format in self.audio_formats.items():
            formats_str += f"[{format_id}]: {audio_format}\n"
        print(self)
        selection = ""
        while selection not in self.audio_formats:
            print(formats_str)
            selection = input("> ").lower().strip()
        self.audio_format_id = selection

    def toggle_download_subtitles(self):
        self.is_download_subtitles = not self.is_download_subtitles

    def download_video(self, config):
        assert self.video_format_id != ""
        assert self.audio_format_id != ""

        # create a directory for the video
        video_dir_path = pathlib.Path(config["download_path"], sanitize_filename(self.title))
        video_dir_path.mkdir(exist_ok=True)

        ydl_opts = {
            "paths": {
                # already guaranteed to be valid while loading the config
                "home": str(video_dir_path),
            },
            "format": f"{self.video_format_id}+{self.audio_format_id}",
            "outtmpl": "%(title)s.%(ext)s",
            "merge_output_format": config["video_ext"],
        }

        if self.is_download_subtitles:
            # manual subtitles
            ydl_opts["writesubtitles"] = True
            # auto generated captions (as fallback)
            ydl_opts["writeautomaticsubs"] = True
            # TODO: allow variable language via config
            ydl_opts["subtitleslangs"] = ["en.*"]
            # TODO: allow variable format via config
            ydl_opts["subtitlesformat"] = "srt"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore
            ydl.download(self.url)


@dataclasses.dataclass
class AudioFormat:
    format_id: str
    acodec: str
    bitrate: float
    language: str

    def __str__(self) -> str:
        return f"audio codec={self.acodec}, audio language={self.language}, bitrate={self.bitrate}"


@dataclasses.dataclass
class VideoFormat:
    format_id: str
    resolution: str
    fps: int
    vcodec: str
    # video_ext doesn't matter as ffmpeg can do any

    def __str__(self) -> str:
        return (
            f"resolution={self.resolution}, fps={self.fps}, video codec={self.vcodec}"
        )


def get_video_info(url: str):
    audio_formats: dict[str, AudioFormat] = {}
    video_formats: dict[str, VideoFormat] = {}

    with yt_dlp.YoutubeDL({}) as ydl:
        info = ydl.extract_info(url, download=False)

        title = info.get("title")
        assert title != None

        formats = info.get("formats")
        assert formats != None

        for format in formats:
            resolution = format["resolution"]
            # audio format
            if resolution == "audio only":
                if format.get("acodec") is None or format["acodec"] == "none" or format["language"] == "none":
                    continue

                audio_formats[format["format_id"]] = AudioFormat(
                    format_id=format["format_id"],
                    acodec=format["acodec"],
                    bitrate=format["abr"],
                    language=format["language"],
                )
            # video format
            else:
                if format["vcodec"] == "none":
                    continue

                video_formats[format["format_id"]] = VideoFormat(
                    format_id=format["format_id"],
                    resolution=format["resolution"],
                    fps=format["fps"],
                    vcodec=format["vcodec"],
                )

    return Video(
        url=url,
        title=title,
        video_formats=video_formats,
        audio_formats=audio_formats,
    )


def clear_terminal():
    command = "clear"  # mac os/linux
    if os.name == "nt":  # windows
        command = "cls"
    subprocess.run(command, shell=True, check=False)


def load_config() -> dict | None:
    with open("config.yaml", "r") as config_file:
        config = yaml.safe_load(config_file)

        # check download_path
        if "download_path" not in config:
            print("! download_path not found in config.yaml", file=sys.stderr)
            return None
        if config["download_path"] is None:
            print(
                "! download_path field cannot be empty in config.yaml", file=sys.stderr
            )
            return None
        if not pathlib.Path(config["download_path"]).exists():
            print(
                "! download_path in config.yaml does not exist in the filesystem",
                file=sys.stderr,
            )
            return None

        # check video_ext
        if "video_ext" not in config:
            print("! video_ext not found in config.yaml", file=sys.stderr)
            return None
        if config["video_ext"] is None:
            print("! video_ext field cannot be empty in config.yaml", file=sys.stderr)
            return None

        # TODO: check for valid video_exts

        return config


def main():
    config = load_config()
    if config is None:
        return 1

    url = input("Enter video URL; (type 'exit' to quit)\n> ").strip()
    if url.lower() == "exit":
        return 0
    video = get_video_info(url)

    finalised = False
    while not finalised:
        # get user input
        print(video)
        print("[0]. Download video")
        print("[1]. Change Video Format")
        print("[2]. Change Audio Format")
        print("[3]. Toggle Download Subtitles")
        print("[exit]. To exit")
        selection = input("> ").lower().strip()
        match selection:
            case "0":
                if video.audio_format_id == "" or video.video_format_id == "":
                    print("! Audio/Video format has not been selected", file=sys.stderr)
                    input("Press enter to continue")
                else:
                    finalised = True
            case "1":
                clear_terminal()
                video.select_video_format()
            case "2":
                clear_terminal()
                video.select_audio_format()
            case "3":
                clear_terminal()
                video.toggle_download_subtitles()
            case "exit":
                return 0
            case _:
                print("! Unknown input", file=sys.stderr)
                input("Press enter to continue")
        clear_terminal()

    video.download_video(config)

    input("Press enter to exit")


if __name__ == "__main__":
    main()
