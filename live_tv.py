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

RTMP_SERVER = "".join(["rtmp://", "a.rtmp.", "youtube", ".com/live2"])
RTMP_URL = f"{RTMP_SERVER}/{STREAM_KEY}"

URL_1 = "".join(["https://", "cdn.jsdelivr", ".net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.min.json"])
URL_2 = "".join(["https://", "raw.githubusercontent", ".com/fawazahmed0/hadith-api/1/editions/ara-bukhari.min.json"])
HADITH_URLS = [URL_1, URL_2]

CITIES = [
    {"name": "الجزائر العاصمة", "city": "Algiers", "country": "Algeria", "method": 3},
    {"name": "مكة المكرمة", "city": "Makkah", "country": "Saudi Arabia", "method": 4},
    {"name": "القاهرة", "city": "Cairo", "country": "Egypt", "method": 5},
    {"name": "الرياض", "city": "Riyadh", "country": "Saudi Arabia", "method": 4},
    {"name": "القدس الشريف", "city": "Jerusalem", "country": "Palestine", "method": 3}
]

def get_islamic_context():
    """جلب التاريخ الهجري ومواقيت الصلاة لـ 5 مدن عربية وتحديد الموسم الديني"""
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    is_friday = (now.weekday() == 4)
    hour = now.hour
    
    if 4 <= hour < 12:
        time_period = "أذكار الصباح وبداية اليوم"
    elif 12 <= hour < 18:
        time_period = "أذكار المساء والسكينة"
    else:
        time_period = "أذكار الليل والقيام"

    prayer_data = []
    hijri_date_str = ""
    hijri_month = 0
    hijri_day = 0

    for c in CITIES:
        try:
            api_url = "".join([
                "http://", "api.aladhan", ".com/v1/timingsByCity?city=",
                urllib.request.quote(c["city"]), "&country=", urllib.request.quote(c["country"]),
                f"&method={c['method']}"
            ])
            req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as resp:
                res = json.loads(resp.read().decode("utf-8"))["data"]
                t = res["timings"]
                h = res["date"]["hijri"]
                if not hijri_date_str:
                    hijri_date_str = f"{h['weekday']['ar']} {h['day']} {h['month']['ar']} {h['year']} هـ"
                    hijri_month = int(h["month"]["number"])
                    hijri_day = int(h["day"])
                prayer_data.append({
                    "city": c["name"],
                    "Fajr": t["Fajr"], "Dhuhr": t["Dhuhr"],
                    "Asr": t["Asr"], "Maghrib": t["Maghrib"], "Isha": t["Isha"]
                })
        except Exception:
            prayer_data.append({
                "city": c["name"], "Fajr": "--:--", "Dhuhr": "--:--",
                "Asr": "--:--", "Maghrib": "--:--", "Isha": "--:--"
            })

    season = "normal"
    season_title = "بث مباشر: من هدي النبوة والسيرة العطرة"
    if hijri_month == 9:
        season = "ramadan"
        season_title = "🌙 نفحات رمضانية | الصيام والقيام والقرآن 🌙"
    elif hijri_month == 12 and 1 <= hijri_day <= 13:
        season = "hajj"
        season_title = "🕋 أيام العشر المباركة | التكبير والعمل الصالح 🕋"
    elif hijri_month == 1 and 9 <= hijri_day <= 10:
        season = "ashura"
        season_title = "✨ نفحات عاشوراء | فضل الصيام والمغفرة ✨"
    elif is_friday:
        season = "friday"
        season_title = "🕌 جمعة مباركة | الصلاة على النبي ﷺ وساعة الاستجابة 🕌"

    return {
        "hijri_date": hijri_date_str or "قناة الهدي النبوي المباشرة",
        "season": season,
        "season_title": season_title,
        "time_period": time_period,
        "prayers": prayer_data
    }

def generate_assets():
    """توليد الصوت الهادئ + عناصر الزخرفة المتحركة (نجمة إسلامية وهلال وفانوس)"""
    if not os.path.exists("nature.mp3"):
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anoisesrc=color=pink:amplitude=0.04:duration=60",
            "-af", "lowpass=f=380,tremolo=f=0.2:d=0.4",
            "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"
        ], check=True)

    # رسم نجمة إسلامية ثمانية شفافة للدوران في الزوايا
    star_img = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(star_img)
    cx, cy, r_out, r_in = 70, 70, 58, 26
    pts = []
    for i in range(16):
        angle = math.radians(i * 22.5)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    d.polygon(pts, fill=(212, 175, 55, 190), outline=(255, 235, 150, 255))
    d.ellipse([cx-14, cy-14, cx+14, cy+14], fill=(11, 59, 45, 255), outline=(212, 175, 55, 255), width=2)
    star_img.save("islamic_star.png")

    # رسم هلال ذهبي متوهج
    crescent = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    dc = ImageDraw.Draw(crescent)
    dc.ellipse([15, 15, 125, 125], fill=(243, 208, 107, 230))
    dc.ellipse([38, 10, 132, 105], fill=(0, 0, 0, 0))
    crescent.save("crescent.png")

def fetch_hadiths_data():
    for url in HADITH_URLS:
        for _ in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except Exception:
                time.sleep(4)
    raise RuntimeError("فشل تحميل ملف الأحاديث.")

def get_active_groq_model(client):
    try:
        models = client.models.list().data
        excluded = ("whisper", "guard", "tts", "vision", "embed", "safeguard", "compound")
        text_models = [m.id for m in models if not any(x in m.id.lower() for x in excluded)]
        for preferred in ["llama-3.3", "llama-3.1-8b", "openai/gpt-oss-120b", "qwen", "mixtral", "gemma"]:
            for m_id in text_models:
                if preferred in m_id.lower():
                    return m_id
        if text_models:
            return text_models[0]
    except Exception:
        pass
    return "llama-3.1-8b-instant"

def fetch_diverse_program(context):
    """توليد برنامج تلفزيوني متنوع: أحاديث + سيرة نبوية + أسماء الله الحسنى + أسئلة دينية"""
    data = fetch_hadiths_data()
    short_hadiths = [h["text"] for h in data["hadiths"] if 80 < len(h["text"]) < 360]
    selected = random.sample(short_hadiths, 5)
    
    client = Groq(api_key=GROQ_KEY)
    active_model = get_active_groq_model(client)
    
    season_note = ""
    if context["season"] == "ramadan":
        season_note = "نحن في شهر رمضان المبارك، اجعل التأملات والفقرات مرتبطة بالصيام والقيام والقرآن."
    elif context["season"] == "friday":
        season_note = "اليوم هو يوم الجمعة المبارك، ركز على الصلاة على النبي ﷺ وفضائل الجمعة."
    elif context["season"] == "hajj":
        season_note = "نحن في عشر ذي الحجة المباركة، ركز على التكبير والأعمال الصالحة."

    prompt = f"""
    أنت معد قناة تلفزيونية إسلامية هادئة. {season_note}
    لديك 5 أحاديث صحيحة من البخاري:
    {json.dumps(selected, ensure_ascii=False)}
    
    المطلوب إنتاج 8 فقرات متنوعة ومشكّلة بالكامل:
    - الفقرات 1 إلى 5: كل فقرة لحديث من القائمة (احذف سلسلة الإسناد الطويلة وابدأ باسم الصحابي، ثم اكتب تأملاً إيمانياً من سطرين).
    - الفقرة 6: فقرة (من السيرة النبوية) تروي موقفاً مؤثراً من حياة النبي ﷺ وعبرته.
    - الفقرة 7: فقرة (أسماء الله الحسنى) تشرح اسماً من أسماء الله الحسنى وأثره في حياة المؤمن.
    - الفقرة 8: فقرة (سؤال وجواب ديني) تطرح سؤالاً دينياً هادفاً ثم الإجابة الصحيحة باختصار.

    التزم بالتنسيق التالي حرفياً لكل فقرة، وافصل بين كل فقرة والتي تليها بالرمز === :
    النوع: [حديث شريف / السيرة النبوية / أسماء الله الحسنى / سؤال وجواب]
    العنوان: [عنوان قصير من 4 كلمات]
    المتن: [نص الحديث أو الموقف أو السؤال]
    الفائدة: [التأمل الإيماني أو الإجابة في سطرين]
    ===
    """
    
    completion = client.chat.completions.create(
        model=active_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.65,
        max_tokens=4000
    )
    
    raw_text = completion.choices[0].message.content or ""
    raw_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    
    items = []
    for block in raw_text.split("==="):
        block = block.strip()
        if "المتن:" in block and "الفائدة:" in block:
            seg_type = "حديث شريف"
            title = "من هدي النبوة"
            if "النوع:" in block:
                seg_type = block.split("النوع:", 1)[1].split("\n")[0].strip()
            if "العنوان:" in block:
                title = block.split("العنوان:", 1)[1].split("\n")[0].strip()
            body = block.split("المتن:", 1)[1].split("الفائدة:", 1)[0].strip()
            benefit = block.split("الفائدة:", 1)[1].strip()
            if body and benefit:
                items.append({
                    "type": seg_type,
                    "title": title,
                    "body": body,
                    "benefit": benefit
                })
    if not items:
        raise ValueError("فشل توليد فقرات البرنامج.")
    return items

def draw_rtl(draw, text, x_center, y, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font, direction="rtl")
    w = bbox[2] - bbox[0]
    draw.text((x_center - w / 2, y), text, font=font, fill=fill, direction="rtl")

def create_tv_frame(item, index, context):
    # خلفية خضراء زمردية ملكية
    bg_color = "#093326" if context["season"] != "ramadan" else "#072B24"
    img = Image.new("RGB", (1280, 720), color=bg_color)
    draw = ImageDraw.Draw(img)
    
    # إطارات هندسية ذهبية
    draw.rectangle([18, 18, 1262, 702], outline="#D4AF37", width=4)
    draw.rectangle([28, 28, 1252, 692], outline="#1C6B53", width=2)
    
    # الشريط العلوي (الموسم + التاريخ الهجري + الفترة)
    draw.rectangle([28, 28, 1252, 92], fill="#052118")
    draw.line([(28, 92), (1252, 92)], fill="#D4AF37", width=2)

