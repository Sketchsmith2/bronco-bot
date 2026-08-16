import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import requests
import random
import time
import re
import uuid
import json
import os

# ================= Configuration =================
BOT_TOKEN = "8708760655:AAG5v64v011bD8Ow3AoZDUl50K5B0WggQeg" 
BOT_USERNAME = "Bronco_polo_bot"
BASE_URL = "https://broncopolos.com"

# 👑 GLOBAL SETTINGS
ADMIN_CHAT_ID =939433537 # Aapki Chat ID - Alerts ke liye
REFERRAL_TARGET = 25
MIN_LOOT = 100
MAX_LOOT = 300
PENALTY_AMOUNT = 2

# 📢 MANDATORY CHANNELS & GROUPS
MUST_JOIN_CHATS = ["@leakmethodfree", "@sabkijayhokhush", "@findyourskills"]

# 🗄️ DATABASE CONFIGURATION
DB_FILE = "bronco_users.json"
MAX_HISTORY_RECORDS = 20

bot = telebot.TeleBot(BOT_TOKEN, threaded=True, num_threads=100)

# ================= Database & Memory Management =================
def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_db():
    try:
        with open(DB_FILE, "w") as f:
            json.dump(users_db, f, indent=4)
    except Exception:
        pass

users_db = load_db()
active_sessions = {} 
temp_orders = {}     
scraped_catalog = {}

SIZE_MAP = {"35": "S", "36": "M", "37": "L", "38": "XL", "39": "XXL"}

def get_spoofed_headers():
    ip = f"{random.randint(14, 103)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}"
    chrome_version = random.randint(110, 125)
    user_agent = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version}.0.0.0"
    return {
        'User-Agent': user_agent, 'X-Forwarded-For': ip, 'Client-IP': ip,
        'X-Requested-With': 'XMLHttpRequest', 'Referer': f'{BASE_URL}/cart/'
    }

def init_user(chat_id, first_name="User"):
    cid_str = str(chat_id)
    if cid_str not in users_db:
        users_db[cid_str] = {
            'name': first_name,
            'is_logged_in': False,
            'phone': None,
            'referrals': 0,
            'referred_by': None,
            'referred_users': [],
            'loot_available': False,
            'loot_amount': 0,
            'penalized': False
        }
        save_db()
    
    if cid_str not in active_sessions:
        active_sessions[cid_str] = requests.Session()
        active_sessions[cid_str].headers.update(get_spoofed_headers())
    
    if cid_str not in temp_orders:
        temp_orders[cid_str] = {}

def send_admin_alert(text):
    try: bot.send_message(ADMIN_CHAT_ID, text, parse_mode="Markdown")
    except: pass

# ================= 🛡️ STRICT Anti-Cheat Penalty System 🛡️ =================
def enforce_join_and_penalize(chat_id):
    cid_str = str(chat_id)
    if chat_id == ADMIN_CHAT_ID: return True
    
    is_joined = True
    for chat in MUST_JOIN_CHATS:
        try:
            if bot.get_chat_member(chat, chat_id).status in ['left', 'kicked']:
                is_joined = False
                break
        except Exception:
            is_joined = False
            break
            
    user = users_db.get(cid_str)
    
    if not is_joined:
        if user and not user.get('penalized', False):
            user['referrals'] -= PENALTY_AMOUNT
            user['penalized'] = True
            
            inviter_id = user.get('referred_by')
            inviter_name = "Unknown"
            
            if inviter_id and str(inviter_id) in users_db:
                users_db[str(inviter_id)]['referrals'] -= PENALTY_AMOUNT
                inviter_name = users_db[str(inviter_id)]['name']
                try: bot.send_message(int(inviter_id), f"🚨 **ANTI-CHEAT PENALTY!** 🚨\nAapke refer kiye gaye user `{user['name']}` ne mandatory channels leave kar diye hain!\n\n**Aapke account se -{PENALTY_AMOUNT} Referrals kaat liye gaye hain!**", parse_mode="Markdown")
                except: pass
            
            try: bot.send_message(chat_id, f"🚨 **ANTI-CHEAT PENALTY!** 🚨\nAapne hamare mandatory channels leave kar diye hain. Rule todne ke karan **Aapke account se -{PENALTY_AMOUNT} Referrals kaat liye gaye hain!**", parse_mode="Markdown")
            except: pass
            
            send_admin_alert(f"🚨 **PENALTY APPLIED** 🚨\n👤 **Rule Breaker:** `{user['name']}`\n🤝 **Inviter:** `{inviter_name}`\n📉 **Penalty:** -{PENALTY_AMOUNT} Referrals applied to both.")
            save_db()
        return False
    else:
        if user and user.get('penalized', False):
            user['penalized'] = False
            save_db()
        return True

def force_join_message(chat_id):
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📢 Join Channel 1", url="https://t.me/leakmethodfree"),
        InlineKeyboardButton("📢 Join Channel 2", url="https://t.me/sabkijayhokhush"),
        InlineKeyboardButton("💬 Join Discussion Group", url="https://t.me/findyourskills"),
        InlineKeyboardButton("✅ I Have Joined (Verify)", callback_data="verify_join")
    )
    try: bot.send_message(chat_id, f"⚠️ **Access Denied!**\n\nBot use karne aur Loot Offer claim karne ke liye aapko hamare **sabhi official channels aur group mein rehna zaroori hai**.\n*(Leave kiya toh -{PENALTY_AMOUNT} referrals ki penalty lagegi)* 👇", reply_markup=markup, parse_mode="Markdown")
    except: pass

# ================= 👑 SUPREME ADMIN COMMANDS 👑 =================
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id != ADMIN_CHAT_ID: return
    total_users = len(users_db)
    total_refs = sum(u.get('referrals', 0) for u in users_db.values())
    dashboard_text = (
        f"👑 **SUPREME ADMIN DASHBOARD** 👑\n\n"
        f"👥 Total Users: `{total_users}`\n"
        f"🔗 Total Referrals in DB: `{total_refs}`\n\n"
        f"🛠 **Commands:**\n`/addcoin <UserID> <Amount>` - Give free coins to a user.\n"
    )
    bot.send_message(ADMIN_CHAT_ID, dashboard_text, parse_mode="Markdown")

@bot.message_handler(commands=['addcoin'])
def add_coin_admin(message):
    if message.chat.id != ADMIN_CHAT_ID: return
    try:
        parts = message.text.split()
        if len(parts) != 3:
            bot.reply_to(message, "⚠️ Format error. Use: `/addcoin <User_ID> <Amount>`", parse_mode="Markdown")
            return
        
        target_id = parts[1]
        amount = int(parts[2])
        
        if target_id in users_db:
            users_db[target_id]['referrals'] += amount
            save_db()
            bot.reply_to(message, f"✅ Successfully added **{amount}** coins to User `{target_id}`.", parse_mode="Markdown")
            try: bot.send_message(int(target_id), f"🎁 **GIFT FROM ADMIN!** 🎁\n\nAapke account mein **{amount} Referrals (Coins)** add kar diye gaye hain. Check your status!", parse_mode="Markdown")
            except: pass
        else:
            bot.reply_to(message, "❌ User ID not found in database.")
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")

# ================= Main Menu & Logic =================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    first_name = message.from_user.first_name
    
    init_user(chat_id, first_name)
    if not enforce_join_and_penalize(chat_id): return force_join_message(chat_id)
    
    text_parts = message.text.split()
    if len(text_parts) > 1:
        inviter_id = text_parts[1]
        if inviter_id != cid_str and users_db[cid_str]['referred_by'] is None:
            if inviter_id in users_db:
                users_db[cid_str]['referred_by'] = inviter_id
                users_db[inviter_id]['referrals'] += 1
                users_db[inviter_id].setdefault('referred_users', []).append({'name': first_name, 'date': time.strftime("%d-%m-%Y")})
                users_db[inviter_id]['referred_users'] = users_db[inviter_id]['referred_users'][-MAX_HISTORY_RECORDS:]
                save_db()
                try: bot.send_message(int(inviter_id), f"🎉 **Naya Referral!**\n`{first_name}` ne aapke link se join kiya.\nAapke total referrals ab **{users_db[inviter_id]['referrals']}** ho gaye hain.", parse_mode="Markdown")
                except: pass

    main_menu(chat_id)

@bot.message_handler(commands=['logout'])
def logout_user(message):
    cid_str = str(message.chat.id)
    if cid_str in users_db:
        users_db[cid_str]['is_logged_in'] = False
        users_db[cid_str]['phone'] = None
        active_sessions[cid_str] = requests.Session()
        active_sessions[cid_str].headers.update(get_spoofed_headers())
        save_db()
        bot.send_message(message.chat.id, "✅ **Successfully Logged Out!**\nAapka purana account remove kar diya gaya hai. Aap naye number se login kar sakte hain.", parse_mode="Markdown")
        main_menu(message.chat.id)

def main_menu(chat_id):
    cid_str = str(chat_id)
    markup = InlineKeyboardMarkup(row_width=2)
    
    if users_db[cid_str]['is_logged_in']: 
        markup.add(
            InlineKeyboardButton("👤 My Status", callback_data="check_status"),
            InlineKeyboardButton("🚪 Logout Account", callback_data="logout_account")
        )
    else: 
        markup.add(InlineKeyboardButton("🔐 Login / Sign Up", callback_data="auth_start"))
    
    markup.add(InlineKeyboardButton("📢 My Referral Link", callback_data="my_link"), InlineKeyboardButton("📜 Referral History", callback_data="ref_history"))
    markup.add(InlineKeyboardButton("🎁 Claim Loot (25 Refs)", callback_data="claim_loot"), InlineKeyboardButton("🏆 Global Leaderboard", callback_data="leaderboard"))
    markup.add(InlineKeyboardButton("🔗 Paste Product Link", callback_data="custom_link")) 
    
    bot.send_message(
        chat_id, 
        f"⚡️ **Bronco Polos Premium Bot** ⚡️\n\n"
        f"🎯 **Target:** Complete **{REFERRAL_TARGET} Referrals** to unlock Special Loot (₹{MIN_LOOT} - ₹{MAX_LOOT})!\n\n"
        f"🛍️ **How to Order:**\n1. Login karein.\n2. Product link paste karein.\n3. Size & Address select karein.\n\n"
        f"Neeche diye gaye menu se options select karein:", 
        reply_markup=markup, parse_mode="Markdown"
    )

# ================= Callback Routing =================
@bot.callback_query_handler(func=lambda call: True)
def handle_query(call):
    if call.message.chat.type != 'private': return 
    chat_id = call.message.chat.id
    cid_str = str(chat_id)
    
    def safe_answer(text=None, show_alert=False):
        try:
            if text: bot.answer_callback_query(call.id, text, show_alert=show_alert)
            else: bot.answer_callback_query(call.id)
        except Exception: pass

    if call.data == "verify_join":
        if enforce_join_and_penalize(chat_id):
            safe_answer("✅ Verification Successful! Welcome back.", show_alert=True)
            bot.delete_message(chat_id, call.message.message_id)
            main_menu(chat_id)
        else: safe_answer("❌ You haven't joined all channels/groups yet!", show_alert=True)
        return

    if not enforce_join_and_penalize(chat_id):
        safe_answer("⚠️ Pura access paane ke liye channels join karein!", show_alert=True)
        force_join_message(chat_id)
        return

    init_user(chat_id) 

    if call.data == "logout_account":
        users_db[cid_str]['is_logged_in'] = False
        users_db[cid_str]['phone'] = None
        active_sessions[cid_str] = requests.Session()
        active_sessions[cid_str].headers.update(get_spoofed_headers())
        save_db()
        safe_answer("✅ Account Removed/Logged Out successfully!", show_alert=True)
        bot.delete_message(chat_id, call.message.message_id)
        main_menu(chat_id)

    elif call.data == "auth_start":
        safe_answer()
        msg = bot.send_message(chat_id, "📞 Enter your 10-digit Phone Number:")
        bot.register_next_step_handler(msg, process_phone_auth)

    elif call.data == "my_link":
        ref_link = f"https://t.me/{BOT_USERNAME}?start={chat_id}"
        bot.send_message(chat_id, f"🔗 **Aapka Referral Link:**\n\n`{ref_link}`\n\nIsey doston ke sath share karein aur {REFERRAL_TARGET} invites pure karein!\n*(Bina left kiye hue refer hi count honge)*", parse_mode="Markdown")
        safe_answer()

    elif call.data == "check_status":
        refs = users_db[cid_str]['referrals']
        loot_status = "Available ✅" if users_db[cid_str]['loot_available'] else "Not Claimed/Used ❌"
        bot.send_message(chat_id, f"📊 **Aapka Status:**\n\n🆔 User ID: `{chat_id}`\n👥 Total Referrals: **{refs} / {REFERRAL_TARGET}**\n🎁 Loot Status: {loot_status}\n💰 Loot Amount: ₹{users_db[cid_str]['loot_amount']}", parse_mode="Markdown")
        safe_answer()
        
    elif call.data == "ref_history":
        history = users_db[cid_str].get('referred_users', [])
        if not history: bot.send_message(chat_id, "📜 Aapne abhi tak kisi ko refer nahi kiya hai.")
        else:
            msg = "📜 **Aapki Referral History (Latest 20):**\n\n"
            for idx, u in enumerate(reversed(history), 1):
                msg += f"{idx}. 👤 `{u['name']}` (Joined: {u['date']})\n"
            bot.send_message(chat_id, msg, parse_mode="Markdown")
        safe_answer()

    elif call.data == "leaderboard":
        top_looters = sorted(users_db.values(), key=lambda x: x['referrals'], reverse=True)[:5]
        lb_text = "🏆 **GLOBAL LEADERBOARD (Top 5)** 🏆\n\n"
        for i, user in enumerate(top_looters, 1):
            lb_text += f"{i}. {user['name']} - Refs: **{user['referrals']}**\n"
        bot.send_message(chat_id, lb_text, parse_mode="Markdown")
        safe_answer()

    elif call.data == "claim_loot":
        user_data = users_db[cid_str]
        refs = user_data['referrals']
        
        if user_data.get('loot_available', False):
            safe_answer("❌ Aapke paas already ek loot padi hai. Pehle link paste karke order karein!", show_alert=True)
            return

        if refs >= REFERRAL_TARGET:
            loot_amount = random.randint(MIN_LOOT, MAX_LOOT)
            users_db[cid_str]['loot_available'] = True
            users_db[cid_str]['loot_amount'] = loot_amount
            save_db()
            
            bot.send_message(chat_id, f"🎉 **CONGRATULATIONS!** 🎉\n\nAapne {REFERRAL_TARGET} referrals pure kar liye hain.\n💰 Aapki random loot amount **₹{loot_amount}** generate hui hai!\n\nAb 'Paste Product Link' par click karke order lagayein.", parse_mode="Markdown")
            send_admin_alert(f"💰 **LOOT UNLOCKED!**\nUser: `{user_data['name']}`\nReferrals: `{refs}`\nLoot Amount: `₹{loot_amount}`")
            safe_answer()
        else:
            remaining = REFERRAL_TARGET - refs
            safe_answer(f"⚠️ Abhi aapke {remaining} referrals baaki hain. Target poora karein!", show_alert=True)

    # ================= SHOPPING ENGINE LOGIC =================
    elif call.data == "custom_link":
        if not users_db[cid_str]['is_logged_in']: 
            return safe_answer("❌ Please Login First from the main menu!", show_alert=True)
        safe_answer()
        msg = bot.send_message(chat_id, "🔗 **Paste Product Link:**\n\nWebsite (broncopolos.com) par jao, jo product order karna hai uska URL copy karke yahan paste karo:", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_custom_link)

    elif call.data.startswith("buy_real_") or call.data.startswith("buy_loot_"):
        if not users_db[cid_str]['is_logged_in']: return safe_answer("❌ STRICT RULE: Login is required to buy!", show_alert=True)
        action, pid = call.data.split("_")[1], call.data.split("_")[2]
        
        if action == "loot":
            if chat_id != ADMIN_CHAT_ID and not users_db[cid_str]['loot_available']:
                return safe_answer(f"⚠️ Aapke paas Loot Offer nahi hai. Pehle {REFERRAL_TARGET} referrals poore karke claim karein!", show_alert=True)
            safe_answer("✅ Loot Verified! Proceeding...", show_alert=False)
        else: safe_answer()

        markup = InlineKeyboardMarkup(row_width=3)
        for size_code, size_name in SIZE_MAP.items():
            markup.add(InlineKeyboardButton(size_name, callback_data=f"sz_{size_code}_{pid}_{action}"))
        bot.send_message(chat_id, "📏 **Awesome! Select Your Size:**", reply_markup=markup, parse_mode="Markdown")

    elif call.data.startswith("sz_"):
        safe_answer()
        parts = call.data.split("_")
        size_id, pid, mode = parts[1], parts[2], parts[3]
        
        temp_orders[cid_str] = {'pid': pid, 'mode': mode, 'size_id': size_id, 'address': {}}
        bot.edit_message_text(f"✅ Size **{SIZE_MAP.get(size_id, '')}** selected.", chat_id, call.message.message_id, parse_mode="Markdown")
        
        addr_markup = InlineKeyboardMarkup(row_width=1)
        addr_markup.add(InlineKeyboardButton("🏠 Use Saved Address", callback_data="addr_saved"))
        addr_markup.add(InlineKeyboardButton("➕ Add New Address", callback_data="addr_new"))
        bot.send_message(chat_id, "📍 **Address Selection:**\nDo you want to use the address already saved on your account, or add a new one?", reply_markup=addr_markup, parse_mode="Markdown")

    elif call.data == "addr_saved":
        safe_answer("Proceeding with Saved Address...", show_alert=False)
        finalize_full_checkout_backend(chat_id, new_address=False)

    elif call.data == "addr_new":
        safe_answer("Enter New Address Details...", show_alert=False)
        msg = bot.send_message(chat_id, "📍 **Step 1/5: Enter Pincode**\n(e.g., 141007)", parse_mode="Markdown")
        bot.register_next_step_handler(msg, get_pincode)

# ================= Auto-Login System =================
def process_phone_auth(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    phone = message.text.strip()
    if len(phone) != 10 or not phone.isdigit(): 
        bot.send_message(chat_id, "❌ Invalid number. Please enter 10 digits only.")
        return
    session = active_sessions[cid_str]
    users_db[cid_str]['phone'] = phone 
    bot.send_message(chat_id, "🔄 Processing seamless authentication...")
    try:
        login_url = f"{BASE_URL}/via_gt_ajax/try_to_login/?phone_number={phone}"
        res = session.get(login_url, timeout=15)
        text = res.text.lower()
        if "login successful" in text or "login_status_id=2" in res.headers.get('Set-Cookie', ''):
            complete_login_success(message, chat_id)
        elif "register yourself" in text or "new_user_setup" in text:
            msg = bot.send_message(chat_id, "⚠️ Number not registered.\nEnter Details (Comma separated):\n`FirstName, LastName, Email, Password, Gender(male/female)`", parse_mode="Markdown")
            bot.register_next_step_handler(msg, process_signup)
        else:
            otp_match = re.search(r'value=["\'](\d{4})["\']', res.text) or re.search(r'\b(\d{4})\b', res.text)
            if otp_match:
                auto_otp = otp_match.group(1)
                verify_res = session.get(f"{BASE_URL}/via_gt_ajax/try_to_login_with_password_or_otp/", params={"password_or_otp_parameter": auto_otp}, timeout=10)
                if "login successful" in verify_res.text.lower() or "login_status_id=2" in verify_res.headers.get('Set-Cookie', ''):
                    complete_login_success(message, chat_id)
                else:
                    msg = bot.send_message(chat_id, "❌ Server rejected auto-OTP. Enter OTP manually:")
                    bot.register_next_step_handler(msg, process_otp_password)
            else:
                msg = bot.send_message(chat_id, "🔒 **OTP Sent!**\nEnter the 4-digit OTP manually:", parse_mode="Markdown")
                bot.register_next_step_handler(msg, process_otp_password)
    except Exception as e:
        bot.send_message(chat_id, f"❌ Error: {e}")

def process_otp_password(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    session = active_sessions[cid_str]
    try:
        res = session.get(f"{BASE_URL}/via_gt_ajax/try_to_login_with_password_or_otp/", params={"password_or_otp_parameter": message.text.strip()}, timeout=10)
        if "login successful" in res.text.lower() or "login_status_id=2" in res.headers.get('Set-Cookie', ''):
            complete_login_success(message, chat_id)
        else:
            bot.send_message(chat_id, "❌ Invalid OTP/Password. Try /start again.")
    except Exception: pass

def process_signup(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    session = active_sessions[cid_str]
    try:
        data = [x.strip() for x in message.text.split(',')]
        if len(data) >= 5:
            params = {"new_user_setup_first_name": data[0], "new_user_setup_last_name": data[1], "new_user_setup_email_id": data[2], "new_user_setup_password_setted": data[3], "new_user_setup_gender": data[4].lower()}
            res = session.get(f"{BASE_URL}/via_gt_ajax/try_to_create_new_user/", params=params, timeout=10)
            if res.status_code == 200: complete_login_success(message, chat_id)
    except Exception: pass

def complete_login_success(message, chat_id):
    cid_str = str(chat_id)
    users_db[cid_str]['is_logged_in'] = True
    save_db()
    bot.send_message(chat_id, "✅ Successfully Logged In & Ready to Order!")
    main_menu(chat_id)

def process_custom_link(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    url = message.text.strip()
    if "broncopolos.com" not in url: 
        bot.send_message(chat_id, "❌ Invalid Link! Only broncopolos.com allowed.")
        return
        
    bot.send_message(chat_id, "🔄 Fetching exact product image and details from link...")
    session = active_sessions[cid_str]
    try:
        res = session.get(url, timeout=15)
        text = res.text
        pid_match = re.search(r'productId["\']?\s*:\s*["\']?(\d+)', text) or re.search(r'try_to_add_to_cart\(this,\s*[\'"](\d+)[\'"]\)', text)
        price_match = re.search(r'"price"\s*:\s*"(\d+)"', text) or re.search(r'<span class="detailing_price_container"[^>]*>[^0-9]*(\d+)</span>', text)
        name_match = re.search(r'"title"\s*:\s*"([^"]+)"', text) or re.search(r'<div class="product_detailing_name_heading">\s*(.*?)\s*</div>', text, re.DOTALL)
        img_match = re.search(r'"image"\s*:\s*"(https://broncopolos\.com/images/[^"]+)"', text) or re.search(r'<img[^>]+class="detailing_cat_image_0"[^>]+src="(https://broncopolos\.com/images/[^"]+)"', text)
        
        if pid_match:
            pid = pid_match.group(1)
            real_price = price_match.group(1) if price_match else "799"
            name = name_match.group(1).strip() if name_match else "Custom Selected Product"
            image_url = img_match.group(1) if img_match else ""
            scraped_catalog[pid] = {"name": name, "price": int(real_price), "image": image_url}
            
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(f"💳 Buy Now (₹{real_price})", callback_data=f"buy_real_{pid}"))
            
            if users_db[cid_str]['loot_available']:
                loot_amt = users_db[cid_str]['loot_amount']
                markup.add(InlineKeyboardButton(f"🔥 Use Loot Offer (₹{loot_amt})", callback_data=f"buy_loot_{pid}"))
            else:
                markup.add(InlineKeyboardButton(f"🔒 Loot Locked (Need {REFERRAL_TARGET} Refs)", callback_data="claim_loot"))
                
            caption = f"✅ **Product Fetched Successfully!**\n\n👕 **{name}**\n💰 Original Price: ₹{real_price}"
            if image_url:
                try: bot.send_photo(chat_id, image_url, caption=caption, reply_markup=markup, parse_mode="Markdown")
                except Exception: bot.send_message(chat_id, caption, reply_markup=markup, parse_mode="Markdown")
            else:
                bot.send_message(chat_id, caption, reply_markup=markup, parse_mode="Markdown")
    except Exception as e: 
        bot.send_message(chat_id, f"❌ Link process error: {str(e)[:30]}")

# ================= Full 5-Step Address Collection =================
def get_pincode(message):
    chat_id = message.chat.id
    temp_orders[str(chat_id)]['address']['pincode'] = message.text.strip()
    msg = bot.send_message(chat_id, "📍 **Step 2/5: Enter Full Name**")
    bot.register_next_step_handler(msg, get_fullname)

def get_fullname(message):
    chat_id = message.chat.id
    temp_orders[str(chat_id)]['address']['name'] = message.text.strip()
    msg = bot.send_message(chat_id, "📍 **Step 3/5: Enter House/Flat No.**")
    bot.register_next_step_handler(msg, get_line1)

def get_line1(message):
    chat_id = message.chat.id
    temp_orders[str(chat_id)]['address']['line1'] = message.text.strip()
    msg = bot.send_message(chat_id, "📍 **Step 4/5: Enter Area/Street**")
    bot.register_next_step_handler(msg, get_line2)

def get_line2(message):
    chat_id = message.chat.id
    temp_orders[str(chat_id)]['address']['line2'] = message.text.strip()
    msg = bot.send_message(chat_id, "📍 **Step 5/5: Enter Landmark/City**")
    bot.register_next_step_handler(msg, process_new_address)

def process_new_address(message):
    chat_id = message.chat.id
    cid_str = str(chat_id)
    temp_orders[cid_str]['address']['line3'] = message.text.strip()
    addr = temp_orders[cid_str]['address']
    user_phone = users_db[cid_str].get('phone', 'N/A')
    addr_summary = f"{addr['name']}\n{addr['line1']}, {addr['line2']}, {addr['line3']}\nPincode: {addr['pincode']}"
    bot.send_message(chat_id, f"📝 **Finalizing New Address:**\n`{addr_summary}`", parse_mode="Markdown")
    finalize_full_checkout_backend(chat_id, new_address=True)

# ================= 🚀 SUPER REGEX & DUAL-SAVE CHECKOUT ENGINE 🚀 =================
def fetch_address_sno(session):
    """Deep scan to find address_sno from the cart page"""
    try:
        res = session.get(f"{BASE_URL}/cart/", timeout=15)
        text = res.text
        # Har type ke pattern ko check karega
        snos = re.findall(r'name=["\']?address_sno["\']?\s*value=["\']?(\d{5,8})["\']?', text)
        if not snos: snos = re.findall(r'value=["\']?(\d{5,8})["\']?\s*name=["\']?address_sno["\']?', text)
        if not snos: snos = re.findall(r'address_sno=(\d{5,8})', text)
        if not snos: snos = re.findall(r'address_sno["\']?\s*:\s*["\']?(\d{5,8})["\']?', text)
        
        if snos: return snos[-1] # Return the most recent one
    except Exception: pass
    return None

def finalize_full_checkout_backend(chat_id, new_address=False):
    cid_str = str(chat_id)
    session = active_sessions[cid_str]
    order = temp_orders[cid_str]
    mode, pid, size_id = order['mode'], order['pid'], order['size_id']
    size_label = SIZE_MAP.get(size_id, "Unknown")
    product_name = scraped_catalog.get(pid, {}).get('name', 'Product')
    
    final_payable_amount = users_db[cid_str]['loot_amount'] if mode == 'loot' else scraped_catalog.get(pid, {}).get('price', 799)
    current_address_sno = None 
    
    # 1. Clear Old Cart Items
    try:
        res = session.get(f"{BASE_URL}/cart/", timeout=10)
        cart_snos = re.findall(r'remove_from_cart\(this\s*,\s*[\'"]?(\d+)[\'"]?', res.text)
        if not cart_snos: cart_snos = re.findall(r'remove_from_cart\([^,]+,\s*[\'"]?(\d+)[\'"]?', res.text)
        for sno in cart_snos: session.get(f"{BASE_URL}/via_gt_ajax/remove_from_cart/?cart_sno={sno}", timeout=5)
    except: pass

    # 2. Advanced Address Saving (GET + POST Dual Method)
    if new_address:
        bot.send_message(chat_id, "🔄 Saving New Address securely to Server...")
        addr = order['address']
        addr_params = {
            "add_address_full_name_para": addr['name'],
            "add_address_phone_number_para": users_db[cid_str].get('phone', '0000000000'),
            "add_address_line_1_para": addr['line1'],
            "add_address_line_2_para": addr['line2'],
            "add_address_line_3_para": addr['line3'],
            "add_address_pincode_para": addr['pincode']
        }
        
        try:
            # Dual Fire: Pehle POST bhejega, agar wo fail/reject hua toh GET bhejega.
            res_addr = session.post(f"{BASE_URL}/via_gt_ajax/try_to_save_address/", data=addr_params, timeout=15)
            if "success" not in res_addr.text.lower() and "added" not in res_addr.text.lower():
                res_addr = session.get(f"{BASE_URL}/via_gt_ajax/try_to_save_address/", params=addr_params, timeout=15)
                
            match = re.search(r'address_sno=["\']?(\d{5,8})', res_addr.text) or re.search(r'value=["\'](\d{5,8})["\']', res_addr.text)
            if match: current_address_sno = match.group(1)
        except Exception: pass
        
    # 3. Final Aggressive Address Fetcher
    if not current_address_sno:
        current_address_sno = fetch_address_sno(session)
    
    if not current_address_sno:
        bot.send_message(chat_id, "❌ **Address Fetch/Save Failed!**\nServer strict ho gaya hai aur address accept nahi kar raha. Kripya manual website par jaake address add karein.\n💡 *Pro Tip:* Agar website par daal diya hai, toh bot se **/logout karke dobara login karein**.", parse_mode="Markdown")
        return

    time.sleep(1)
    bot.send_message(chat_id, f"🛒 Packing your item securely (Size: {size_label})...")
    try:
        res_cart = session.get(f"{BASE_URL}/via_gt_ajax/add_to_cart_this_product/", params={"cata_sno": pid, "size_sno": size_id}, timeout=15) 
        if res_cart.status_code != 200:
            bot.send_message(chat_id, f"❌ Add to Cart Failed! Server returned: {res_cart.status_code}")
            return
    except: pass
    
    time.sleep(1)
    bot.send_message(chat_id, "🔄 Initiating Final Server Checkout Request...")
    try:
        place_url = f"{BASE_URL}/via_gt_ajax/try_to_place_order/" 
        payload = {
            "os_used_wallet_money": "0", "os_coupon_discounted_amount": "0", "os_gst_percentage": "0",
            "end_online_discounted_amount": "0", "end_cod_amount": "0", "end_gst_amount": "0",
            "end_payable_amount": final_payable_amount, "end_pay_mode": "46", "address_sno": current_address_sno
        }
        
        if mode == 'loot':
            if chat_id == ADMIN_CHAT_ID:
                bot.send_message(chat_id, "👑 **ADMIN BYPASS ACTIVE:** Unlimited free orders! No coins deducted.", parse_mode="Markdown")
            else:
                users_db[cid_str]['referrals'] -= REFERRAL_TARGET
                users_db[cid_str]['loot_available'] = False
                users_db[cid_str]['loot_amount'] = 0
                save_db()
            bot.send_message(chat_id, f"⚡️ Initiating ₹{final_payable_amount} Special Price Override Protocol...")

        checkout_res = session.get(place_url, params=payload, timeout=15)
        
        if checkout_res.status_code == 200 and "success" in checkout_res.text.lower():
            bot.send_message(chat_id, f"🎉 **Order Placed Successfully at ₹{final_payable_amount}!**\n📦 Address Verified. Check 'My Orders' on website.", parse_mode="Markdown")
            
            user_info = users_db[cid_str]
            addr_info = order.get('address', {})
            addr_str = f"{addr_info.get('line1', '')}, {addr_info.get('line2', '')}, {addr_info.get('pincode', '')}" if new_address else f"Saved Address ID: {current_address_sno}"
            
            alert_msg = (
                f"🚨 **NEW ORDER ALERT** 🚨\n\n"
                f"👤 **User:** `{user_info['name']}`\n"
                f"📞 **Number:** `{user_info['phone']}`\n"
                f"📍 **Address:** `{addr_str}`\n"
                f"🛍 **Product:** `{product_name}` | Size: `{size_label}`\n"
                f"💰 **Amount:** `₹{final_payable_amount}`\n"
                f"⚙️ **Mode:** `{mode.upper()}`"
            )
            send_admin_alert(alert_msg)

        else:
            if mode == 'loot' and chat_id != ADMIN_CHAT_ID:
                users_db[cid_str]['referrals'] += REFERRAL_TARGET 
                users_db[cid_str]['loot_available'] = True
                users_db[cid_str]['loot_amount'] = final_payable_amount
                save_db()
                bot.send_message(chat_id, "⚠️ **Gateway Rejected Override.** Server ne price change allow nahi kiya.\n🪙 **Aapki Loot Refund ho gayi hai!**", parse_mode="Markdown")
            bot.send_message(chat_id, f"❌ **Order Failed.** Status: {checkout_res.status_code}")

    except Exception as e:
        bot.send_message(chat_id, f"❌ Critical Error during checkout: {str(e)[:40]}")

# ================= Fallback Message Handler =================
@bot.message_handler(func=lambda message: True)
def catch_all(message):
    if message.chat.type != 'private': return
    try: bot.reply_to(message, "Main menu open karne ke liye /start dabayein.")
    except: pass

# ================= Bot Polling for Railway =================
print("Bot is LIVE on Railway! Loaded with Advanced Address Fixes & Dual-Save Engine...")

while True:
    try:
        bot.polling(none_stop=True, timeout=60, long_polling_timeout=60)
    except Exception as e:
        print(f"Connection dropped. Auto-restarting in 5 seconds... Error: {e}")
        time.sleep(5)