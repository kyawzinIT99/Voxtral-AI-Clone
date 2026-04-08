#!/usr/bin/env python3
"""
voice_clone.py — Local Voice Cloning via F5-TTS
=================================================
Runs F5-TTS locally on Mac M4 (MPS / CPU).
Takes a reference audio clip + text → outputs a cloned-voice MP3.
"""

import argparse
import os
import sys
import time
from pathlib import Path

# Fix empty PYTHONHASHSEED crashing subprocesses (e.g. Whisper downloading models)
if "PYTHONHASHSEED" in os.environ and not os.environ["PYTHONHASHSEED"]:
    del os.environ["PYTHONHASHSEED"]

# Provide rich output if available
try:
    from rich.console import Console
    console = Console()
    def info(msg):  console.print(f"[cyan]ℹ[/cyan]  {msg}")
    def ok(msg):    console.print(f"[green]✓[/green]  {msg}")
    def warn(msg):  console.print(f"[yellow]⚠[/yellow]  {msg}")
    def err(msg):   console.print(f"[red]✗[/red]  {msg}")
except ImportError:
    def info(msg):  print(f"[INFO]  {msg}")
    def ok(msg):    print(f"[OK]    {msg}")
    def warn(msg):  print(f"[WARN]  {msg}")
    def err(msg):   print(f"[ERR]   {msg}")

def get_device():
    import torch
    if torch.backends.mps.is_available():
        ok("MPS (Metal) backend active — M4 GPU acceleration ON")
        return "mps"
    warn("MPS not available — falling back to CPU (slower)")
    return "cpu"

def load_audio_as_wav(path: str, target_sr: int = 24000) -> str:
    return path

def waveform_to_mp3(audio_array, sample_rate: int, out_path: str):
    import tempfile
    import soundfile as sf
    from pydub import AudioSegment

    tmp_wav = tempfile.mktemp(suffix=".wav")
    sf.write(tmp_wav, audio_array, sample_rate)
    audio = AudioSegment.from_wav(tmp_wav)
    audio.export(out_path, format="mp3", bitrate="192k",
                 tags={"artist": "F5-TTS", "album": "Voice Clone"})
    if os.path.exists(tmp_wav):
        os.remove(tmp_wav)
    ok(f"Saved: {Path(out_path).name}  ({Path(out_path).stat().st_size // 1024} KB)")

def numpy_to_mp3(audio_array, sample_rate: int, out_path: str):
    waveform_to_mp3(audio_array, sample_rate, out_path)

_f5_tts = None

def load_voxtral(device: str, cache_dir: str = None):
    global _f5_tts
    if _f5_tts is not None:
        return _f5_tts, None

    info(f"Loading F5-TTS model on {device.upper()} (first run downloads weights)...")
    try:
        from f5_tts.api import F5TTS
    except ImportError:
        err("F5-TTS not installed. Run: pip install f5-tts torchvision torchaudio")
        sys.exit(1)

    _f5_tts = F5TTS(device=device)
    ok(f"F5-TTS Model loaded on {device.upper()}")
    return _f5_tts, None

def generate_speech(text: str, ref_wav_path: str, model, vocoder, device: str):
    wav, sr, spect = model.infer(
        ref_file=ref_wav_path,
        ref_text="",
        gen_text=text
    )
    return wav, sr

def clone_single(text: str, ref_path: str, out_path: str, device: str, cache_dir: str):
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    model, vocoder = load_voxtral(device, cache_dir)
    info(f"Generating: \"{text[:60]}{'...' if len(text)>60 else ''}\"")
    t0 = time.time()
    audio, sr = generate_speech(text, ref_path, model, vocoder, device)
    elapsed = time.time() - t0
    ok(f"Generated in {elapsed:.1f}s")
    waveform_to_mp3(audio, sr, out_path)

def clone_batch(lines_file: str, ref_path: str, out_dir: str, device: str, cache_dir: str):
    lines_path = Path(lines_file)
    if not lines_path.exists():
        err(f"Batch file not found: {lines_file}")
        sys.exit(1)
    lines = [l.strip() for l in lines_path.read_text().splitlines() if l.strip()]
    if not lines:
        err("Batch file is empty.")
        sys.exit(1)
    out_dir_path = Path(out_dir)
    out_dir_path.mkdir(parents=True, exist_ok=True)
    info(f"Batch mode: {len(lines)} lines → {out_dir}/")
    model, vocoder = load_voxtral(device, cache_dir)
    total_t = time.time()
    for i, text in enumerate(lines, start=1):
        out_path = str(out_dir_path / f"{i:03d}.mp3")
        info(f"[{i}/{len(lines)}] {text[:70]}{'...' if len(text)>70 else ''}")
        t0 = time.time()
        audio, sr = generate_speech(text, ref_path, model, vocoder, device)
        ok(f"  → Generated in {time.time()-t0:.1f}s")
        waveform_to_mp3(audio, sr, out_path)
    ok(f"\nAll {len(lines)} MP3s saved to: {out_dir}/")
    ok(f"Total time: {time.time()-total_t:.0f}s")

def main():
    parser = argparse.ArgumentParser(description="F5-TTS Voice Cloning (replaces Voxtral)")
    parser.add_argument("--ref", required=True, help="Ref audio file (MP3/WAV/M4A)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Text to synthesise")
    group.add_argument("--batch", help="Text file with one sentence per line")
    parser.add_argument("--out", default=None)
    parser.add_argument("--device", default="auto", choices=["auto", "mps", "cpu"])
    parser.add_argument("--cache-dir", default=None)
    parser.add_argument("--model", default="F5-TTS")
    args = parser.parse_args()
    device = get_device() if args.device == "auto" else args.device
    if args.text:
        out_path = args.out or f"output/{time.strftime('%Y%m%d_%H%M%S')}.mp3"
        clone_single(args.text, args.ref, out_path, device, args.cache_dir)
    else:
        out_dir = args.out or "output"
        clone_batch(args.batch, args.ref, out_dir, device, args.cache_dir)

if __name__ == "__main__":
    main()
