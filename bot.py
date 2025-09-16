import logging
import requests
import json
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

# config ফাইল থেকে প্রয়োজনীয় ডেটা ইম্পোর্ট করা
from config import TELEGRAM_BOT_TOKEN, ADMIN_ID, HISTORY_API

# লগিং সেটআপ
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
    level=logging.INFO
)

# অনুমোদিত ব্যবহারকারীদের ডেটাবেস লোড বা তৈরি
try:
    with open('users.json', 'r') as f:
        AUTHORIZED_USERS = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    AUTHORIZED_USERS = []

def save_users():
    """অনুমোদিত ব্যবহারকারীদের আইডি users.json ফাইলে সংরক্ষণ করে।"""
    with open('users.json', 'w') as f:
        json.dump(AUTHORIZED_USERS, f, indent=4)

def start(update: Update, context: CallbackContext) -> None:
    """
    /start কমান্ডের জন্য হ্যান্ডলার।
    """
    user_id = update.effective_user.id
    is_authorized = user_id in AUTHORIZED_USERS or user_id == ADMIN_ID

    message = f"আপনার টেলিগ্রাম আইডি হলো: `{user_id}`\n"
    
    if is_authorized:
        message += "আপনি একজন অনুমোদিত ব্যবহারকারী। আপনি এখন সিগন্যাল পেতে পারবেন। /get_signal কমান্ডটি ব্যবহার করুন।"
    else:
        message += "দুঃখিত, আপনার অ্যাক্সেস নেই। অ্যাক্সেস পেতে এডমিনের সাথে যোগাযোগ করুন।"
        
    update.message.reply_text(message, parse_mode='Markdown')

def get_signal(update: Update, context: CallbackContext) -> None:
    """
    অনুমোদিত ব্যবহারকারীদের জন্য সিগন্যাল প্রদান।
    """
    user_id = update.effective_user.id
    if user_id not in AUTHORIZED_USERS and user_id != ADMIN_ID:
        update.message.reply_text("দুঃখিত, আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return

    try:
        # API থেকে গেমের হিস্টোরি ডেটা আনা
        response = requests.get(HISTORY_API)
        data = response.json()
        
        # সর্বশেষ ফলাফল বের করা
        latest_result = data['data']['history'][0]
        
        # আপনার লজিক অনুযায়ী পরবর্তী সিগন্যাল তৈরি
        signal_text = "কোনো সিগন্যাল পাওয়া যায়নি।"
        if latest_result['isBig']:
            signal_text = "পূর্বের ফলাফল 'Big' ছিলো। আমাদের সিগন্যাল: পরবর্তী ফলাফলও 'Big' হতে পারে।"
        elif latest_result['isSmall']:
            signal_text = "পূর্বের ফলাফল 'Small' ছিলো। আমাদের সিগন্যাল: পরবর্তী ফলাফলও 'Small' হতে পারে।"

        update.message.reply_text(signal_text)
        
    except (requests.RequestException, KeyError) as e:
        update.message.reply_text(f"সিগন্যাল পেতে সমস্যা হয়েছে। অনুগ্রহ করে পরে চেষ্টা করুন। ({e})")

def approve_user(update: Update, context: CallbackContext) -> None:
    """
    অ্যাডমিনকে নতুন ব্যবহারকারী অনুমোদন করার অনুমতি দেয়।
    ব্যবহার: /approve <user_id>
    """
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        update.message.reply_text("দুঃখিত, শুধুমাত্র অ্যাডমিন এই কমান্ডটি ব্যবহার করতে পারবেন।")
        return

    try:
        user_to_approve = int(context.args[0])
        if user_to_approve not in AUTHORIZED_USERS:
            AUTHORIZED_USERS.append(user_to_approve)
            save_users()
            update.message.reply_text(f"ইউজার আইডি `{user_to_approve}` কে সফলভাবে অনুমোদিত করা হয়েছে।", parse_mode='Markdown')
        else:
            update.message.reply_text(f"এই ইউজার আইডি `{user_to_approve}` ইতিমধ্যেই অনুমোদিত।", parse_mode='Markdown')

    except (ValueError, IndexError):
        update.message.reply_text("অনুমোদন করতে, দয়া করে একটি সঠিক ইউজার আইডি দিন। যেমন: `/approve 123456789`", parse_mode='Markdown')

def main() -> None:
    """বট চালানো শুরু করে।"""
    updater = Updater(TELEGRAM_BOT_TOKEN)
    dispatcher = updater.dispatcher

    # কমান্ড হ্যান্ডলার যোগ
    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CommandHandler("get_signal", get_signal))
    dispatcher.add_handler(CommandHandler("approve", approve_user))

    # বট শুরু
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()