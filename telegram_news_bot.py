# ============================================
# AUTOMATED News Generator with Telegram Bot
# Sends videos, images, and captions directly to your Telegram
# ============================================
import subprocess
import sys
import os
import requests
import re
import random
import time
import schedule
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from bs4 import BeautifulSoup

# ============================================
# TELEGRAM CONFIGURATION
# ============================================
# Get these from @BotFather on Telegram
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', 'YOUR_CHAT_ID_HERE')

# Instructions will be printed if tokens are not set
if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE' or TELEGRAM_CHAT_ID == 'YOUR_CHAT_ID_HERE':
    print("\n" + "="*70)
    print("⚠️ TELEGRAM NOT CONFIGURED!")
    print("="*70)
    print("\nTo enable Telegram notifications:")
    print("\n1. Create a Telegram Bot:")
    print("   - Open Telegram, search for @BotFather")
    print("   - Send: /newbot")
    print("   - Follow instructions")
    print("   - Copy the bot token")
    print("\n2. Get your Chat ID:")
    print("   - Search for @userinfobot on Telegram")
    print("   - Start chat and it will show your ID")
    print("\n3. Set Environment Variables in Render:")
    print("   - TELEGRAM_BOT_TOKEN = your_bot_token")
    print("   - TELEGRAM_CHAT_ID = your_chat_id")
    print("\n" + "="*70 + "\n")

# ============================================
# CONFIGURATION
# ============================================
OUTPUT_FOLDER = os.getenv('OUTPUT_FOLDER', 'output_videos')
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

TARGET_WIDTH = 1080 
TARGET_HEIGHT = 1920
VIDEO_DURATION = 10

NEWS_SOURCES = [
    "https://www.onlinekhabar.com/",
    "https://ekantipur.com/",
    "https://www.setopati.com/",
    "https://ratopati.com/",
    "https://www.deshsanchar.com/",
]

PROCESSED_ARTICLES_FILE = os.path.join(OUTPUT_FOLDER, "processed_articles.txt")

DEFAULT_COLOR = {
    "name": "Nepal Red",
    "color": "#E31E24",
    "title_color": "#E31E24"
}

# Download Nepali Font
NEPALI_FONT_PATH = "NepaliFont.ttf"
if not os.path.exists(NEPALI_FONT_PATH):
    print("📥 Downloading Nepali font...")
    try:
        font_url = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"
        r = requests.get(font_url, allow_redirects=True)
        with open(NEPALI_FONT_PATH, 'wb') as f:
            f.write(r.content)
        print("✅ Nepali font downloaded")
    except Exception as e:
        print(f"⚠️ Font download failed: {e}")

# MoviePy Imports
MOVIEPY_V2 = False
try:
    from moviepy.video.VideoClip import ImageClip
    MOVIEPY_V2 = True
except ImportError:
    try:
        from moviepy.editor import ImageClip
        MOVIEPY_V2 = False
    except ImportError:
        print("❌ Error: Could not import MoviePy.")
        sys.exit(1)

# ============================================
# TELEGRAM BOT FUNCTIONS
# ============================================

def send_telegram_message(text):
    """Send a text message to Telegram"""
    if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print(f"📱 [Telegram disabled] Message: {text[:100]}...")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        data = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML"
        }
        response = requests.post(url, data=data, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ Failed to send Telegram message: {e}")
        return False

def send_telegram_photo(photo_path, caption=""):
    """Send a photo to Telegram"""
    if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print(f"📱 [Telegram disabled] Would send photo: {photo_path}")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        with open(photo_path, 'rb') as photo:
            files = {'photo': photo}
            data = {
                'chat_id': TELEGRAM_CHAT_ID,
                'caption': caption[:1024]  # Telegram caption limit
            }
            response = requests.post(url, files=files, data=data, timeout=30)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ Failed to send Telegram photo: {e}")
        return False

def send_telegram_video(video_path, caption=""):
    """Send a video to Telegram"""
    if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print(f"📱 [Telegram disabled] Would send video: {video_path}")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
        with open(video_path, 'rb') as video:
            files = {'video': video}
            data = {
                'chat_id': TELEGRAM_CHAT_ID,
                'caption': caption[:1024]  # Telegram caption limit
            }
            response = requests.post(url, files=files, data=data, timeout=60)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ Failed to send Telegram video: {e}")
        return False

def send_telegram_document(file_path, caption=""):
    """Send a document to Telegram"""
    if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print(f"📱 [Telegram disabled] Would send document: {file_path}")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument"
        with open(file_path, 'rb') as doc:
            files = {'document': doc}
            data = {
                'chat_id': TELEGRAM_CHAT_ID,
                'caption': caption[:1024]
            }
            response = requests.post(url, files=files, data=data, timeout=60)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ Failed to send Telegram document: {e}")
        return False

# ============================================
# NEWS SCRAPING & CONTENT FUNCTIONS
# ============================================

def get_processed_articles():
    """Load list of already processed article URLs"""
    if not os.path.exists(PROCESSED_ARTICLES_FILE):
        return set()
    try:
        with open(PROCESSED_ARTICLES_FILE, 'r', encoding='utf-8') as f:
            return set(line.strip() for line in f if line.strip())
    except:
        return set()

def mark_article_processed(url):
    """Mark an article URL as processed"""
    try:
        with open(PROCESSED_ARTICLES_FILE, 'a', encoding='utf-8') as f:
            f.write(url + '\n')
    except Exception as e:
        print(f"⚠️ Could not save processed article: {e}")

def scrape_latest_news():
    """Scrape latest news from multiple Nepali news sources"""
    print("\n🔍 Scanning Nepali news websites...")
    
    processed = get_processed_articles()
    all_articles = []
    
    for source in NEWS_SOURCES:
        try:
            print(f"📰 Checking: {source}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(source, headers=headers, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            links = soup.find_all('a', href=True)
            
            for link in links[:20]:
                href = link.get('href')
                
                if not href.startswith('http'):
                    if href.startswith('/'):
                        href = source.rstrip('/') + href
                    else:
                        continue
                
                if href in processed:
                    continue
                
                if any(skip in href.lower() for skip in ['category', 'tag', 'author', 'page', 'search', '#', 'javascript']):
                    continue
                
                title = link.get_text(strip=True)
                
                if title and len(title) > 20:
                    all_articles.append({
                        'url': href,
                        'title': title,
                        'source': source
                    })
                    
        except Exception as e:
            print(f"⚠️ Error scraping {source}: {e}")
            continue
    
    unique_articles = []
    seen_urls = set()
    
    for article in all_articles:
        if article['url'] not in seen_urls and article['url'] not in processed:
            unique_articles.append(article)
            seen_urls.add(article['url'])
    
    print(f"✅ Found {len(unique_articles)} new articles")
    return unique_articles

def extract_article_content(url):
    """Extract title, description, and image from a news URL"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        title = None
        og_title = soup.find('meta', property='og:title')
        if og_title: 
            title = og_title.get('content')
        if not title:
            h1 = soup.find('h1')
            if h1: 
                title = h1.get_text(strip=True)
        if not title:
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)
        title = title if title else "News Update"

        image_url = None
        og_image = soup.find('meta', property='og:image')
        if og_image: 
            image_url = og_image.get('content')
        if not image_url:
            twitter_image = soup.find('meta', attrs={'name': 'twitter:image'})
            if twitter_image:
                image_url = twitter_image.get('content')
        if not image_url:
            images = soup.find_all('img')
            for img in images:
                src = img.get('src')
                if src and (src.startswith('http') or src.startswith('//')):
                    if 'logo' not in src.lower() and 'icon' not in src.lower():
                        image_url = src if src.startswith('http') else 'https:' + src
                        break

        description = None
        og_desc = soup.find('meta', property='og:description')
        if og_desc: 
            description = og_desc.get('content')
        if not description:
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc:
                description = meta_desc.get('content')
        if not description:
            paragraphs = soup.find_all('p')
            for p in paragraphs:
                text = p.get_text(strip=True)
                if len(text) > 50:
                    description = text
                    break
        
        description = description if description else ""
        
        return {
            'title': title, 
            'description': description, 
            'image_url': image_url
        }
    except Exception as e:
        print(f"⚠️ Extraction error: {e}")
        return None

def generate_hashtags(platform="tiktok"):
    """Generate relevant hashtags for the platform"""
    if platform == "tiktok":
        base_hashtags = ["#NepalNews", "#TrendingNepal", "#NewsUpdate", "#TikTokNepal", "#ViralNews"]
        news_tags = ["#BreakingNews", "#Samachar", "#LatestUpdate", "#Nepal", "#DailyNews"]
    else:
        base_hashtags = ["#NepalNews", "#NewsNepal", "#Nepal", "#Kathmandu", "#NepalToday"]
        news_tags = ["#BreakingNews", "#Samachar", "#LatestNews", "#NewsUpdate", "#CurrentAffairs", 
                     "#NepalUpdates", "#NepalDaily", "#InstagramNepal", "#NepalGram", "#NepaliBlogger"]
    
    all_tags = news_tags + base_hashtags
    return " ".join(random.sample(all_tags, min(8 if platform == "instagram" else 5, len(all_tags))))

def download_image(url):
    """Download and return image from URL"""
    try:
        if not url: 
            return None
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        img = Image.open(BytesIO(res.content)).convert('RGB')
        return img
    except Exception as e:
        print(f"⚠️ Failed to download image: {e}")
        return None

def wrap_text(text, font, max_width, draw):
    """Wrap text to fit within max_width"""
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        test_line = ' '.join(current_line + [word])
        bbox = draw.textbbox((0, 0), test_line, font=font)
        if bbox[2] > max_width:
            if current_line: 
                lines.append(' '.join(current_line))
            current_line = [word]
        else:
            current_line.append(word)
    
    if current_line: 
        lines.append(' '.join(current_line))
    
    return lines

def create_elegant_frame(content, news_image, color_scheme):
    """Create an elegant 1080x1920 frame"""
    canvas = Image.new('RGB', (TARGET_WIDTH, TARGET_HEIGHT), '#000000')
    
    if news_image:
        bg = news_image.copy().resize((TARGET_WIDTH, TARGET_HEIGHT), Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=50))
        bg = ImageEnhance.Brightness(bg).enhance(0.15)
        canvas.paste(bg, (0, 0))
    
    draw = ImageDraw.Draw(canvas)
    top_margin = 80
    sidebar_start = int(TARGET_HEIGHT * 0.65)
    
    if news_image:
        img_w, img_h = news_image.size
        available_h = sidebar_start - top_margin - 100
        target_w = TARGET_WIDTH - 80
        target_h = int(target_w * (img_h / img_w))
        
        if target_h > available_h:
            target_h = available_h
            target_w = int(target_h * (img_w / img_h))
        
        news_img = news_image.resize((target_w, target_h), Image.Resampling.LANCZOS)
        img_x = (TARGET_WIDTH - target_w) // 2
        img_y = top_margin
        
        border_width = 8
        border_img = Image.new('RGB', (target_w + border_width*2, target_h + border_width*2), 'white')
        border_img.paste(news_img, (border_width, border_width))
        canvas.paste(border_img, (img_x - border_width, img_y - border_width))

    sidebar_x = 80
    sidebar_width = 12
    sidebar_height = 280
    
    shadow_offset = 3
    draw.rectangle([sidebar_x + shadow_offset, sidebar_start + shadow_offset, 
                   sidebar_x + sidebar_width + shadow_offset, 
                   sidebar_start + sidebar_height + shadow_offset], fill="#00000088")
    
    draw.rectangle([sidebar_x, sidebar_start, sidebar_x + sidebar_width, 
                   sidebar_start + sidebar_height // 2], fill=color_scheme['color'])
    draw.rectangle([sidebar_x, sidebar_start + sidebar_height // 2, 
                   sidebar_x + sidebar_width, sidebar_start + sidebar_height], fill="white")
    
    text_x_start = sidebar_x + 50
    max_text_width = TARGET_WIDTH - text_x_start - 80
    
    try:
        title_size, desc_size = 68, 42
        if os.path.exists(NEPALI_FONT_PATH):
            title_font = ImageFont.truetype(NEPALI_FONT_PATH, title_size)
            desc_font = ImageFont.truetype(NEPALI_FONT_PATH, desc_size)
        else:
            title_font = ImageFont.load_default()
            desc_font = ImageFont.load_default()
    except:
        title_font = ImageFont.load_default()
        desc_font = ImageFont.load_default()
    
    title_lines = wrap_text(content['title'], title_font, max_text_width, draw)
    y_cursor = sidebar_start - 20
    
    shadow_offset = 2
    for line in title_lines:
        draw.text((text_x_start + shadow_offset, y_cursor + shadow_offset), 
                 line, font=title_font, fill="#00000088")
        draw.text((text_x_start, y_cursor), 
                 line, font=title_font, fill=color_scheme['title_color'])
        y_cursor += int(title_size * 1.3)
    
    y_cursor += 40
    desc_text = content['description']
    desc_words = desc_text.split()[:30]
    desc_display = ' '.join(desc_words) + ("..." if len(content['description'].split()) > 30 else "")
    desc_lines = wrap_text(desc_display, desc_font, max_text_width, draw)
    
    for line in desc_lines:
        draw.text((text_x_start + 1, y_cursor + 1), 
                 line, font=desc_font, fill="#00000066")
        draw.text((text_x_start, y_cursor), 
                 line, font=desc_font, fill="white")
        y_cursor += int(desc_size * 1.4)
        
    return canvas

def generate_content_from_url(url):
    """Generate video and image from a news URL and send to Telegram"""
    print(f"\n{'='*70}")
    print(f"📰 Processing: {url[:60]}...")
    print(f"{'='*70}")
    
    # Notify start
    send_telegram_message(f"🤖 <b>Starting content generation...</b>\n\n📰 Source: {url[:50]}...")
    
    content = extract_article_content(url)
    if not content:
        print("❌ Failed to extract content")
        send_telegram_message("❌ Failed to extract content from article")
        return False
    
    print(f"✅ Extracted: {content['title'][:50]}...")
    
    img = download_image(content['image_url'])
    if not img:
        print("⚠️ No image found, creating text-only")
    
    print("🖼️ Creating frame...")
    frame = create_elegant_frame(content, img, DEFAULT_COLOR)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save JPG for Instagram
    jpg_filename = f"news_instagram_{timestamp}.jpg"
    jpg_path = os.path.join(OUTPUT_FOLDER, jpg_filename)
    frame.save(jpg_path, quality=95, optimize=True)
    print(f"✅ Instagram JPG: {jpg_filename}")
    
    # Save temp frame for video
    temp_frame = f"temp_frame_{timestamp}.jpg"
    frame.save(temp_frame, quality=95)
    
    # Create video
    print("🎬 Rendering video...")
    try:
        if MOVIEPY_V2:
            video = ImageClip(temp_frame, duration=VIDEO_DURATION)
        else:
            video = ImageClip(temp_frame).set_duration(VIDEO_DURATION)
        
        video_filename = f"news_tiktok_{timestamp}.mp4"
        video_path = os.path.join(OUTPUT_FOLDER, video_filename)
        
        logger_val = None if MOVIEPY_V2 else 'bar'
        video.write_videofile(video_path, fps=30, codec='libx264', 
                            bitrate="4000k", logger=logger_val, verbose=False, 
                            audio=False)
        video.close()
        print(f"✅ TikTok video: {video_filename}")
    except Exception as e:
        print(f"❌ Video creation failed: {e}")
        if os.path.exists(temp_frame):
            os.remove(temp_frame)
        send_telegram_message(f"❌ Video creation failed: {str(e)}")
        return False
    
    # Generate captions
    tiktok_hashtags = generate_hashtags("tiktok")
    instagram_hashtags = generate_hashtags("instagram")
    
    desc_tiktok = ' '.join(content['description'].split()[:40])
    desc_instagram = ' '.join(content['description'].split()[:30])
    
    # Create caption text
    caption_text = f"""📱 SOCIAL MEDIA CAPTIONS

🎵 TIKTOK CAPTION:
{content['title']}

{desc_tiktok}...

{tiktok_hashtags}

────────────────

📸 INSTAGRAM CAPTION:
{content['title']}

{desc_instagram}...

{instagram_hashtags}
"""
    
    # Save caption file
    caption_filename = f"news_{timestamp}_CAPTIONS.txt"
    caption_path = os.path.join(OUTPUT_FOLDER, caption_filename)
    with open(caption_path, 'w', encoding='utf-8') as f:
        f.write(caption_text)
    
    if os.path.exists(temp_frame):
        os.remove(temp_frame)
    
    # Send to Telegram
    print("\n📱 Sending to Telegram...")
    
    # Send notification
    notification = f"✅ <b>Content Generated!</b>\n\n📰 {content['title'][:100]}"
    send_telegram_message(notification)
    
    # Send Instagram image
    print("📸 Sending Instagram image...")
    instagram_caption = f"📸 Instagram Post\n\n{content['title'][:200]}"
    send_telegram_photo(jpg_path, instagram_caption)
    
    # Send TikTok video
    print("🎬 Sending TikTok video...")
    tiktok_caption = f"🎵 TikTok Video\n\n{content['title'][:200]}"
    send_telegram_video(video_path, tiktok_caption)
    
    # Send captions file
    print("📝 Sending captions...")
    send_telegram_document(caption_path, "📝 Captions for both platforms")
    
    # Send final message with captions
    telegram_caption_msg = f"""<b>📝 CAPTIONS</b>

<b>🎵 TikTok:</b>
{content['title'][:100]}...

{tiktok_hashtags}

<b>📸 Instagram:</b>
{content['title'][:100]}...

{instagram_hashtags}
"""
    send_telegram_message(telegram_caption_msg)
    
    # Mark as processed
    mark_article_processed(url)
    
    print(f"✅ Content generated and sent to Telegram!")
    return True

def run_automated_generation():
    """Main function to run automated content generation"""
    print(f"\n{'='*70}")
    print(f"🤖 AUTOMATED NEWS GENERATION - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}")
    
    articles = scrape_latest_news()
    
    if not articles:
        print("ℹ️ No new articles found. Will try again in 2 hours.")
        send_telegram_message("ℹ️ No new articles found. Next check in 2 hours.")
        return
    
    selected = random.choice(articles)
    print(f"\n🎯 Selected: {selected['title'][:60]}...")
    print(f"🔗 Source: {selected['source']}")
    
    success = generate_content_from_url(selected['url'])
    
    if success:
        print(f"\n✨ Automation complete! Next run in 2 hours.")
    else:
        print(f"\n⚠️ Generation failed. Will retry in 2 hours.")

def main():
    """Main function - starts the automation"""
    print("\n" + "="*70)
    print("🇳🇵 AUTOMATED News Generator with Telegram Bot")
    print("="*70)
    print("\n⚙️ Configuration:")
    print(f"   📁 Output: {OUTPUT_FOLDER}")
    print(f"   ⏱️ Interval: Every 2 hours")
    print(f"   🎨 Color: {DEFAULT_COLOR['name']}")
    print(f"   📰 Sources: {len(NEWS_SOURCES)} Nepali news websites")
    print(f"   📱 Telegram: {'✅ Enabled' if TELEGRAM_BOT_TOKEN != 'YOUR_BOT_TOKEN_HERE' else '❌ Disabled (see setup instructions above)'}")
    print("="*70)
    
    # Send startup message
    if TELEGRAM_BOT_TOKEN != 'YOUR_BOT_TOKEN_HERE':
        send_telegram_message("🤖 <b>Bot Started!</b>\n\nAutomated news generation is now running.\nYou'll receive updates every 2 hours.")
    
    # Run immediately first
    print("\n▶️ Running first generation now...")
    run_automated_generation()
    
    # Schedule for every 2 hours
    schedule.every(2).hours.do(run_automated_generation)
    
    print("\n🔄 Automation is now running...")
    print("💡 Content will be sent to Telegram every 2 hours")
    print("\n" + "="*70)
    
    # Keep the script running
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)
        except KeyboardInterrupt:
            send_telegram_message("⚠️ Bot stopped by user")
            print("\n\n⚠️ Automation stopped by user")
            break
        except Exception as e:
            error_msg = f"❌ Error: {str(e)[:200]}"
            print(f"\n{error_msg}")
            send_telegram_message(error_msg)
            print("Will retry in 2 hours...")
            time.sleep(60)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        send_telegram_message(f"❌ Fatal error: {str(e)[:200]}")
        import traceback
        traceback.print_exc()
