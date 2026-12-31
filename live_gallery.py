import asyncio
import datetime
import json
import math
import os
import random
import re
import subprocess
import textwrap
import time
import urllib.request
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from groq import Groq

STREAM_KEY = os.environ.get("YOUTUBE_STREAM_KEY")
GROQ_KEY = os.environ.get("GROQ_API_KEY")

RTMP_SERVER = "".join(("rtmp://", "a.rtmp.", "youtube", ".com/live2"))
RTMP_URL = f"{RTMP_SERVER}/{STREAM_KEY}"

URL_1 = "".join(("https://", "cdn.jsdelivr", ".net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.min.json"))
URL_2 = "".join(("https://", "raw.githubusercontent", ".com/fawazahmed0/hadith-api/1/editions/ara-bukhari.min.json"))
HADITH_URLS = (URL_1, URL_2)

CITIES = (
    {"name": "الجزائر العاصمة", "city": "Algiers", "country": "Algeria", "method": 3},
    {"name": "مكة المكرمة", "city": "Makkah", "country": "Saudi Arabia", "method": 4},
    {"name": "القاهرة", "city": "Cairo", "country": "Egypt", "method": 5},
    {"name": "الرياض", "city": "Riyadh", "country": "Saudi Arabia", "method": 4},
    {"name": "القدس الشريف", "city": "Jerusalem", "country": "Palestine", "method": 3}
)

CATEGORIES = (
    "Al-Masjid_an-Nabawi",
    "Masjid_al-Haram",
    "Al-Aqsa_Mosque",
    "Djamaa_el_Djazaïr",
    "Al-Azhar_Mosque",
    "Islamic_architecture"
)

BACKUP_ITEMS = (
    {
        "type": "حديث شريف",
        "title": "الإخلاص أساس القبول",
        "body": "عَنْ عُمَرَ بْنِ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ قَالَ: سَمِعْتُ رَسُولَ اللَّهِ ﷺ يَقُولُ: إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى.",
        "benefit": "النية الصالحة تحول العادات اليومية إلى عبادات يثاب عليها المسلم، فاجعل قصدك في كل عمل وجه الله تعالى."
    },
    {
        "type": "حديث شريف",
        "title": "أحب الأعمال إلى الله",
        "body": "عَنْ عَائِشَةَ رَضِيَ اللَّهُ عَنْهَا أَنَّ النَّبِيَّ ﷺ قَالَ: أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ أَدْوَمُهَا وَإِنْ قَلَّ.",
        "benefit": "الاستمرار على ورد يومي يسير من القرآن والذكر والصدقة خير وأعظم بركة من الانقطاع بعد جهد كبير."
    },
    {
        "type": "حديث شريف",
        "title": "فضل الذكر والطمأنينة",
        "body": "عَنْ أَبِي هُرَيْرَةَ رَضِيَ اللَّهُ عَنْهُ قَالَ: قَالَ النَّبِيُّ ﷺ: كَلِمَتَانِ خَفِيفَتَانِ عَلَى اللِّسَانِ، ثَقِيلَتَانِ فِي الْمِيزَانِ، حَبِيبَتَانِ إِلَى الرَّحْمَنِ: سُبْحَانَ اللَّهِ وَبِحَمْدِهِ، سُبْحَانَ اللَّهِ الْعَظِيمِ.",
        "benefit": "اغتنم أوقات فراغك وانتظارك بترديد هذه الكلمات اليسيرة التي تملأ ميزان حسناتك وتشرح صدرك."
    }
)

def get_bg_photo(idx):
    cat = CATEGORIES[idx % len(CATEGORIES)]
    base = "".join(("https://", "commons.wikimedia", ".org/w/api.php"))
    api = f"{base}?action=query&generator=categorymembers&gcmtitle=Category:{cat}&gcmtype=file&gcmlimit=20&prop=imageinfo&iiprop=url|size&iiurlwidth=1280&format=json"
    try:
        req = urllib.request.Request(api, headers={"User-Agent": "IslamicLiveTV/1.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        urls = []
        for p in pages.values():
            ii = next(iter(p.get("imageinfo", ())), {})
            w = ii.get("width", 0)
            h = ii.get("height", 0)
            u = ii.get("thumburl", "")
            if w >= 1000 and w > h and u.lower().endswith((".jpg", ".jpeg")):
                urls.append(u)
        if urls:
            fname = f"bg_{idx}.jpg"
            urllib.request.urlretrieve(random.choice(urls), fname)
            return fname
    except Exception:
        pass
    return None

def get_islamic_context():
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    is_friday = (now.weekday() == 4)
    hour = now.hour
    time_period = "أذكار الصباح" if 4 <= hour < 12 else ("أذكار المساء" if 12 <= hour < 18 else "أذكار الليل")

    prayer_data = []
    hijri_date_str = ""
    hijri_month = 0

    for c in CITIES:
        try:
            base = "".join(("http://", "api.aladhan", ".com/v1/timingsByCity"))
            api_url = f"{base}?city={urllib.request.quote(c['city'])}&country={urllib.request.quote(c['country'])}&method={c['method']}"
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            res = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8")).get("data", {})
            t = res.get("timings", {})
            h = res.get("date", {}).get("hijri", {})
            if not hijri_date_str and h:
                w_ar = h.get("weekday", {}).get("ar", "")
                d_ar = h.get("day", "")
                m_ar = h.get("month", {}).get("ar", "")
                y_ar = h.get("year", "")
                hijri_date_str = f"{w_ar} {d_ar} {m_ar} {y_ar} هـ"
                hijri_month = int(h.get("month", {}).get("number", 0))
            prayer_data.append({
                "city": c["name"],
                "Fajr": t.get("Fajr", "--:--"),
                "Dhuhr": t.get("Dhuhr", "--:--"),
                "Asr": t.get("Asr", "--:--"),
                "Maghrib": t.get("Maghrib", "--:--"),
                "Isha": t.get("Isha", "--:--")
            })
        except Exception:
            prayer_data.append({
                "city": c["name"], "Fajr": "--:--", "Dhuhr": "--:--",
                "Asr": "--:--", "Maghrib": "--:--", "Isha": "--:--"
            })

    season_title = "بث مباشر: من هدي النبوة والسيرة العطرة"
    if hijri_month == 9:
        season_title = "🌙 نفحات رمضانية | الصيام والقيام والقرآن 🌙"
    elif is_friday:
        season_title = "🕌 جمعة مباركة | الصلاة على النبي ﷺ وساعة الاستجابة 🕌"

    return {
        "hijri_date": hijri_date_str or "قناة الهدي النبوي المباشرة",
        "season_title": season_title,
        "time_period": time_period,
        "prayers": prayer_data
    }

def generate_assets():
    if not os.path.exists("nature.mp3"):
        subprocess.run((
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anoisesrc=color=pink:amplitude=0.04:duration=60",
            "-af", "lowpass=f=380,tremolo=f=0.2:d=0.4",
            "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"
        ), check=True)

    star_img = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(star_img)
    pts = []
    for i in range(16):
        angle = math.radians(i * 22.5)
        r = 46 if i % 2 == 0 else 20
        pts.append((75 + r * math.cos(angle), 75 + r * math.sin(angle)))
    d.polygon(pts, fill=(212, 175, 55, 210), outline=(255, 235, 150, 255))
    star_img.save("islamic_star.png")

def fetch_program():
    try:
        data = None
        for u in HADITH_URLS:
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                data = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
                break
            except Exception:
                continue
        if not data:
            return BACKUP_ITEMS

        pool = [h.get("text", "") for h in data.get("hadiths", ()) if 80 < len(h.get("text", "")) < 360]
        selected = random.sample(pool, 6)
        client = Groq(api_key=GROQ_KEY)
        excluded = ("whisper", "guard", "tts", "vision", "embed", "safeguard")
        models = [m.id for m in client.models.list().data if not any(x in m.id.lower() for x in excluded)]
        model_id = next((m for p in ("llama-3.3", "llama-3.1-8b", "openai/gpt-oss-120b", "qwen") for m in models if p in m.lower()), models[0] if models else "llama-3.1-8b-instant")

        prompt = (
            f"لديك 6 أحاديث: {json.dumps(selected, ensure_ascii=False)}\n"
            "اكتب لكل حديث: العنوان (4 كلمات)، المتن (من اسم الصحابي بالتشكيل)، الفائدة (سطرين بالتشكيل).\n"
            "افصل بين كل فقرة بالرمز === بالتنسيق:\n"
            "العنوان: ...\nالمتن: ...\nالفائدة: ...\n==="
        )
        res = client.chat.completions.create(
            model=model_id,
            messages=({"role": "user", "content": prompt},),
            temperature=0.6,
            max_tokens=3500
        ).choices[0].message.content or ""
        res = re.sub(r"<think>.*?</think>", "", res, flags=re.DOTALL)

        items = []
        for b in res.split("==="):
            if "المتن:" in b and "الفائدة:" in b:
                title = b.split("العنوان:", 1)[1].split("\n")[0].strip() if "العنوان:" in b else "من هدي النبوة"
                body = b.split("المتن:", 1)[1].split("الفائدة:", 1)[0].strip()
                ben = b.split("الفائدة:", 1)[1].strip()
                if body and ben:
                    items.append({"type": "حديث شريف", "title": title, "body": body, "benefit": ben})
        if len(items) >= 3:
            return items
    except Exception:
        pass
    return BACKUP_ITEMS

def draw_rtl(draw, text, x_c, y, font, fill):
    x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font, direction="rtl")
    draw.text((x_c - (x1 - x0) / 2, y), text, font=font, fill=fill, direction="rtl")

def create_frame(item, index, context):
    img = Image.new("RGB", (1280, 720), color="#093326")
    draw = ImageDraw.Draw(img)

    draw.rectangle((18, 18, 1262, 702), outline="#D4AF37", width=4)
    draw.rectangle((28, 28, 1252, 92), fill="#052118")
    draw.rectangle((975, 105, 1240, 565), fill="#06261C", outline="#D4AF37", width=2)
    draw.rectangle((42, 105, 960, 415), fill="#0B3B2D", outline="#1F7A5E", width=2)
    draw.rectangle((240, 95, 760, 140), fill="#D4AF37")
    draw.rectangle((42, 428, 960, 565), fill="#06261C", outline="#D4AF37", width=2)
    draw.rectangle((28, 580, 1252, 692), fill="#041A13")

    f_top = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 22)
    f_main = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 30)
    f_ref = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 24)
    f_pr = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 22)

