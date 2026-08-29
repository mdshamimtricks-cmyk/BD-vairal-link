import os
import json
import threading
from flask import Flask, jsonify, request
import telebot
from telebot import types

# ----------------- FLASK SERVER (For 24/7 Replit Uptime & API) -----------------
app = Flask('')

@app.route('/')
def home():
    return "Telegram Video Bot Status: ONLINE (24/7 Active)"

@app.route('/api/videos', methods=['GET'])
def get_videos():
    if os.path.exists('videos.json'):
        try:
            with open('videos.json', 'r', encoding='utf-8') as f:
                videos = json.load(f)
                return jsonify(videos)
        except Exception as e:
            return jsonify([])
    return jsonify([])

def run_flask():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

# ----------------- TELEGRAM BOT CONFIGURATION -----------------
API_TOKEN = '8766131084:AAEmRHrLkutL6-FRiHOEN2W0N8pPi_5JF18'
ADMIN_ID = 6747980201

# Vercel এ deploy করার পর পাওয়া Mini App Link টি নিচে 'YOUR_VERCEL_APP_URL' এর জায়গায় বসাবেন
MINI_APP_URL = "https://your-app-name.vercel.app" 

bot = telebot.TeleBot(API_TOKEN)
user_data = {}
DB_FILE = 'videos.json'

def save_video_data(data):
    videos = []
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            try:
                videos = json.load(f)
            except:
                videos = []
    videos.append(data)
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(videos, f, indent=4, ensure_ascii=False)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    web_app_info = types.WebAppInfo(url=MINI_APP_URL)
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton(text="🎬 Open Video Mini App", web_app=web_app_info))
    bot.reply_to(message, "👋 স্বাগতম! ভিডিও দেখতে নিচের বাটনে ক্লিক করুন:", reply_markup=keyboard)

@bot.message_handler(commands=['upload'])
def start_upload(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ আপনি এই বটের অ্যাডমিন নন।")
        return
    msg = bot.reply_to(message, "📝 ভিডিওটির Caption (ক্যাপশন) লিখুন:")
    bot.register_next_step_handler(msg, process_caption)

def process_caption(message):
    user_data['caption'] = message.text
    msg = bot.reply_to(message, "📹 ভিডিও ফাইলটি অথবা Direct Video Stream Link পাঠান:")
    bot.register_next_step_handler(msg, process_video)

def process_video(message):
    if message.video:
        # Telegram File Direct Link Builder
        file_info = bot.get_file(message.video.file_id)
        video_url = f"https://api.telegram.org/file/bot{API_TOKEN}/{file_info.file_path}"
        user_data['video_url'] = video_url
    elif message.text and message.text.startswith("http"):
        user_data['video_url'] = message.text
    else:
        bot.reply_to(message, "❌ ভুল ফরম্যাট! অনুগ্রহ করে একটি ভিডিও পাঠাতেন অথবা MP4 লিংক দিন। আবার /upload দিয়ে চেষ্টা করুন।")
        return

    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    markup.add('Skip Thumbnail')
    msg = bot.reply_to(message, "🖼️ থাম্বনেইল ছবির (Photo) ফটো পাঠান অথবা 'Skip Thumbnail' নির্বাচন করুন:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_thumbnail)

def process_thumbnail(message):
    if message.text == 'Skip Thumbnail':
        user_data['thumb_url'] = ""
    elif message.photo:
        file_info = bot.get_file(message.photo[-1].file_id)
        thumb_url = f"https://api.telegram.org/file/bot{API_TOKEN}/{file_info.file_path}"
        user_data['thumb_url'] = thumb_url
    else:
        user_data['thumb_url'] = ""
        
    msg = bot.reply_to(message, "🔢 এই ভিডিওর জন্য ইউজারকে কয়টি Ad দেখতে হবে? (যেমন: 2):", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_ads_count)

def process_ads_count(message):
    try:
        user_data['required_ads'] = int(message.text)
        
        count = 1
        if os.path.exists(DB_FILE):
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                try:
                    count = len(json.load(f)) + 1
                except:
                    count = 1
                    
        user_data['id'] = count
        save_video_data(user_data)
        bot.reply_to(message, "✅ ভিডিও সফলভাবে Mini App ডাটাবেসে সেভ হয়েছে!")
    except ValueError:
        bot.reply_to(message, "❌ অবশ্যই একটি সংখ্যা দিতে হবে। আবার চেষ্টা করুন।")

if __name__ == "__main__":
    keep_alive()
    print("🤖 Bot starts polling...")
    bot.infinity_polling()