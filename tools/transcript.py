"""Saves the transcript of a YouTube video with times, to help write a new step-by-step guide.

pip install youtube-transcript-api          (MIT, https://github.com/jdepoix/youtube-transcript-api)
python tools/transcript.py https://youtu.be/X0LIKuzce1U

It goes in transcripts/, which stays on this PC: the words belong to the person who made the video.
"""
import pathlib, re, sys
from youtube_transcript_api import YouTubeTranscriptApi

video = re.search(r"(?:v=|youtu\.be/|shorts/|^)([\w-]{11})(?![\w-])", sys.argv[1])[1]
out = pathlib.Path(__file__).parent.parent / "transcripts" / f"{video}.txt"
out.parent.mkdir(exist_ok=True)
lines = YouTubeTranscriptApi().fetch(video, languages=["en", "en-US", "en-GB"])
out.write_text("\n".join(f"{int(x.start) // 60}:{int(x.start) % 60:02d}  {x.text}" for x in lines) + "\n", encoding="utf-8")
print(len(lines), "lines in", out)
