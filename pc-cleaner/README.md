# PC Cleaner (Windows + Mac)

জাঙ্ক ফাইল নিরাপদে মোছার ছোট GUI টুল। রেজিস্ট্রি, নিজের ডকুমেন্ট বা পাসওয়ার্ড ছোঁয় না।

## Windows → `windows/`
Temp, Windows Temp, Update cache, crash dump, thumbnail cache, Recycle Bin (ঐচ্ছিক Prefetch, DirectX shader, Chrome/Edge cache)।
`RunCleaner.bat` ডাবল-ক্লিক → Administrator অনুমতি Yes → টিক দাও → **Analyze** → **Clean selected**।

## Mac → `mac/`
App caches, app logs, crash reports, Trash (ঐচ্ছিক Xcode, Chrome cache)। শুধু নিজের ইউজার ফোল্ডার, admin লাগে না।
Terminal-এ `bash run_mac.command`। বিস্তারিত: `MAC ব্যবহারের নিয়ম.txt`

দুটোতেই Python 3 (tkinter সহ) লাগে, আর কোনো প্যাকেজ লাগে না।
