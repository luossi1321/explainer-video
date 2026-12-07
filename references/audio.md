# Narration, music and mixing (optional stage)

Picture and sound are produced separately. At the end only the audio track is replaced; the picture is not re-rendered. The approach below has been validated. The specific tools can be swapped, but the principles stay the same.

## 1. Narration

**Choosing a voice**
- Have 3–5 candidate voices read the same sample sentence, and let the user choose.
- Once chosen, use the selected sample as the reference and clone-generate each line, so the whole film has a consistent voice.
- Validated local setup: Qwen3-TTS 1.7B, Apache-2.0, run on Apple Silicon through `mlx-audio`. The model is about 11 GB and is cached in `~/.cache/huggingface`. On other platforms, any TTS whose license allows the use works; the fitting and verification steps below stay the same.
- Do not use system voices whose license is limited to personal use (such as the voices bundled with macOS) for public releases.

**Pronunciation fixes**
- Provide a "spoken text" for acronyms, for example `RAW` read as `R A W`. The subtitles keep the original text.
- For lines with dropped or misread words, regenerate with a different random seed.

**Fitting the duration** (each line starts at its timeline start)

```
slot = local_end - local_start                 # planned duration
room = next_line_start - this_line_start - 0.12  # available space, leaving 0.12 s before the next line
have = duration of the generated audio
if have <= slot: tempo = max(have/slot, 0.88)  # slow down at most 12%; the rest becomes a pause
else:            tempo = max(1, have/room)     # use the gap first; speed up only if that is not enough
change speed with ffmpeg atempo=tempo, then trim leading and trailing silence
```

Report each line's `tempo`, and list any line sped up by more than 12%.

**Cache**: store each line's result in `takes/<line id>.f32`. Generators such as MLX are not fully reproducible even with a fixed seed, so a verified take is production material. Do not delete takes casually.

**Transcription check**: transcribe the narration back to text with Whisper, compare it with the script line by line, and compute the error rate. Homophones do not count as errors, but dropped or misread words must be fixed.

**Videos without narration**: estimate subtitle durations from reading speed (about 2.5–3 words per second in English, about 4–5 characters per second in Chinese), plus a pause of about 0.4 s between lines.

## 2. Music and sound effects

The topic decides the music style: ambient bed, rhythmic electronic, piano, no music at all, and so on. Below is one validated way to synthesize it in code. Code synthesis has the advantage of no copyright issues. External music must have a clear license and be listed in the spec's asset list.

**Bed (example approach)**
- For example, pick a key and change chords at each scene boundary so the music follows the story.
- Combine several sine or sawtooth waves with a low-pass filter to make a pad with slow attack and release.

**Sound effects**
- Types: bell, blip, click, whoosh, shimmer.
- Time them to the animation constants in the scene scripts, for example "TX opens at 2.6 s".
- **When you change an animation time, update the sound-effect schedule too.**

**Ducking music under narration** (default parameters; adjust by ear)
- Compute the narration's RMS in 10 ms windows; above a threshold counts as speech.
- During speech, lower the music gain by about 11 dB: about 80 ms to duck, about 600 ms to recover.
- Sound-effect peaks stay at least 9 dB below the narration.

**Loudness**: by default, normalize to -16 LUFS with `loudnorm=I=-16:TP=-1.5` (common for online platforms). Adjust for the target platform; broadcast commonly uses -23 LUFS.

**Re-check after mixing**: transcribe again; the error rate must not be higher than before mixing.

## 3. Muxing

```sh
# keep the picture, replace only the audio track
ffmpeg -i picture.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

You can also include the audio track at render time: `capture.py FILM video OUT.mp4 --audio mix.wav`. The audio must follow the same timeline as `timeline.json`.
