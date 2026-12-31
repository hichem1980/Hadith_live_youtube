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

BACKUP_ITEMS = [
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
    },
    {
        "type": "حديث شريف",
        "title": "الرفق ما كان في شيء إلا زانه",
        "body": "عَنْ عَائِشَةَ رَضِيَ اللَّهُ عَنْهَا أَنَّ رَسُولَ اللَّهِ ﷺ قَالَ: إِنَّ اللَّهَ رَفِيقٌ يُحِبُّ الرِّفْقَ فِي الأَمْرِ كُلِّهِ.",
        "benefit": "اللين وحسن التعامل مع الأهل والناس مفتاح القلوب وسبب في تيسير الأمور ونيل محبة الله."
    },
    {
        "type": "أسماء الله الحسنى",
        "title": "اسم الله اللطيف",
        "body": "اللَّطِيفُ هُوَ الَّذِي يَرْفُقُ بِعِبَادِهِ وَيُوصِلُ إِلَيْهِمُ الْخَيْرَ مِنْ حَيْثُ لَا يَشْعُرُونَ، وَيَعْلَمُ دَقَائِقَ الْأُمُورِ وَخَفَايَاهَا.",
        "benefit": "من أيقن بلطف الله اطمأن قلبه عند الشدائد، وعلم أن تدبير الله له خير من تدبيره لنفسه."
    },
    {
        "type": "من السيرة النبوية",
        "title": "رحمته ﷺ بالصغار",
        "body": "كَانَ النَّبِيُّ ﷺ يُطِيلُ السُّجُودَ أَحْيَانًا إِذَا ارْتَحَلَ الْحَسَنُ أَوِ الْحُسَيْنُ عَلَى ظَهْرِهِ، كَرَاهِيَةَ أَنْ يُعَجِّلَهُ حَتَّى يَقْضِيَ حَاجَتَهُ.",
        "benefit": "الرحمة بالأبناء ومراعاة مشاعرهم من أعظم سمات القدوة النبوية في بناء الأسرة السعيدة."
    }
]

def get_islamic_context():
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
    if not os.path.exists("nature.mp3"):
        subprocess.run([
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anoisesrc=color=pink:amplitude=0.04:duration=60",
            "-af", "lowpass=f=380,tremolo=f=0.2:d=0.4",
            "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"
        ], check=True)

    star_img = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(star_img)
    cx, cy, r_out, r_in = 70, 70, 58, 26
    pts = []
    for i in range(16):
        angle = math.radians(i * 22.5)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    d.polygon(pts, fill=(212, 175, 55, 190), outline=(255, 235, 150, 255))
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(11, 59, 45, 255), outline=(212, 175, 55, 255), width=2)
    star_img.save("islamic_star.png")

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
    return None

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
    try:
        data = fetch_hadiths_data()
        if not data:
            return BACKUP_ITEMS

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

        lines_prompt = [
            f"أنت معد قناة تلفزيونية إسلامية هادئة. {season_note}",
            f"لديك 5 أحاديث صحيحة من البخاري: {json.dumps(selected, ensure_ascii=False)}",
            "المطلوب إنتاج 8 فقرات متنوعة ومشكّلة بالكامل:",
            "- الفقرات 1 إلى 5: كل فقرة لحديث من القائمة (احذف سلسلة الإسناد الطويلة وابدأ باسم الصحابي، ثم اكتب تأملاً إيمانياً من سطرين).",
            "- الفقرة 6: فقرة (من السيرة النبوية) تروي موقفاً مؤثراً من حياة النبي ﷺ وعبرته.",
            "- الفقرة 7: فقرة (أسماء الله الحسنى) تشرح اسماً من أسماء الله الحسنى وأثره في حياة المؤمن.",
            "- الفقرة 8: فقرة (سؤال وجواب ديني) تطرح سؤالاً دينياً هادفاً ثم الإجابة الصحيحة باختصار.",
            "التزم بالتنسيق التالي حرفياً لكل فقرة، وافصل بين كل فقرة والتي تليها بالرمز === :",
            "النوع: [حديث شريف / السيرة النبوية / أسماء الله الحسنى / سؤال وجواب]",
            "العنوان: [عنوان قصير من 4 كلمات]",
            "المتن: [نص الحديث أو الموقف أو السؤال]",
            "الفائدة: [التأمل الإيماني أو الإجابة في سطرين]",
            "==="
        ]
        prompt = "\n".join(lines_prompt)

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
        if len(items) >= 3:
            return items
    except Exception as e:
        print(f"تفعيل مخزون الطوارئ المحلي بسبب: {e}")
    return BACKUP_ITEMS

def draw_rtl(draw, text, x_center, y, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font, direction="rtl")
    w = bbox[2] - bbox[0]
    draw.text((x_center - w / 2, y), text, font=font, fill=fill, direction="rtl")

def create_tv_frame(item, index, context):
    bg_color = "#093326" if context["season"] != "ramadan" else "#072B24"
    img = Image.new("RGB", (1280, 720), color=bg_color)
    draw = ImageDraw.Draw(img)
    
    draw.rectangle([18, 18, 1262, 702], outline="#D4AF37", width=4)
    draw.rectangle([28, 28, 1252, 692], outline="#1C6B53", width=2)
    
    draw.rectangle([28, 28, 1252, 92], fill="#052118")
    draw.line([(28, 92), (1252, 92)], fill="#D4AF37", width=2)

    draw.rectangle([975, 105, 1240, 565], fill="#06261C", outline="#D4AF37", width=2)
    draw.rectangle([975, 105, 1240, 155], fill="#0D4735")
    
    draw.rectangle([42, 105, 960, 415], fill="#0B3B2D", outline="#1F7A5E", width=2)
    draw.rectangle([240, 95, 760, 140], fill="#D4AF37", outline="#FFF2B2", width=2)

    draw.rectangle([42, 428, 960, 565], fill="#06261C", outline="#D4AF37", width=2)

    draw.rectangle([28, 580, 1252, 692], fill="#041A13")
    draw.line([(28, 580), (1252, 580)], fill="#D4AF37", width=2)

    font_top = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 23)
    font_badge = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 24)
    font_main = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 31)
    font_ref = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 24)
    font_prayer_title = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 23)
    font_prayer = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 22)

    top_text = f"{context['season_title']}   |   {context['hijri_date']}   |   {context['time_period']}"
    draw_rtl(draw, top_text, 640, 44, font_top, "#F3D06B")

    city_info = context["prayers"][index % len(context["prayers"])]
    draw_rtl(draw, f"مواقيت الصلاة: {city_info['city']}", 1107, 114, font_prayer_title, "#F3D06B")
    
    salawat = [
        ("الفجر", city_info["Fajr"]),
        ("الظهر", city_info["Dhuhr"]),
        ("العصر", city_info["Asr"]),
        ("المغرب", city_info["Maghrib"]),
        ("العشاء", city_info["Isha"])
    ]
    y_p = 175
    for s_name, s_time in salawat:
        draw.rectangle([990, y_p - 5, 1225, y_p + 45], fill="#0A3628", outline="#195945", width=1)
        draw_rtl(draw, f"{s_name} :  {s_time}", 1107, y_p + 3, font_prayer, "#FFFFFF")
        y_p += 72

    draw_rtl(draw, f"✦ {item['type']} : {item['title']} ✦", 500, 102, font_badge, "#052118")

    lines = textwrap.wrap(item["body"], width=46)
    y_text = 265 - (len(lines) * 24)
    if y_text < 155:
        y_text = 155
    for line in lines[:5]:
        draw_rtl(draw, line, 500, y_text, font_main, "#FFFFFF")
        y_text += 48

    draw_rtl(draw, "« الفائدة الإيمانية والعبرة »", 500, 434, font_prayer_title, "#F3D06B")
    ref_lines = textwrap.wrap(item["benefit"], width=58)
    y_ref = 472
    for r_line in ref_lines[:2]:
        draw_rtl(draw, r_line, 500, y_ref, font_ref, "#D8F3EA")
        y_ref += 40

    img_path = f"tv_frame_{index}.png"
    img.save(img_path)
    return img_path

def create_ticker_strip(context):
    azkar_full = (
        "   ۞   سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ   "
        "۞   اللَّهُمَّ صَلِّ وَسَلِّمْ وَبَارِكْ عَلَى نَبِيِّنَا مُحَمَّدٍ وَعَلَى آلِهِ وَصَحْبِهِ أَجْمَعِينَ   "
        "۞   أَسْتَغْفِرُ اللَّهَ الْعَظِيمَ الَّذِي لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ   "
        "۞   لَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِاللَّهِ الْعَلِيِّ الْعَظِيمِ   "
        "۞   رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ   "
        f"۞   {context['season_title']}   ۞   "
    )
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 26)
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    bbox = dd.textbbox((0, 0), azkar_full, font=font, direction="rtl")
    w = int(bbox[2] - bbox[0]) + 200
    
    strip = Image.new("RGBA", (w, 46), (0, 0, 0, 0))
    ds = ImageDraw.Draw(strip)
    ds.text((100, 4), azkar_full, font=font, fill=(243, 208, 107, 255), direction="rtl")
    strip.save("ticker.png")

async def generate_voice_safe(item, index):
    full_speech = f"{item['type']}، {item['title']}. {item['body']} ... ... {item['benefit']}"
    voices = ["ar-SA-HamedNeural", "ar-EG-ShakirNeural", "ar-AE-HamdanNeural"]
    audio_path = f"tv_voice_{index}.mp3"
    
    for attempt in range(3):
        try:
            voice = voices[attempt % len(voices)]
            communicate = edge_tts.Communicate(full_speech, voice, rate="-10%", pitch="-6Hz")
            await communicate.save(audio_path)
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
                return audio_path
        except Exception as e:
            print(f"محاولة الصوت {attempt + 1} فشلت للفقرة {index}: {e}")
            await asyncio.sleep(4)
    return None

async def main():
    generate_assets()
    context = get_islamic_context()
    create_ticker_strip(context)
    items = fetch_diverse_program(context)
    clip_files = []
    
    for i, item in enumerate(items):
        audio_path = await generate_voice_safe(item, i)
        if not audio_path:
            continue
            
        img_path = create_tv_frame(item, i, context)
        clip_path = f"tv_clip_{i}.mp4"
        
        filter_complex = (
            "[0:v]scale=1280:720[bg];"
            "[3:v]format=rgba,rotate=t*0.5:c=none:ow=rotw(t*0.5):oh=roth(t*0.5)[star1];"
            "[3:v]format=rgba,rotate=-t*0.5:c=none:ow=rotw(-t*0.5):oh=roth(-t*0.5)[star2];"
            "[4:v]format=rgba,scale=90:90[moon];"
            "[1:a]showwaves=s=1180x38:mode=cline:colors=0xD4AF37@0.85:rate=24[waves];"
            "[bg][star1]overlay=x=45-overlay_w/2+50:y=115-overlay_h/2+50[v1];"
            "[v1][star2]overlay=x=955-overlay_w/2-50:y=115-overlay_h/2+50[v2];"
            "[v2][moon]overlay=x=48:y=432[v3];"
            "[v3][waves]overlay=x=50:y=588[v4];"
            "[v4][5:v]overlay=x='mod(t*90, W+w)-w':y=638[vout];"
            "[2:a]volume=0.22[amb];[1:a][amb]amix=inputs=2:duration=first[aout]"
        )
        
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_path,
            "-i", audio_path,
            "-stream_loop", "-1", "-i", "nature.mp3",
            "-loop", "1", "-i", "islamic_star.png",
            "-loop", "1", "-i", "crescent.png",
            "-loop", "1", "-i", "ticker.png",
            "-filter_complex", filter_complex,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-g", "48",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", clip_path
        ]
        subprocess.run(cmd, check=True)
        clip_files.append(f"file '{clip_path}'")

    if not clip_files:
        raise RuntimeError("لم يتم توليد أي مقطع فيديو للبث.")

    with open("tv_playlist.txt", "w") as f:
        f.write("\n".join(clip_files))

    stream_cmd = [
        "ffmpeg", "-re", "-stream_loop", "-1",
        "-f", "concat", "-safe", "0", "-i", "tv_playlist.txt",
        "-t", "21000",
        "-c", "copy", "-f", "flv", RTMP_URL
    ]
    subprocess.run(stream_cmd)

if __name__ == "__main__":
    asyncio.run(main())
