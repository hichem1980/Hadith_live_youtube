name: Islamic Gallery Live Stream
on:
  workflow_dispatch:
  schedule:
    - cron: '0 */6 * * *'

jobs:
  stream:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y ffmpeg fonts-noto libraqm-dev
          pip install pillow edge-tts groq
      - name: Run Live Gallery Stream
        env:
          YOUTUBE_STREAM_KEY: ${{ secrets.YOUTUBE_STREAM_KEY }}
          GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}
        run: |
          cat << 'EOF' > live_gallery.py
          import asyncio, datetime, json, math, os, random, re, subprocess, textwrap, time, urllib.request
          from PIL import Image, ImageDraw, ImageFont
          import edge_tts
          from groq import Groq

          STREAM_KEY = os.environ.get("YOUTUBE_STREAM_KEY")
          GROQ_KEY = os.environ.get("GROQ_API_KEY")
          RTMP_URL = "".join(("rtmp://", "a.rtmp.", "youtube", ".com/live2/", str(STREAM_KEY)))

          HADITH_URLS = (
              "".join(("https://", "cdn.jsdelivr", ".net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.min.json")),
              "".join(("https://", "raw.githubusercontent", ".com/fawazahmed0/hadith-api/1/editions/ara-bukhari.min.json"))
          )

          CITIES = (
              {"name": "الجزائر العاصمة", "city": "Algiers", "country": "Algeria", "method": 3},
              {"name": "مكة المكرمة", "city": "Makkah", "country": "Saudi Arabia", "method": 4},
              {"name": "القاهرة", "city": "Cairo", "country": "Egypt", "method": 5},
              {"name": "الرياض", "city": "Riyadh", "country": "Saudi Arabia", "method": 4},
              {"name": "القدس الشريف", "city": "Jerusalem", "country": "Palestine", "method": 3}
          )

          CATEGORIES = (
              "Category:Al-Masjid_an-Nabawi", "Category:Masjid_al-Haram",
              "Category:Al-Aqsa_Mosque", "Category:Djamaa_el_Djazaïr",
              "Category:Al-Azhar_Mosque", "Category:Mosque-Cathedral_of_Córdoba",
              "Category:Islamic_geometric_patterns", "Category:Islamic_architecture"
          )

          BACKUP_ITEMS = (
              {"type": "حديث شريف", "title": "الإخلاص أساس القبول", "body": "عَنْ عُمَرَ بْنِ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ قَالَ: سَمِعْتُ رَسُولَ اللَّهِ ﷺ يَقُولُ: إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى.", "benefit": "النية الصالحة تحول العادات اليومية إلى عبادات يثاب عليها المسلم، فاجعل قصدك في كل عمل وجه الله تعالى."},
              {"type": "حديث شريف", "title": "أحب الأعمال إلى الله", "body": "عَنْ عَائِشَةَ رَضِيَ اللَّهُ عَنْهَا أَنَّ النَّبِيَّ ﷺ قَالَ: أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ أَدْوَمُهَا وَإِنْ قَلَّ.", "benefit": "الاستمرار على ورد يومي يسير من القرآن والذكر والصدقة خير وأعظم بركة من الانقطاع بعد جهد كبير."},
              {"type": "حديث شريف", "title": "فضل الذكر والطمأنينة", "body": "عَنْ أَبِي هُرَيْرَةَ رَضِيَ اللَّهُ عَنْهُ قَالَ: قَالَ النَّبِيُّ ﷺ: كَلِمَتَانِ خَفِيفَتَانِ عَلَى اللِّسَانِ، ثَقِيلَتَانِ فِي الْمِيزَانِ، حَبِيبَتَانِ إِلَى الرَّحْمَنِ: سُبْحَانَ اللَّهِ وَبِحَمْدِهِ، سُبْحَانَ اللَّهِ الْعَظِيمِ.", "benefit": "اغتنم أوقات فراغك وانتظارك بترديد هذه الكلمات اليسيرة التي تملأ ميزان حسناتك وتشرح صدرك."},
              {"type": "أسماء الله الحسنى", "title": "اسم الله اللطيف", "body": "اللَّطِيفُ هُوَ الَّذِي يَرْفُقُ بِعِبَادِهِ وَيُوصِلُ إِلَيْهِمُ الْخَيْرَ مِنْ حَيْثُ لَا يَشْعُرُونَ، وَيَعْلَمُ دَقَائِقَ الْأُمُورِ وَخَفَايَاهَا.", "benefit": "من أيقن بلطف الله اطمأن قلبه عند الشدائد، وعلم أن تدبير الله له خير من تدبيره لنفسه."}
          )

          def fetch_islamic_gallery(count=8):
              saved = list()
              cats = random.sample(CATEGORIES, len(CATEGORIES))
              for cat in cats:
                  if len(saved) >= count: break
                  try:
                      api = "".join(("https://", "commons.wikimedia", ".org/w/api.php?action=query&generator=categorymembers&gcmtitle=", urllib.request.quote(cat), "&gcmtype=file&gcmlimit=25&prop=imageinfo&iiprop=url|size&iiurlwidth=1280&format=json"))
                      req = urllib.request.Request(api, headers={"User-Agent": "IslamicLiveTV/1.0"})
                      with urllib.request.urlopen(req, timeout=20) as resp:
                          pages = json.loads(resp.read().decode("utf-8")).get("query", {}).get("pages", {})
                          plist = list(pages.values())
                          random.shuffle(plist)
                          for p in plist:
                              if len(saved) >= count: break
                              ii = next(iter(p.get("imageinfo", ())), {})
                              w, h, thumb = ii.get("width", 0), ii.get("height", 0), ii.get("thumburl", "")
                              if w >= 1000 and w > h and thumb.lower().endswith((".jpg", ".jpeg", ".png")):
                                  fname = f"bg_gallery_{len(saved)}.jpg"
                                  urllib.request.urlretrieve(thumb, fname)
                                  Image.open(fname).convert("RGB").resize((1280, 720)).save(fname, quality=90)
                                  saved.append(fname)
                  except Exception: continue
              if not saved:
                  Image.new("RGB", (1280, 720), "#093326").save("bg_fallback.jpg")
                  saved.append("bg_fallback.jpg")
              return saved

          def get_islamic_context():
              now = datetime.datetime.utcnow() + datetime.timedelta(hours=1)
              is_friday = (now.weekday() == 4)
              hour = now.hour
              tp = "أذكار الصباح" if 4 <= hour < 12 else ("أذكار المساء" if 12 <= hour < 18 else "أذكار الليل")
              pd, hd, hm, hday = list(), "", 0, 0
              for c in CITIES:
                  try:
                      u = "".join(("http://", "api.aladhan", ".com/v1/timingsByCity?city=", urllib.request.quote(c.get("city")), "&country=", urllib.request.quote(c.get("country")), "&method=", str(c.get("method"))))
                      with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
                          res = json.loads(r.read().decode("utf-8")).get("data", {})
                          t, h = res.get("timings", {}), res.get("date", {}).get("hijri", {})
                          if not hd and h:
                              hd = f"{h.get('weekday', {}).get('ar', '')} {h.get('day', '')} {h.get('month', {}).get('ar', '')} {h.get('year', '')} هـ"
                              hm, hday = int(h.get("month", {}).get("number", 0)), int(h.get("day", 0))
                          pd.append({"city": c.get("name"), "Fajr": t.get("Fajr", "--:--"), "Dhuhr": t.get("Dhuhr", "--:--"), "Asr": t.get("Asr", "--:--"), "Maghrib": t.get("Maghrib", "--:--"), "Isha": t.get("Isha", "--:--")})
                  except Exception:
                      pd.append({"city": c.get("name"), "Fajr": "--:--", "Dhuhr": "--:--", "Asr": "--:--", "Maghrib": "--:--", "Isha": "--:--"})
              st = "بث مباشر: من هدي النبوة والسيرة العطرة"
              if hm == 9: st = "🌙 نفحات رمضانية | الصيام والقيام والقرآن 🌙"
              elif hm == 12 and 1 <= hday <= 13: st = "🕋 أيام العشر المباركة | التكبير والعمل الصالح 🕋"
              elif is_friday: st = "🕌 جمعة مباركة | الصلاة على النبي ﷺ وساعة الاستجابة 🕌"
              return {"hijri_date": hd or "قناة الهدي النبوي", "season_title": st, "time_period": tp, "prayers": pd}
          EOF
          cat << 'EOF' >> live_gallery.py

          def generate_assets():
              if not os.path.exists("nature.mp3"):
                  subprocess.run(("ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.04:duration=60", "-af", "lowpass=f=380,tremolo=f=0.2:d=0.4", "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"), check=True)
              star_img = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
              d = ImageDraw.Draw(star_img)
              pts = tuple((75 + (46 if i % 2 == 0 else 20) * math.cos(math.radians(i * 22.5)), 75 + (46 if i % 2 == 0 else 20) * math.sin(math.radians(i * 22.5))) for i in range(16))
              d.polygon(pts, fill=(212, 175, 55, 210), outline=(255, 235, 150, 255))
              star_img.save("islamic_star.png")

          def fetch_program():
              try:
                  data = None
                  for u in HADITH_URLS:
                      try:
                          with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
                              data = json.loads(r.read().decode("utf-8"))
                              break
                      except Exception: continue
                  if not data: return BACKUP_ITEMS
                  pool = tuple(h.get("text", "") for h in data.get("hadiths", ()) if 80 < len(h.get("text", "")) < 360)
                  selected = random.sample(pool, 6)
                  client = Groq(api_key=GROQ_KEY)
                  excluded = ("whisper", "guard", "tts", "vision", "embed", "safeguard")
                  models = tuple(m.id for m in client.models.list().data if not any(x in m.id.lower() for x in excluded))
                  model_id = next((m for p in ("llama-3.3", "llama-3.1-8b", "openai/gpt-oss-120b", "qwen") for m in models if p in m.lower()), next(iter(models), "llama-3.1-8b-instant"))
                  prompt = f"لديك 6 أحاديث: {json.dumps(selected, ensure_ascii=False)}\nاكتب لكل حديث: النوع، العنوان (4 كلمات)، المتن (من اسم الصحابي بالتشكيل)، الفائدة (سطرين بالتشكيل). افصل بين كل فقرة بالرمز === بالتنسيق:\nالنوع: حديث شريف\nالعنوان: ...\nالمتن: ...\nالفائدة: ...\n==="
