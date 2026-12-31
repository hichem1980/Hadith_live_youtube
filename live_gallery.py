import asyncio, datetime, json, math, os, random, re, subprocess, textwrap, time, urllib.request
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from groq import Groq

RTMP = "".join(("rtmp://", "a.rtmp.", "youtube", ".com/live2/", str(os.environ.get("YOUTUBE_STREAM_KEY"))))
GROQ_KEY = os.environ.get("GROQ_API_KEY")
HURLS = ("".join(("https://", "cdn.jsdelivr", ".net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.min.json")), "".join(("https://", "raw.githubusercontent", ".com/fawazahmed0/hadith-api/1/editions/ara-bukhari.min.json")))
CITIES = ({"n": "الجزائر العاصمة", "c": "Algiers", "co": "Algeria", "m": 3}, {"n": "مكة المكرمة", "c": "Makkah", "co": "Saudi Arabia", "m": 4}, {"n": "القاهرة", "c": "Cairo", "co": "Egypt", "m": 5}, {"n": "الرياض", "c": "Riyadh", "co": "Saudi Arabia", "m": 4}, {"n": "القدس الشريف", "c": "Jerusalem", "co": "Palestine", "m": 3})
CATS = ("Al-Masjid_an-Nabawi", "Masjid_al-Haram", "Al-Aqsa_Mosque", "Djamaa_el_Djazaïr", "Al-Azhar_Mosque", "Islamic_architecture")
BKP = (
    {"t": "حديث شريف", "ti": "الإخلاص أساس القبول", "b": "عَنْ عُمَرَ بْنِ الْخَطَّابِ رَضِيَ اللَّهُ عَنْهُ قَالَ: سَمِعْتُ رَسُولَ اللَّهِ ﷺ يَقُولُ: إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى.", "ben": "النية الصالحة تحول العادات اليومية إلى عبادات يثاب عليها المسلم، فاجعل قصدك في كل عمل وجه الله تعالى."},
    {"t": "حديث شريف", "ti": "أحب الأعمال إلى الله", "b": "عَنْ عَائِشَةَ رَضِيَ اللَّهُ عَنْهَا أَنَّ النَّبِيَّ ﷺ قَالَ: أَحَبُّ الأَعْمَالِ إِلَى اللَّهِ أَدْوَمُهَا وَإِنْ قَلَّ.", "ben": "الاستمرار على ورد يومي يسير من القرآن والذكر والصدقة خير وأعظم بركة من الانقطاع بعد جهد كبير."},
    {"t": "حديث شريف", "ti": "فضل الذكر والطمأنينة", "b": "عَنْ أَبِي هُرَيْرَةَ رَضِيَ اللَّهُ عَنْهُ قَالَ: قَالَ النَّبِيُّ ﷺ: كَلِمَتَانِ خَفِيفَتَانِ عَلَى اللِّسَانِ، ثَقِيلَتَانِ فِي الْمِيزَانِ، حَبِيبَتَانِ إِلَى الرَّحْمَنِ: سُبْحَانَ اللَّهِ وَبِحَمْدِهِ، سُبْحَانَ اللَّهِ الْعَظِيمِ.", "ben": "اغتنم أوقات فراغك وانتظارك بترديد هذه الكلمات اليسيرة التي تملأ ميزان حسناتك وتشرح صدرك."}
)

def get_bg(idx):
    cat = CATS[idx % len(CATS)]
    api = "".join(("https://", "commons.wikimedia", ".org/w/api.php?action=query&generator=categorymembers&gcmtitle=Category:", cat, "&gcmtype=file&gcmlimit=20&prop=imageinfo&iiprop=url|size&iiurlwidth=1280&format=json"))
    try:
        pages = json.loads(urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "IslamicLiveTV/1.0"}), timeout=15).read().decode()).get("query", {}).get("pages", {})
        urls = [ii.get("thumburl", "") for p in pages.values() for ii in p.get("imageinfo", ()) if ii.get("width", 0) >= 1000 and ii.get("width", 0) > ii.get("height", 0) and ii.get("thumburl", "").lower().endswith((".jpg", ".jpeg"))]
        if urls:
            fn = f"bg_{idx}.jpg"
            urllib.request.urlretrieve(random.choice(urls), fn)
            return fn
    except Exception:
        pass
    return None

def get_ctx():
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    tp = "أذكار الصباح" if 4 <= now.hour < 12 else ("أذكار المساء" if 12 <= now.hour < 18 else "أذكار الليل")
    pd, hd, hm = [], "", 0
    for c in CITIES:
        try:
            u = "".join(("http://", "api.aladhan", ".com/v1/timingsByCity?city=", urllib.request.quote(c["c"]), "&country=", urllib.request.quote(c["co"]), "&method=", str(c["m"])))
            res = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read().decode()).get("data", {})
            t, h = res.get("timings", {}), res.get("date", {}).get("hijri", {})
            if not hd and h:
                hd = f"{h.get('weekday', {}).get('ar', '')} {h.get('day', '')} {h.get('month', {}).get('ar', '')} {h.get('year', '')} هـ"
                hm = int(h.get("month", {}).get("number", 0))
            pd.append({"city": c["n"], "Fajr": t.get("Fajr", "--:--"), "Dhuhr": t.get("Dhuhr", "--:--"), "Asr": t.get("Asr", "--:--"), "Maghrib": t.get("Maghrib", "--:--"), "Isha": t.get("Isha", "--:--")})
        except Exception:
            pd.append({"city": c["n"], "Fajr": "--:--", "Dhuhr": "--:--", "Asr": "--:--", "Maghrib": "--:--", "Isha": "--:--"})
    st = "🌙 نفحات رمضانية 🌙" if hm == 9 else ("🕌 جمعة مباركة | الصلاة على النبي ﷺ 🕌" if now.weekday() == 4 else "بث مباشر: من هدي النبوة والسيرة العطرة")
    return {"hd": hd or "قناة الهدي النبوي", "st": st, "tp": tp, "prayers": pd}

def get_it():
    try:
        data = None
        for u in HURLS:
            try:
                data = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode())
                break
            except Exception:
                continue
        if not data:
            return BKP
        sel = random.sample([h["text"] for h in data.get("hadiths", ()) if 80 < len(h.get("text", "")) < 360], 6)
        cl = Groq(api_key=GROQ_KEY)
        mods = [m.id for m in cl.models.list().data if not any(x in m.id.lower() for x in ("whisper", "guard", "tts", "vision", "embed", "safeguard"))]
        mid = next((m for p in ("llama-3.3", "llama-3.1-8b", "openai/gpt-oss-120b", "qwen") for m in mods if p in m.lower()), mods[0] if mods else "llama-3.1-8b-instant")
        pr = f"لديك 6 أحاديث: {json.dumps(sel, ensure_ascii=False)}\nاكتب لكل حديث: العنوان (4 كلمات)، المتن (من اسم الصحابي بالتشكيل)، الفائدة (سطرين بالتشكيل). افصل بـ === بالتنسيق:\nالعنوان: ...\nالمتن: ...\nالفائدة: ...\n==="
        res = re.sub(r"<think>.*?</think>", "", cl.chat.completions.create(model=mid, messages=[{"role": "user", "content": pr}], temperature=0.6, max_tokens=3500).choices[0].message.content or "", flags=re.DOTALL)
        out = []
        for b in res.split("==="):
            if "المتن:" in b and "الفائدة:" in b:
                t = b.split("العنوان:", 1)[1].split("\n")[0].strip() if "العنوان:" in b else "من هدي النبوة"
                bd = b.split("المتن:", 1)[1].split("الفائدة:", 1)[0].strip()
                bn = b.split("الفائدة:", 1)[1].strip()
                if bd and bn:
                    out.append({"t": "حديث شريف", "ti": t, "b": bd, "ben": bn})
        if len(out) >= 3:
            return out
    except Exception:
        pass
    return BKP

def rtl(d, txt, xc, y, f, c):
    x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=f, direction="rtl")
    d.text((xc - (x1 - x0) / 2, y), txt, font=f, fill=c, direction="rtl")

async def run():
    subprocess.run(("ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.04:duration=60", "-af", "lowpass=f=380,tremolo=f=0.2:d=0.4", "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"), check=True)
    si = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(si).polygon([(75 + (46 if i % 2 == 0 else 20) * math.cos(math.radians(i * 22.5)), 75 + (46 if i % 2 == 0 else 20) * math.sin(math.radians(i * 22.5))) for i in range(16)], fill=(212, 175, 55, 210), outline=(255, 235, 150, 255))
    si.save("star.png")
    ctx, items, clips = get_ctx(), get_it(), []
    ft = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 22)
    fm = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 30)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 24)
    tk = f"  ۞  سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ  ۞  اللَّهُمَّ صَلِّ وَسَلِّمْ عَلَى نَبِيِّنَا مُحَمَّدٍ  ۞  {ctx['st']}  ۞  "
    tw = int(ImageDraw.Draw(Image.new("RGBA", (10, 10))).textbbox((0, 0), tk, font=ft, direction="rtl")[2]) + 200
    ti = Image.new("RGBA", (tw, 46), (0, 0, 0, 0))
    ImageDraw.Draw(ti).text((100, 6), tk, font=ft, fill=(243, 208, 107, 255), direction="rtl")
    ti.save("tk.png")
    for i, it in enumerate(items):
        ap = f"v_{i}.mp3"
        try:
            await edge_tts.Communicate(f"{it['ti']}. {it['b']} ... {it['ben']}", "ar-SA-HamedNeural", rate="-10%", pitch="-6Hz").save(ap)
        except Exception:
            continue
        img = Image.new("RGB", (1280, 720), "#093326")
        d = ImageDraw.Draw(img)
        d.rectangle((18, 18, 1262, 702), outline="#D4AF37", width=4)
        d.rectangle((28, 28, 1252, 92), fill="#052118")
        d.rectangle((975, 105, 1240, 565), fill="#06261C", outline="#D4AF37", width=2)
        d.rectangle((42, 105, 960, 415), fill="#0B3B2D", outline="#1F7A5E", width=2)
        d.rectangle((240, 95, 760, 140), fill="#D4AF37")
        d.rectangle((42, 428, 960, 565), fill="#06261C", outline="#D4AF37", width=2)
        d.rectangle((28, 580, 1252, 692), fill="#041A13")
        rtl(d, f"{ctx['st']}  |  {ctx['hd']}  |  {ctx['tp']}", 640, 43, ft, "#F3D06B")
        ci = ctx["prayers"][i % len(ctx["prayers"])]
        rtl(d, f"مواقيت الصلاة: {ci['city']}", 1107, 115, ft, "#F3D06B")
        yp = 175
        for sn, st in (("الفجر", ci["Fajr"]), ("الظهر", ci["Dhuhr"]), ("العصر", ci["Asr"]), ("المغرب", ci["Maghrib"]), ("العشاء", ci["Isha"])):
            d.rectangle((990, yp - 5, 1225, yp + 45), fill="#0A3628")
            rtl(d, f"{sn} : {st}", 1107, yp + 3, ft, "#FFFFFF")
            yp += 72
        rtl(d, f"✦ {it['t']} : {it['ti']} ✦", 500, 102, ft, "#052118")
        lns = textwrap.wrap(it["b"], width=46)
        yt = max(155, 265 - len(lns) * 24)
        for ln in lns[:5]:
            rtl(d, ln, 500, yt, fm, "#FFFFFF")
            yt += 48
        rtl(d, "« الفائدة الإيمانية والعبرة »", 500, 434, ft, "#F3D06B")
        yr = 472
        for rl in textwrap.wrap(it["ben"], width=58)[:2]:
            rtl(d, rl, 500, yr, fr, "#D8F3EA")
            yr += 40
        fp = f"f_{i}.png"
        img.save(fp)
        bg = get_bg(i)
        if bg:
            Image.blend(Image.open(bg).convert("RGB").resize((1280, 720)), Image.open(fp).convert("RGB"), 0.72).save(fp)
