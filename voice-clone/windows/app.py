"""Local voice clone + voice edit tool (XTTS-v2). Runs fully offline after first model download."""
import time
from pathlib import Path

import gradio as gr
import librosa
import noisereduce as nr
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
import torch
from scipy.signal import butter, sosfilt

BASE = Path(__file__).parent
OUT = BASE / "output"
OUT.mkdir(exist_ok=True)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

LANGS = {
    "English": "en", "Hindi": "hi", "Arabic": "ar", "Spanish": "es", "French": "fr",
    "German": "de", "Portuguese": "pt", "Turkish": "tr", "Russian": "ru",
    "Japanese": "ja", "Korean": "ko", "Chinese": "zh-cn",
}

_tts = None


def get_tts():
    global _tts
    if _tts is None:
        from TTS.api import TTS
        _tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(DEVICE)
    return _tts


def stamp(prefix):
    return str(OUT / f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}.wav")


def clone(text, ref_audio, lang, speed):
    if not text or not text.strip():
        raise gr.Error("Text likhun.")
    if not ref_audio:
        raise gr.Error("Reference voice (apnar record kora wav) din.")
    path = stamp("clone")
    get_tts().tts_to_file(text=text, speaker_wav=ref_audio, language=LANGS[lang],
                          file_path=path, speed=float(speed))
    return path


def edit(audio_path, denoise, denoise_amt, highpass, trim, pitch, lufs):
    if not audio_path:
        raise gr.Error("Audio file din.")
    y, sr = sf.read(audio_path, always_2d=True)
    y = y.mean(axis=1).astype(np.float32)
    if highpass:
        sos = butter(4, 80, btype="highpass", fs=sr, output="sos")
        y = sosfilt(sos, y).astype(np.float32)
    if denoise:
        y = nr.reduce_noise(y=y, sr=sr, prop_decrease=float(denoise_amt)).astype(np.float32)
    if trim:
        y, _ = librosa.effects.trim(y, top_db=35)
    if pitch:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=float(pitch)).astype(np.float32)
    if lufs:
        meter = pyln.Meter(sr)
        loud = meter.integrated_loudness(y)
        y = pyln.normalize.loudness(y, loud, float(lufs)).astype(np.float32)
    y = np.clip(y, -1.0, 1.0)
    path = stamp("edit")
    sf.write(path, y, sr)
    return path

_bn = {}


def bangla_tts(text, speed):
    """Bangla text -> speech with Meta MMS-TTS (facebook/mms-tts-ben). Generic voice, CC-BY-NC-4.0."""
    if not text or not text.strip():
        raise gr.Error("Bangla text likhun.")
    if not _bn:
        from transformers import AutoTokenizer, VitsModel
        _bn["tok"] = AutoTokenizer.from_pretrained("facebook/mms-tts-ben")
        _bn["model"] = VitsModel.from_pretrained("facebook/mms-tts-ben").to(DEVICE)
    model = _bn["model"]
    model.speaking_rate = float(speed)
    inputs = _bn["tok"](text, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        wav = model(**inputs).waveform[0].cpu().numpy().astype(np.float32)
    path = stamp("bangla")
    sf.write(path, wav, model.config.sampling_rate)
    return path


with gr.Blocks(title="Maruf Voice Tool") as demo:
    gr.Markdown(f"## Voice Clone + Edit  \nDevice: **{DEVICE}**" +
                ("" if DEVICE == "cuda" else "  (GPU pawa jayni, dhire chalbe)"))
    with gr.Tab("Voice Clone (TTS)"):
        txt = gr.Textbox(label="Text", lines=5)
        ref = gr.Audio(label="Reference voice (10-60 sec, clean, no noise/reverb)", type="filepath")
        lang = gr.Dropdown(list(LANGS), value="English", label="Language")
        spd = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Speed")
        btn = gr.Button("Generate", variant="primary")
        out = gr.Audio(label="Result", type="filepath")
        btn.click(clone, [txt, ref, lang, spd], out)
    with gr.Tab("Bangla TTS"):
        gr.Markdown("Meta MMS-TTS (generic Bangla voice, apnar voice na). Non-commercial license. "
                    "Apnar voice e anar jonno porer dhap: RVC.")
        bt = gr.Textbox(label="Bangla text", lines=5)
        bs = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Speed")
        bb = gr.Button("Generate", variant="primary")
        bo = gr.Audio(label="Result", type="filepath")
        bb.click(bangla_tts, [bt, bs], bo)
    with gr.Tab("Voice Edit"):
        a = gr.Audio(label="Input audio", type="filepath")
        dn = gr.Checkbox(True, label="Noise reduction")
        dna = gr.Slider(0.3, 1.0, value=0.8, step=0.05, label="Noise reduction strength")
        hp = gr.Checkbox(True, label="Low-cut 80Hz (rumble remove)")
        tr = gr.Checkbox(False, label="Trim silence (start/end)")
        pt = gr.Slider(-6, 6, value=0, step=0.5, label="Pitch shift (semitones)")
        lu = gr.Slider(-24, -10, value=-16, step=1, label="Loudness target (LUFS)")
        b2 = gr.Button("Process", variant="primary")
        o2 = gr.Audio(label="Result", type="filepath")
        b2.click(edit, [a, dn, dna, hp, tr, pt, lu], o2)

if __name__ == "__main__":
    demo.launch(inbrowser=True)
