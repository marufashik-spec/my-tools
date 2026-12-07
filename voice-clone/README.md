# Voice Clone Tool (Windows + Mac)

Local voice clone, Bangla TTS and voice edit tool. Runs on your own computer.

## কোনটা নামাবেন

| আপনার কম্পিউটার | ফোল্ডার | গাইড |
|---|---|---|
| Windows (NVIDIA GPU হলে দ্রুত) | `windows/` | `windows/WINDOWS ব্যবহারের নিয়ম.txt` |
| Mac | `mac/` | `mac/MAC ব্যবহারের নিয়ম.txt` |

শুধু নিজের সিস্টেমের ফোল্ডারটা ব্যবহার করুন, অন্যটা দরকার নেই।

## Quick start

**Windows:** Python 3.10-3.12 ইনস্টল করে `windows/setup.bat` (একবার), তারপর `windows/run.bat`।

**Mac:** Terminal এ `mac/` ফোল্ডারে গিয়ে `bash setup_mac.command` (একবার), তারপর `bash run_mac.command`।

Setup এ কয়েক GB প্যাকেজ নামে, তাই প্রতিটা কম্পিউটারে আলাদা করে setup চালাতে হয়। `venv` ফোল্ডার এক কম্পিউটার থেকে আরেকটাতে কপি করা যায় না।

## Features
- **Voice Clone (TTS):** Coqui XTTS-v2, নিজের ১০-৬০ সেকেন্ডের স্যাম্পল দিয়ে (বাংলা সাপোর্ট নেই)
- **Bangla TTS:** Meta MMS-TTS (generic Bangla voice)
- **Voice Edit:** noise reduction, low-cut, silence trim, pitch shift, loudness normalize

## License warning
- Coqui XTTS-v2 model: CPML license, **non-commercial only** (https://coqui.ai/cpml)
- Meta MMS-TTS (`facebook/mms-tts-ben`): CC-BY-NC-4.0, **non-commercial**
- Client work বা monetized content এ ব্যবহারের আগে লাইসেন্স নিজে পড়ে নিন।
- শুধু নিজের ভয়েস ক্লোন করুন। অন্য কারো অনুমতি ছাড়া নয়।

## Status
Windows ভার্সনে Python ইনস্টল ও setup চালানো হয়েছে, কিন্তু পুরো টুল এখনো end-to-end টেস্ট করা হয়নি। Mac ভার্সন একেবারেই টেস্ট করা হয়নি।
