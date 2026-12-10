"""SRT Maker - audio (mp3/wav/m4a...) -> .srt, Bangla + English, runs locally (faster-whisper).
Mode A: auto transcribe.  Mode B: give the script .txt -> exact script text with timings from the audio."""
import os, re, sys, glob, threading, difflib, subprocess

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def _add_cuda_dlls():
    if not IS_WIN:
        return
    # pip packages nvidia-cublas-cu12 / nvidia-cudnn-cu12 keep their DLLs in site-packages\nvidia\*\bin
    for sp in sys.path:
        for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
            try:
                os.add_dll_directory(d)
            except Exception:
                pass
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


_model_cache = {}


def load_model(size, log):
    """faster-whisper model. Returns (model, on_gpu)."""
    if size in _model_cache:
        return _model_cache[size]
    _add_cuda_dlls()                       # add NVIDIA DLL folders BEFORE ctranslate2 loads
    from faster_whisper import WhisperModel
    try:
        if IS_MAC:
            raise RuntimeError("Mac: faster-whisper runs on CPU")
        m = WhisperModel(size, device="cuda", compute_type="float16")
        log(f"English model '{size}' loaded on GPU (CUDA).")
        res = (m, True)
    except Exception as e:
        log(f"faster-whisper GPU not usable: {str(e)[:160]}")
        res = (None, False)
    _model_cache[size] = res
    return res


def torch_gpu():
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        if IS_MAC and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return None


BN_MODEL = "OmiKhan/bangla-asr-whisper-medium"   # Bangla fine-tuned Whisper (apache-2.0)
EN_MODELS = {"large-v3": "openai/whisper-large-v3-turbo", "medium": "openai/whisper-medium",
             "small": "openai/whisper-small"}     # used on GPU through PyTorch


def load_hf(model_name, log):
    if model_name in _model_cache:
        return _model_cache[model_name]
    import torch
    from transformers import pipeline
    _add_cuda_dlls()
    dev = torch_gpu()
    if dev == "cuda":
        asr = pipeline("automatic-speech-recognition", model=model_name, device=0, torch_dtype=torch.float16)
        log(f"{model_name} loaded on GPU.")
    elif dev == "mps":
        asr = pipeline("automatic-speech-recognition", model=model_name, device="mps", torch_dtype=torch.float32)
        log(f"{model_name} loaded on Apple GPU (MPS).")
    else:
        asr = pipeline("automatic-speech-recognition", model=model_name, device=-1)
        log(f"{model_name} loaded on CPU (slower).")
    _model_cache[model_name] = asr
    return asr


def vad_chunks(audio_path, log, model_name=BN_MODEL, lang="bn"):
    """cut audio at pauses (Silero VAD) and transcribe each phrase with a Whisper model on PyTorch"""
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    from faster_whisper.audio import decode_audio
    sr = 16000
    a = decode_audio(audio_path, sr)
    spans = get_speech_timestamps(a, VadOptions(min_silence_duration_ms=250, speech_pad_ms=120,
                                                max_speech_duration_s=12))
    log(f"Found {len(spans)} speech phrases.")
    asr = load_hf(model_name, log)
    gk = {"task": "transcribe"}
    if lang and lang != "auto":
        gk["language"] = lang
    out = []
    B = 8
    for i in range(0, len(spans), B):
        part = spans[i:i + B]
        clips = [{"raw": a[p["start"]:p["end"]], "sampling_rate": sr} for p in part]
        res = asr(clips, batch_size=B, generate_kwargs=gk)
        for p, r in zip(part, res):
            text = r["text"].strip()
            if text:
                out.append((p["start"] / sr, p["end"] / sr, text))
                log(f"  {ts(p['end'] / sr)}  {text[:60]}")
    return out


def bangla_chunks(audio_path, log):
    return vad_chunks(audio_path, log, BN_MODEL, "bn")


def ts(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = int(t % 60); ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1; ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{text.strip()}\n\n")


def split_long(text, max_chars):
    """split into the fewest, evenly sized pieces <= max_chars (prefers breaking after commas)"""
    if len(text) <= max_chars:
        return [text]
    words = text.split()
    k = -(-len(text) // max_chars)
    while True:
        target = len(text) / k
        parts, cur = [], ""
        for w in words:
            if cur and (len(cur) >= target or (cur.endswith(",") and len(cur) >= target * 0.6)) and len(parts) < k - 1:
                parts.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        parts.append(cur)
        if all(len(p) <= max_chars for p in parts) or k > len(words):
            return parts
        k += 1


def script_lines(script, max_chars):
    script = re.sub(r"\[[^\]]*\]", " ", script)              # drop [tags]
    script = re.sub(r"^\s*(HOOK|INTRO|SCENE|CLOSING|SCIENCE|DEFENCE|WHERE)[^\n]*\t", "", script, flags=re.M)
    script = re.sub(r"\s+", " ", script).strip()
    sents = re.split(r"(?<=[।?!.])\s+", script)
    out = []
    for s in sents:
        s = s.strip()
        if s:
            out.extend(split_long(s, max_chars))
    return out


NORM = re.compile(r"[\W_]+", re.U)


def norm(s):
    return NORM.sub("", s.lower())


def align_script(words, lines):
    """words: [(start, end, text)] from whisper. lines: script lines.
    Map every script character onto the transcript timeline with difflib, return cues."""
    # transcript char timeline
    tchars, ttimes = [], []
    for a, b, w in words:
        n = norm(w)
        for k, ch in enumerate(n):
            tchars.append(ch)
            ttimes.append(a + (b - a) * (k + 0.5) / max(1, len(n)))
    if not tchars:
        return []
    schars, owner = [], []
    for li, l in enumerate(lines):
        for ch in norm(l):
            schars.append(ch); owner.append(li)
    sm = difflib.SequenceMatcher(None, schars, tchars, autojunk=False)
    smap = [None] * len(schars)
    for i, j, n in sm.get_matching_blocks():
        for k in range(n):
            smap[i + k] = ttimes[j + k]
    # interpolate unmatched by position
    known = [(i, t) for i, t in enumerate(smap) if t is not None]
    if not known:  # fall back to proportional
        tot = len(schars); T0, T1 = words[0][0], words[-1][1]
        smap = [T0 + (T1 - T0) * i / max(1, tot) for i in range(tot)]
    else:
        for i in range(len(smap)):
            if smap[i] is None:
                prev = max((k for k in known if k[0] < i), default=None, key=lambda k: k[0])
                nxt = min((k for k in known if k[0] > i), default=None, key=lambda k: k[0])
                if prev and nxt:
                    smap[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / (nxt[0] - prev[0])
                else:
                    smap[i] = (prev or nxt)[1]
    # make monotonic
    for i in range(1, len(smap)):
        smap[i] = max(smap[i], smap[i - 1])
    cues = []
    for li, l in enumerate(lines):
        idx = [i for i, o in enumerate(owner) if o == li]
        if not idx:
            continue
        a, b = smap[idx[0]] - 0.15, smap[idx[-1]] + 0.25
        cues.append([a, b, l])
    for i in range(len(cues) - 1):                       # no overlaps
        if cues[i][1] > cues[i + 1][0]:
            cues[i][1] = cues[i + 1][0] - 0.02
    return [(max(0, a), max(a + 0.3, b), t) for a, b, t in cues]


def _split_cues(chunks, max_chars):
    cues = []
    for a, b, t in chunks:
        parts = split_long(t, max_chars)
        tot = sum(len(p) for p in parts); cur = a
        for p in parts:
            d = (b - a) * len(p) / tot
            cues.append((cur, cur + d, p)); cur += d
    return cues


def _fw_transcribe(model, audio, lang, log):
    segs, info = model.transcribe(audio, language=None if lang == "auto" else lang,
                                  word_timestamps=True, vad_filter=True, beam_size=5)
    chunks, words = [], []
    for sg in segs:
        chunks.append((sg.start, sg.end, sg.text.strip()))
        for w in (sg.words or []):
            words.append((w.start, w.end, w.word))
        log(f"  {ts(sg.end)}  {sg.text.strip()[:60]}")
    return chunks, words


def make_srt(audio, model_size, lang, script_text, max_chars, log, out_dir=None):
    log(f"Listening: {os.path.basename(audio)} ...")
    if lang == "bn":
        chunks = bangla_chunks(audio, log)        # (start, end, text) per phrase
        words = chunks
    else:
        model, on_gpu = load_model(model_size, log)
        if not on_gpu and torch_gpu():
            log("Using the GPU through PyTorch instead.")
            chunks = vad_chunks(audio, log, EN_MODELS.get(model_size, EN_MODELS["large-v3"]), lang)
            words = chunks
        else:
            if model is None:
                from faster_whisper import WhisperModel
                log("No GPU found. Using CPU, it will be slower.")
                model = WhisperModel(model_size, device="cpu", compute_type="int8")
                _model_cache[model_size] = (model, False)
            chunks, words = _fw_transcribe(model, audio, lang, log)
    if script_text.strip():
        lines = script_lines(script_text, max_chars)
        cues = align_script(words, lines)
        log(f"Script mode: {len(lines)} lines placed on the audio timeline.")
    else:
        cues = _split_cues(chunks, max_chars)
    base = os.path.splitext(os.path.basename(audio))[0]
    folder = out_dir or os.path.dirname(audio)
    out = os.path.join(folder, base + ".srt")
    n = 1
    while os.path.exists(out):
        out = os.path.join(folder, f"{base}_new{'' if n == 1 else n}.srt"); n += 1
    write_srt(cues, out)
    log(f"Saved: {out}")
    return out


def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
    root = tk.Tk(); root.title("SRT Maker (Bangla / English)"); root.geometry("820x680")
    files = []
    f1 = ttk.Frame(root); f1.pack(fill="x", padx=10, pady=8)
    lbl = ttk.Label(f1, text="No audio selected")
    def pick():
        sel = filedialog.askopenfilenames(filetypes=[("Audio/Video", "*.mp3 *.wav *.m4a *.aac *.ogg *.flac *.mp4 *.mkv"), ("All", "*.*")])
        if sel:
            files[:] = list(sel); lbl.config(text=f"{len(files)} file(s): " + ", ".join(os.path.basename(x) for x in files)[:90])
    ttk.Button(f1, text="1. Choose audio (mp3/wav...)", command=pick).pack(side="left"); lbl.pack(side="left", padx=8)

    f2 = ttk.Frame(root); f2.pack(fill="x", padx=10)
    ttk.Label(f2, text="Language:").pack(side="left")
    lang = ttk.Combobox(f2, values=["bn", "en", "auto"], width=6, state="readonly"); lang.set("bn"); lang.pack(side="left", padx=4)
    ttk.Label(f2, text="English model:").pack(side="left", padx=(12, 0))
    model = ttk.Combobox(f2, values=["large-v3", "medium", "small"], width=9, state="readonly"); model.set("large-v3"); model.pack(side="left", padx=4)
    ttk.Label(f2, text="Max chars/line:").pack(side="left", padx=(12, 0))
    mc = tk.IntVar(value=42); ttk.Spinbox(f2, from_=20, to=90, textvariable=mc, width=5).pack(side="left", padx=4)

    f3 = ttk.Frame(root); f3.pack(fill="x", padx=10, pady=(8, 0))
    out_dir = tk.StringVar(value="")
    out_lbl = ttk.Label(f3, text="Save to: same folder as the audio")
    def pick_dir():
        d = filedialog.askdirectory(title="Choose where to save the .srt")
        if d:
            out_dir.set(d); out_lbl.config(text="Save to: " + d)
    def reset_dir():
        out_dir.set(""); out_lbl.config(text="Save to: same folder as the audio")
    ttk.Button(f3, text="Choose save folder", command=pick_dir).pack(side="left")
    ttk.Button(f3, text="Reset", command=reset_dir).pack(side="left", padx=4)
    out_lbl.pack(side="left", padx=8)

    ttk.Label(root, text="2. (Optional, best for Bangla) paste the exact script here. Leave empty for auto transcription. [tags] are removed automatically.").pack(anchor="w", padx=10, pady=(10, 2))
    script = scrolledtext.ScrolledText(root, height=12, font=(("Nirmala UI" if IS_WIN else "Kohinoor Bangla" if IS_MAC else "TkDefaultFont"), 12 if IS_MAC else 10)); script.pack(fill="both", padx=10)
    def load_txt():
        p = filedialog.askopenfilename(filetypes=[("Text", "*.txt")])
        if p:
            script.delete("1.0", "end"); script.insert("1.0", open(p, encoding="utf-8").read())
    ttk.Button(root, text="Load script from .txt", command=load_txt).pack(anchor="w", padx=10, pady=4)

    logw = scrolledtext.ScrolledText(root, height=10, state="disabled", font=("Consolas", 9)); logw.pack(fill="both", expand=True, padx=10, pady=6)
    def log(m):
        def f():
            logw.config(state="normal"); logw.insert("end", m + "\n"); logw.see("end"); logw.config(state="disabled")
        root.after(0, f)
    bf = ttk.Frame(root); bf.pack(pady=(0, 10))
    btn = ttk.Button(bf, text="3. Make SRT"); btn.pack(side="left", padx=4)
    last = {"path": None}
    def save_as():
        p = last["path"]
        if not p or not os.path.exists(p):
            messagebox.showinfo("SRT Maker", "Make an SRT first."); return
        dst = filedialog.asksaveasfilename(title="Save SRT as", defaultextension=".srt",
                                           initialfile=os.path.basename(p),
                                           initialdir=os.path.dirname(p),
                                           filetypes=[("Subtitle", "*.srt"), ("All", "*.*")])
        if dst:
            import shutil
            shutil.copyfile(p, dst); log("Saved a copy: " + dst)
    btn_save = ttk.Button(bf, text="Save as...", command=save_as, state="disabled"); btn_save.pack(side="left", padx=4)
    def open_folder():
        p = last["path"]
        if not p:
            return
        d = os.path.dirname(p)
        if IS_WIN:
            os.startfile(d)
        elif IS_MAC:
            subprocess.Popen(["open", d])
        else:
            subprocess.Popen(["xdg-open", d])
    btn_open = ttk.Button(bf, text="Open folder", command=open_folder, state="disabled"); btn_open.pack(side="left", padx=4)
    def run():
        if not files:
            messagebox.showinfo("SRT Maker", "Choose an audio file first."); return
        btn.config(state="disabled")
        txt = script.get("1.0", "end")
        def work():
            try:
                for a in files:
                    last["path"] = make_srt(a, model.get(), lang.get(), txt if len(files) == 1 else "", mc.get(), log,
                                            out_dir.get() or None)
                    root.after(0, lambda: (btn_save.config(state="normal"), btn_open.config(state="normal")))
                log("DONE. Use 'Save as...' to save a copy anywhere.")
            except Exception as e:
                log("ERROR: " + repr(e))
            root.after(0, lambda: btn.config(state="normal"))
        if len(files) > 1 and txt.strip():
            log("Note: script mode works with one file at a time; using auto mode for multiple files.")
        log("First run downloads the model (Bangla ~3 GB, English large-v3 ~3 GB). Please wait...")
        threading.Thread(target=work, daemon=True).start()
    btn.config(command=run)
    root.mainloop()


if __name__ == "__main__":
    gui()
