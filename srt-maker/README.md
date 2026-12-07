# SRT Maker (Bangla / English)

Audio (mp3, wav, m4a, mp4...) থেকে `.srt` সাবটাইটেল বানানোর লোকাল টুল। Windows আর Mac দুটোর জন্য আলাদা ফোল্ডার।

- **বাংলা:** `OmiKhan/bangla-asr-whisper-medium` (বাংলা-ট্রেইন্ড Whisper, apache-2.0) + Silero VAD দিয়ে বাক্যে ভাগ।
- **English:** faster-whisper `large-v3`।
- **Script mode:** নিজের স্ক্রিপ্ট পেস্ট করলে হুবহু সেই লেখা, টাইমিং অডিও থেকে।

## কোন ফোল্ডার নামাবে
- **Windows:** `windows/` → `setup.bat` একবার, তারপর `run.bat`। বিস্তারিত: `WINDOWS ব্যবহারের নিয়ম.txt`
- **Mac:** `mac/` → Terminal-এ `bash setup_mac.command` একবার, তারপর `bash run_mac.command`। বিস্তারিত: `MAC ব্যবহারের নিয়ম.txt`

দুটোতেই Python 3.10–3.12 লাগবে (Mac-এ python.org-এর installer)।
