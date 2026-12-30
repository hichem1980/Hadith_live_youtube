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
import arabic_reshaper
from bidi.algorithm import get_display
from groq import Groq

STREAM_KEY = os.environ.get("YOUTUBE_STREAM_KEY")
GROQ_KEY = os.environ.get("GROQ_API_KEY")

# بناء رابط البث ليوتيوب بدون إمكانية تشوهه أثناء النسخ
RTMP_SERVER = "".join(["rtmp://", "a.rtmp.", "youtube", ".com/live2"])
RTMP_URL = f"{RTMP_SERVER}/{STREAM_KEY}"

# بناء روابط الأحاديث الصحيحة كاملة دون تشوه
URL_1 = "".join(["https://", "cdn.jsdelivr", ".net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari.min.json"])
URL_2 = "".join(["https://", "raw.githubusercontent", ".com/fawazahmed0/hadith-api/1/editions/ara-bukhari.min.json"])
HADITH_URLS = [URL_1, URL_2]

def generate_ambient_sound():
    """توليد صوت خلفية هادئ محلياً لتجنب أعطال المواقع الخارجية"""
    if not os.path.exists("nature.mp3"):
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anoisesrc=color=pink:amplitude=0.05:duration=60",
            "-af", "lowpass=f=400,tremolo=f=0.2:d=0.4",
            "-c:a", "libmp3lame", "-b:a", "128k", "nature.mp3"
        ]
        subprocess.run(cmd, check=True)

def fetch_hadiths_data():
    """جلب الأحاديث مع التبديل التلقائي بين السيرفرات"""
    for url in HADITH_URLS:
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    return json.loads(response.read().decode("utf-8"))
            except Exception as e:
                print(f"محاولة {attempt + 1} فشلت للرابط {url}: {e}")
                time.sleep(5)
    raise RuntimeError("فشل تحميل ملف الأحاديث من جميع الروابط المتاحة.")

def get_active_groq_model(client):
    """جلب أفضل نموذج نصي مستقر ومتاح حالياً على Groq"""
    try:
        models = client.models.list().data
        excluded = ("whisper", "guard", "tts", "vision", "embed", "safeguard", "compound")
        text_models = [m.id for m in models if not any(x in m.id.lower() for x in excluded)]
        
        for preferred in ["llama-3.3", "llama-3.1-8b", "openai/gpt-oss-120b", "qwen", "mixtral", "gemma"]:
            for m_id in text_models:
                if preferred in m_id.lower():
                    print(f"تم اختيار النموذج النشط: {m_id}")
                    return m_id
        if text_models:
            return text_models[0]
    except Exception as e:
        print(f"تعذر جلب القائمة، استخدام الاحتياطي: {e}")
    return "llama-3.1-8b-instant"

def fetch_and_rewrite_hadiths():
    data = fetch_hadiths_data()
    
    short_hadiths = [h["text"] for h in data["hadiths"] if 80 < len(h["text"]) < 400]
    selected = random.sample(short_hadiths, 10)
    
    client = Groq(api_key=GROQ_KEY)
    active_model = get_active_groq_model(client)
    
    prompt = f"""
    أنت معد برامج دينية هادئة. لديك قائمة من الأحاديث النبوية الصحيحة:
    {json.dumps(selected, ensure_ascii=False)}
    
    المطلوب لكل حديث:
    - استخرج نص الحديث بدءاً من اسم الصحابي (احذف سلسلة الإسناد الطويلة) واضبطه بالتشكيل.
    - اكتب بأسلوبك الخاص (سطرين) تأملاً إيمانياً وفائدة عملية مستنبطة من الحديث، مشكّلة.
    
    التزم بالتنسيق التالي حرفياً لكل حديث، وافصل بين كل حديث والذي يليه بالرمز === :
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
            parts = block.split("التأمل:", 1)
            hadith_part = parts[0].replace("الحديث:", "").strip()
            reflection_part = parts[1].strip()
            if hadith_part and reflection_part:
                items.append({
                    "hadith": hadith_part,
                    "reflection": reflection_part,
                    "source": "صحيح البخاري"
                })
                
    if not items:
        raise ValueError(f"فشل استخراج الأحاديث من الرد. النص المستلم: {raw_text[:200]}")
        
    return items

    
def fix_arabic(text):
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)

def create_frame(hadith, reflection, source, index):
    img = Image.new("RGB", (1280, 720), color="#FDF6E3")
    draw = ImageDraw.Draw(img)
    
    draw.rectangle([30, 30, 1250, 690], outline="#B58900", width=6)
    draw.rectangle([45, 45, 1235, 675], outline="#268BD2", width=2)
    
    font_main = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf", 36)
    font_ref = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 28)
    font_sub = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf", 24)
    
    lines = textwrap.wrap(hadith, width=50)
    y_text = 220 - (len(lines) * 25)
    
    for line in lines:
        fixed_line = fix_arabic(line)
        bbox = draw.textbbox((0, 0), fixed_line, font=font_main)
        w = bbox[2] - bbox[0]
        draw.text(((1280 - w) / 2, y_text), fixed_line, font=font_main, fill="#2C3E50")
        y_text += 58
        
    y_text += 25
    ref_lines = textwrap.wrap(reflection, width=60)
    for r_line in ref_lines:
        fixed_r = fix_arabic(r_line)
        bbox_r = draw.textbbox((0, 0), fixed_r, font=font_ref)
        w_r = bbox_r[2] - bbox_r[0]
        draw.text(((1280 - w_r) / 2, y_text), fixed_r, font=font_ref, fill="#586E75")
        y_text += 45

    fixed_source = fix_arabic(f"({source})")
    bbox_s = draw.textbbox((0, 0), fixed_source, font=font_sub)
    w_s = bbox_s[2] - bbox_s[0]
    draw.text(((1280 - w_s) / 2, y_text + 20), fixed_source, font=font_sub, fill="#B58900")
    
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
        img_path = create_frame(item["hadith"], item["reflection"], item["source"], i)
        audio_path = await generate_voice(item["hadith"], item["reflection"], i)
        clip_path = f"clip_{i}.mp4"
        
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", img_path,
            "-i", audio_path,
            "-stream_loop", "-1", "-i", "nature.mp3",
            "-filter_complex",
            "[0:v]zoompan=z='min(zoom+0.0005,1.08)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1280x720[v];"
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
