import asyncio
import json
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

def generate_ambient_sound():
    if not os.path.exists("nature.mp3"):
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anoisesrc=color=pink:amplitude=0.05:duration=60",
            "-af", "lowpass=f=400,tremolo=f=0.2:d=0.4",
            "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"
        ]
        subprocess.run(cmd, check=True)

def fetch_hadiths_data():
    for url in HADITH_URLS:
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    return json.loads(response.read().decode("utf-8"))
            except Exception as e:
                print(f"محاولة {attempt + 1} فشلت: {e}")
                time.sleep(5)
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

def fetch_and_rewrite_hadiths():
    data = fetch_hadiths_data()
    short_hadiths = [h["text"] for h in data["hadiths"] if 80 < len(h["text"]) < 380]
    selected = random.sample(short_hadiths, 10)
    
    client = Groq(api_key=GROQ_KEY)
    active_model = get_active_groq_model(client)
    
    prompt = f"""
    أنت معد برامج دينية هادئة. لديك قائمة من الأحاديث النبوية الصحيحة:
    {json.dumps(selected, ensure_ascii=False)}
    
    المطلوب لكل حديث:
    - استخرج نص الحديث بدءاً من اسم الصحابي (احذف سلسلة الإسناد الطويلة) واضبطه بالتشكيل.
    - اكتب بأسلوبك الخاص (سطرين) تأملاً إيمانياً وفائدة عملية مستنبطة من الحديث، مشكّلة.
    - اكتب عنواناً قصيراً لموضوع الحديث (3 إلى 5 كلمات) مثل: فضل الصبر، بر الوالدين، حسن الخلق.
    
    التزم بالتنسيق التالي حرفياً لكل حديث، وافصل بين كل حديث والذي يليه بالرمز === :
    الموضوع: [عنوان الموضوع]
    الحديث: [نص الحديث هنا]
    التأمل: [نص التأمل هنا]
    ===
    """
    
    completion = client.chat.completions.create(
        model=active_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=4000
    )
    
    raw_text = completion.choices[0].message.content or ""
    raw_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    
    items = []
    for block in raw_text.split("==="):
        block = block.strip()
        if "الحديث:" in block and "التأمل:" in block:
            topic = "من هدي النبوة"
            if "الموضوع:" in block:
                t_parts = block.split("الحديث:", 1)
                topic = t_parts[0].replace("الموضوع:", "").strip()
                rest = t_parts[1]
            else:
                rest = block.split("الحديث:", 1)[1]
                
            parts = rest.split("التأمل:", 1)
            hadith_part = parts[0].strip()
            reflection_part = parts[1].strip()
            if hadith_part and reflection_part:
                items.append({
                    "topic": topic,
                    "hadith": hadith_part,
                    "reflection": reflection_part,
                    "source": "صحيح البخاري"
                })
                
    if not items:
        raise ValueError("فشل استخراج الأحاديث من الرد.")
    return items

def draw_centered_arabic(draw, text, y, font, fill):
    # كتابة النص العربي مباشرة دون عكس يدوي لأن Pillow يدعم العربية تلقائياً
    bbox = draw.textbbox((0, 0), text, font=font, direction="rtl")
    w = bbox[2] - bbox[0]
    draw.text(((1280 - w) / 2, y), text, font=font, fill=fill, direction="rtl")

def create_frame(item, index):
    # خلفية خضراء زمردية داكنة مريحة للعين
    img = Image.new("RGB", (1280, 720), color="#0B3B2D")
    draw = ImageDraw.Draw(img)
    
    # إطار خارجي ذهبي مزدوج
    draw.rectangle([25, 25, 1255, 695], outline="#D4AF37", width=5)
    draw.rectangle([38, 38, 1242, 682], outline="#1E6B52", width=2)
    
    # شريط علوي للموضوع والمصدر
    draw.rectangle([38, 38, 1242, 105], fill="#07281E")
    draw.line([(38, 105), (1242, 105)], fill="#D4AF37", width=2)
    
    # صندوق سفلي للفائدة والتأمل
    draw.rectangle([60, 440, 1220, 610], fill="#082E23", outline="#D4AF37", width=2)
    
    # شريط الذكر والتسبيح في الأسفل
    draw.rectangle([38, 625, 1242, 682], fill="#07281E")
    draw.line([(38, 625), (1242, 625)], fill="#D4AF37", width=2)

    font_header = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 28)
    font_main = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 34)
    font_ref_title = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 24)
    font_ref = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 26)
    font_footer = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 23)

    # 1. كتابة العنوان العلوي
    header_text = f"✦ {item['topic']}  |  المصدر: {item['source']} ✦"
    draw_centered_arabic(draw, header_text, 52, font_header, "#F3D06B")

    # 2. كتابة الحديث النبوي في المنتصف باللون الأبيض الناصع
    lines = textwrap.wrap(item["hadith"], width=55)
    y_text = 265 - (len(lines) * 28)
    if y_text < 125:
        y_text = 125
        
    for line in lines[:5]:
        draw_centered_arabic(draw, line, y_text, font_main, "#FFFFFF")
        y_text += 54

    # 3. كتابة الفائدة والتأمل داخل الصندوق السفلي
    draw_centered_arabic(draw, "« الفائدة الإيمانية والتأمل »", 450, font_ref_title, "#F3D06B")
    ref_lines = textwrap.wrap(item["reflection"], width=68)
    y_ref = 492
    for r_line in ref_lines[:2]:
        draw_centered_arabic(draw, r_line, y_ref, font_ref, "#E0F2EC")
        y_ref += 44

    # 4. شريط الأذكار في أسفل الشاشة
    azkar_list = [
        "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ",
        "اللَّهُمَّ صَلِّ وَسَلِّمْ وَبَارِكْ عَلَى نَبِيِّنَا مُحَمَّدٍ",
        "أَسْتَغْفِرُ اللَّهَ الْعَظِيمَ وَأَتُوبُ إِلَيْهِ",
        "لَا إِلَهَ إِلَّا أَنْتَ سُبْحَانَكَ إِنِّي كُنْتُ مِنَ الظَّالِمِينَ"
    ]
    zikr = azkar_list[index % len(azkar_list)]
    draw_centered_arabic(draw, f"۞  {zikr}  ۞", 636, font_footer, "#D4AF37")
    
    img_path = f"frame_{index}.png"
    img.save(img_path)
    return img_path

async def generate_voice(hadith, reflection, index):
    full_speech = f"{hadith} ... ... {reflection}"
    voice = "ar-SA-HamedNeural"
    communicate = edge_tts.Communicate(full_speech, voice, rate="-12%", pitch="-8Hz")
    audio_path = f"voice_{index}.mp3"
    await communicate.save(audio_path)
    return audio_path

async def main():
    generate_ambient_sound()
    items = fetch_and_rewrite_hadiths()
    clip_files = []
    
    for i, item in enumerate(items):
        img_path = create_frame(item, i)
        audio_path = await generate_voice(item["hadith"], item["reflection"], i)
        clip_path = f"clip_{i}.mp4"
        
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_path,
            "-i", audio_path,
            "-stream_loop", "-1", "-i", "nature.mp3",
            "-filter_complex",
            "[0:v]zoompan=z='min(zoom+0.0004,1.06)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1280x720[v];"
            "[2:a]volume=0.25[bg];[1:a][bg]amix=inputs=2:duration=first[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-g", "48",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", clip_path
        ]
        subprocess.run(cmd, check=True)
        clip_files.append(f"file '{clip_path}'")

    with open("playlist.txt", "w") as f:
        f.write("\n".join(clip_files))

    stream_cmd = [
        "ffmpeg", "-re", "-stream_loop", "-1",
        "-f", "concat", "-safe", "0", "-i", "playlist.txt",
        "-t", "20700",
        "-c", "copy", "-f", "flv", RTMP_URL
    ]
    subprocess.run(stream_cmd)

if __name__ == "__main__":
    asyncio.run(main())
