"""Speaker / LED via AudioClient: TTS, WAV playback, volume, head LED.

  tts    : TtsMaker(text, speaker_id). Returns immediately -> we sleep --wait s.
           Official example uses Chinese + speaker_id 0; check Korean support on your firmware.
  wav    : play a 16 kHz / mono / 16-bit WAV (reuses example/g1/audio/wav.py).
           For Korean speech, generate a WAV with an external TTS and play it here.
  volume : get (no value) or set 0-100
  led    : R G B (0-255), e.g. green=speaking, blue=idle

Usage:
  python 05_audio.py <iface> tts "Hello, nice to meet you." [--speaker 0] [--wait 4]
  python 05_audio.py <iface> wav hello.wav
  python 05_audio.py <iface> volume [70]
  python 05_audio.py <iface> led 0 255 0
"""
import os
import sys
import time

from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient

from g1_common import base_parser, init_dds, check, EventLog

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "example", "g1", "audio"))
from wav import read_wav, play_pcm_stream  # noqa: E402

APP_NAME = "hci"


def main():
    p = base_parser("G1 audio / LED")
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tts"); t.add_argument("text"); t.add_argument("--speaker", type=int, default=0)
    t.add_argument("--wait", type=float, default=4.0)
    w = sub.add_parser("wav"); w.add_argument("path")
    v = sub.add_parser("volume"); v.add_argument("value", type=int, nargs="?")
    l = sub.add_parser("led")
    for c in "RGB":
        l.add_argument(c, type=int)
    args = p.parse_args()
    init_dds(args)

    audio = AudioClient(); audio.SetTimeout(10.0); audio.Init()
    log = EventLog("audio")

    if args.cmd == "tts":
        log.event("tts", text=args.text, speaker=args.speaker)
        check(audio.TtsMaker(args.text, args.speaker), "TtsMaker")
        time.sleep(args.wait)
    elif args.cmd == "wav":
        pcm, rate, ch, ok = read_wav(args.path)
        if not ok or rate != 16000 or ch != 1:
            raise SystemExit(f"Unsupported WAV (need 16 kHz mono 16-bit): ok={ok} rate={rate} ch={ch}")
        log.event("wav_start", path=args.path, seconds=round(len(pcm) / 32000, 2))
        try:
            play_pcm_stream(audio, pcm, APP_NAME)
        finally:
            audio.PlayStop(APP_NAME)
            log.event("wav_stop")
    elif args.cmd == "volume":
        if args.value is None:
            print("volume:", audio.GetVolume())
        else:
            log.event("set_volume", value=args.value)
            check(audio.SetVolume(max(0, min(100, args.value))), "SetVolume")
    elif args.cmd == "led":
        rgb = [max(0, min(255, x)) for x in (args.R, args.G, args.B)]
        log.event("led", rgb=rgb)
        check(audio.LedControl(*rgb), "LedControl")
    log.close()


if __name__ == "__main__":
    main()
