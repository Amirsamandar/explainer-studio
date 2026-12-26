# Voice and sound

Set in `video.yaml` under `voice:`. Every line is cached in `build/voice`, so only changed lines are synthesised again.

| backend | what | word timing |
|---|---|---|
| `kokoro` (default) | free, offline, no account, no per-minute cost | exact |
| `elevenlabs` | premium or cloned voices; `voice: <voice id>`, key in `ELEVENLABS_API_KEY` | exact |
| `recorded` | the user's own recordings | estimated |
| `command` | any program: `command: "piper -m en.onnx -f {out} < {textfile}"` | estimated |
| `silent` | no sound, realistic length; same as `--silent` | estimated |

Kokoro options: `voice` (`am_michael`, `af_heart`, `bm_george`, `bf_emma`, ...; first letter is the language and accent, second is f or m), `speed` (0.95 to 1.0 suits teaching), `lang` (`en-us`, `en-gb`, ...), `sentence_pause`, `clause_pause`.

Never ask the user to paste an API key into the chat; they set it as an environment variable.

**Pronunciation.** `pronounce: {Ising: Eezing}` changes what is spoken, never the captions. You cannot hear the result, but you can read it: `explainer say "Krotov and Ramsauer"` prints the phonemes the voice will use. Do this for every name, Greek letter, acronym and unusual term in the script. Known trap: "xi", "iv" and "vi" are read as Roman numerals ("call it Roman eleven"); `check` warns about those, and `xi: zye` fixes it. Send the user one spoken line early (`explainer say "..." -o sample.wav`) so they can choose the voice before a long render, and tell them you have not heard it yourself.

**The user's own voice.** Run `explainer check --silent`, then `explainer script`. That writes `build/script.md` with an id for each line. They record each as `recordings/<id>.wav`, set `backend: recorded`, and the animation retimes itself. Ids are the scene name and line number, so adding a line in the middle renumbers the later ones. Clone a voice only if it is the user's own or they have that person's permission.

**Music.** `music: {file: assets/track.mp3, volume_db: -24, duck_db: 8}` loops under the voice and ducks while it speaks. Use only music the user has rights to.

Final sound is normalised to -16 LUFS.
