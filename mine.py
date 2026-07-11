import json
import os
import random
import threading
import time
from flask import Flask, request, jsonify, send_from_directory
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ==================== الإعدادات ====================
TOKEN = "8275263205:AAGVDQzrx2iAjfywohTFlWCgLRQy114aaeI"
ADMIN_IDS = [7993513720]  # ضع معرفك الرقمي هنا

# ==================== قاعدة البيانات ====================
def load_users():
    try:
        with open('users.json', 'r') as f:
            return json.load(f)
    except:
        return {"users": {}}

def save_users(data):
    with open('users.json', 'w') as f:
        json.dump(data, f, indent=2)

def get_user(user_id):
    db = load_users()
    uid = str(user_id)
    if uid not in db["users"]:
        db["users"][uid] = {
            "balance": 1000,
            "banned": False,
            "total_earned": 0,
            "games_played": 0,
            "history": []
        }
        save_users(db)
    return db["users"][uid]

def is_admin(user_id):
    return user_id in ADMIN_IDS

# ==================== كود HTML للعبة ====================
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🚀 Epic Rocket</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #1a1a2e;
            color: white;
            display: flex;
            justify-content: center;
            padding: 20px;
            min-height: 100vh;
        }
        #game-container {
            max-width: 400px;
            width: 100%;
            background: #16213e;
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }
        #header {
            display: flex;
            justify-content: space-between;
            padding: 10px;
            background: #0f3460;
            border-radius: 10px;
            margin-bottom: 15px;
        }
        #balance { color: #4CAF50; font-weight: bold; }
        #multiplier { color: #FFD700; font-weight: bold; }
        #rocket-area {
            background: #0a0a1a;
            border-radius: 12px;
            padding: 15px;
            text-align: center;
            margin-bottom: 15px;
            position: relative;
            min-height: 300px;
        }
        #rocket-canvas {
            width: 100%;
            height: 250px;
            background: #0a0a1a;
            border-radius: 8px;
        }
        #rocket-status {
            margin-top: 10px;
            font-size: 14px;
            color: #aaa;
        }
        #controls {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        #bet-section {
            display: flex;
            gap: 10px;
            align-items: center;
            background: #1a1a3e;
            padding: 12px;
            border-radius: 10px;
        }
        #bet-section label {
            font-size: 14px;
            color: #aaa;
        }
        #bet-input {
            flex: 1;
            padding: 8px;
            background: #0a0a1a;
            border: 1px solid #333;
            border-radius: 6px;
            color: white;
            font-size: 16px;
        }
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 8px 20px;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
        }
        .btn-primary:hover { transform: scale(1.05); }
        .btn-success {
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
            flex: 1;
        }
        .btn-success:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .btn-secondary {
            background: #2c3e50;
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
            flex: 1;
        }
        #action-section {
            display: flex;
            gap: 10px;
        }
        #history {
            margin-top: 15px;
            background: #0f0f2a;
            border-radius: 10px;
            padding: 12px;
            max-height: 120px;
            overflow-y: auto;
        }
        #history h4 { color: #aaa; margin-bottom: 8px; }
        #history-list {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }
        .history-item {
            background: #1a1a3e;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
        }
        .history-item.win { background: #2e7d32; color: #81c784; }
        .history-item.lose { background: #7d2e2e; color: #ef9a9a; }
    </style>
</head>
<body>
    <div id="game-container">
        <div id="header">
            <div id="balance">💰 الرصيد: <span id="balance-amount">0</span></div>
            <div id="multiplier">📈 المضاعف: <span id="multiplier-value">1.00</span>x</div>
        </div>
        
        <div id="rocket-area">
            <canvas id="rocket-canvas"></canvas>
            <div id="rocket-status">🚀 اضغط "انطلق" لبدء اللعبة</div>
        </div>
        
        <div id="controls">
            <div id="bet-section">
                <label>💰 الرهان:</label>
                <input type="number" id="bet-input" value="10" min="1">
                <button id="bet-btn" class="btn-primary">🚀 انطلق</button>
            </div>
            <div id="action-section">
                <button id="cashout-btn" class="btn-success" disabled>🟢 سحب</button>
                <button id="auto-cashout-btn" class="btn-secondary">🤖 سحب تلقائي (2x)</button>
            </div>
        </div>
        
        <div id="history">
            <h4>📋 آخر النتائج</h4>
            <div id="history-list"></div>
        </div>
    </div>
    
    <script>
        // ========== المتغيرات ==========
        let balance = 1000;
        let currentBet = 10;
        let multiplier = 1.0;
        let gameActive = false;
        let rocketY = 250;
        let rocketHeight = 40;
        let gameInterval = null;
        let crashed = false;
        let autoCashoutMultiplier = 0;
        const userId = new URLSearchParams(window.location.search).get('user_id') || '0';
        
        // ========== العناصر ==========
        const canvas = document.getElementById('rocket-canvas');
        const ctx = canvas.getContext('2d');
        const balanceSpan = document.getElementById('balance-amount');
        const multiplierSpan = document.getElementById('multiplier-value');
        const betInput = document.getElementById('bet-input');
        const betBtn = document.getElementById('bet-btn');
        const cashoutBtn = document.getElementById('cashout-btn');
        const autoCashoutBtn = document.getElementById('auto-cashout-btn');
        const statusDiv = document.getElementById('rocket-status');
        const historyList = document.getElementById('history-list');
        
        canvas.width = 380;
        canvas.height = 250;
        
        // ========== جلب الرصيد ==========
        async function fetchBalance() {
            try {
                const res = await fetch('/api/game', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({user_id: userId, action: 'get_balance'})
                });
                const data = await res.json();
                balance = data.balance || 1000;
                updateBalance();
            } catch(e) {}
        }
        
        // ========== إرسال للبوت ==========
        function sendToBot(data) {
            fetch('/api/game', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({user_id: userId, ...data})
            })
            .then(res => res.json())
            .then(data => {
                if (data.balance !== undefined) {
                    balance = data.balance;
                    updateBalance();
                }
            })
            .catch(e => console.error(e));
        }
        
        // ========== الرسم ==========
        function drawRocket(y) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            // خطوط المضاعف
            for (let i = 1; i <= 5; i++) {
                const x = (i/5)*canvas.width;
                ctx.beginPath();
                ctx.moveTo(x, 0);
                ctx.lineTo(x, canvas.height);
                ctx.strokeStyle = '#1a1a3e';
                ctx.lineWidth = 1;
                ctx.stroke();
                ctx.fillStyle = '#555';
                ctx.font = '10px Arial';
                ctx.fillText(i+'x', x-10, 15);
            }
            // الصاروخ
            const rx = 30, w = 30, h = rocketHeight;
            const grad = ctx.createLinearGradient(rx, y, rx+w, y);
            grad.addColorStop(0, '#ff6b6b');
            grad.addColorStop(1, '#ee5a24');
            ctx.fillStyle = grad;
            ctx.fillRect(rx, y, w, h);
            ctx.beginPath();
            ctx.moveTo(rx, y);
            ctx.lineTo(rx+w/2, y-15);
            ctx.lineTo(rx+w, y);
            ctx.fillStyle = '#ff6b6b';
            ctx.fill();
            ctx.fillStyle = '#4a69bd';
            ctx.beginPath();
            ctx.arc(rx+15, y+15, 6, 0, Math.PI*2);
            ctx.fill();
            ctx.fillStyle = '#82ccdd';
            ctx.beginPath();
            ctx.arc(rx+15, y+15, 3, 0, Math.PI*2);
            ctx.fill();
            if (gameActive) {
                ctx.fillStyle = '#ffa502';
                ctx.beginPath();
                ctx.moveTo(rx+5, y+h);
                ctx.lineTo(rx+15, y+h+20+Math.random()*10);
                ctx.lineTo(rx+25, y+h);
                ctx.fill();
                ctx.fillStyle = '#ff6348';
                ctx.beginPath();
                ctx.moveTo(rx+8, y+h);
                ctx.lineTo(rx+15, y+h+12+Math.random()*8);
                ctx.lineTo(rx+22, y+h);
                ctx.fill();
            }
            ctx.fillStyle = 'white';
            ctx.font = 'bold 16px Arial';
            ctx.textAlign = 'center';
            ctx.fillText(multiplier.toFixed(2)+'x', rx+15, y-25);
        }
        
        // ========== اللعبة ==========
        function startGame() {
            if (gameActive) return;
            currentBet = parseInt(betInput.value) || 10;
            if (currentBet > balance) {
                statusDiv.textContent = '❌ رصيدك غير كافٍ!';
                return;
            }
            balance -= currentBet;
            updateBalance();
            gameActive = true;
            crashed = false;
            multiplier = 1.0;
            rocketY = canvas.height - rocketHeight;
            rocketHeight = 40;
            betBtn.disabled = true;
            cashoutBtn.disabled = false;
            statusDiv.textContent = '🚀 الصاروخ ينطلق...';
            if (gameInterval) clearInterval(gameInterval);
            gameInterval = setInterval(updateGame, 50);
        }
        
        function updateGame() {
            if (!gameActive) return;
            const speed = 0.02 + (multiplier * 0.005);
            multiplier += speed;
            rocketY -= 2 + (multiplier * 0.5);
            rocketHeight += 0.2;
            if (Math.random() < multiplier/80 && multiplier > 1.5) {
                crashGame();
                return;
            }
            if (multiplier > 100) { crashGame(); return; }
            multiplierSpan.textContent = multiplier.toFixed(2);
            drawRocket(rocketY);
            if (autoCashoutMultiplier > 0 && multiplier >= autoCashoutMultiplier) {
                cashOut();
            }
        }
        
        function cashOut() {
            if (!gameActive || crashed) return;
            gameActive = false;
            if (gameInterval) clearInterval(gameInterval);
            const winnings = Math.floor(currentBet * multiplier);
            balance += winnings;
            updateBalance();
            cashoutBtn.disabled = true;
            betBtn.disabled = false;
            statusDiv.textContent = '✅ سحبت '+winnings+' عملة! ('+multiplier.toFixed(2)+'x)';
            addHistory(winnings, true);
            sendToBot({action: 'cash_out', bet: currentBet, multiplier: multiplier});
            multiplier = 1.0;
            multiplierSpan.textContent = '1.00';
            autoCashoutMultiplier = 0;
        }
        
        function crashGame() {
            if (crashed) return;
            crashed = true;
            gameActive = false;
            if (gameInterval) clearInterval(gameInterval);
            cashoutBtn.disabled = true;
            betBtn.disabled = false;
            statusDiv.textContent = '💥 انفجر عند '+multiplier.toFixed(2)+'x!';
            addHistory(-currentBet, false);
            sendToBot({action: 'crash', bet: currentBet, multiplier: multiplier});
            multiplier = 1.0;
            multiplierSpan.textContent = '1.00';
            autoCashoutMultiplier = 0;
        }
        
        function updateBalance() {
            balanceSpan.textContent = balance;
        }
        
        function addHistory(amount, win) {
            const item = document.createElement('div');
            item.className = 'history-item '+(win?'win':'lose');
            item.textContent = win?'+'+amount:'-'+Math.abs(amount);
            historyList.prepend(item);
            if (historyList.children.length > 20) {
                historyList.removeChild(historyList.lastChild);
            }
        }
        
        // ========== الأحداث ==========
        betBtn.addEventListener('click', startGame);
        cashoutBtn.addEventListener('click', cashOut);
        autoCashoutBtn.addEventListener('click', function() {
            autoCashoutMultiplier = 2.0;
            statusDiv.textContent = '🤖 سحب تلقائي عند 2.00x';
        });
        
        // ========== التشغيل ==========
        fetchBalance();
        drawRocket(canvas.height - rocketHeight);
        updateBalance();
    </script>
</body>
</html>
"""

# ==================== سيرفر Flask ====================
app = Flask(__name__)

@app.route('/')
def index():
    user_id = request.args.get('user_id', '0')
    return HTML_PAGE.replace('const userId = new URLSearchParams', 
                            f'const userId = "{user_id}"; //')

@app.route('/api/game', methods=['POST'])
def game_api():
    data = request.json
    user_id = data.get('user_id')
    action = data.get('action')
    bet = data.get('bet', 0)
    multiplier = data.get('multiplier', 1.0)
    
    if not user_id:
        return jsonify({"error": "No user_id"}), 400
    
    db = load_users()
    uid = str(user_id)
    if uid not in db["users"]:
        db["users"][uid] = {"balance": 1000, "banned": False, "total_earned": 0, "games_played": 0, "history": []}
    
    user = db["users"][uid]
    
    if action == "cash_out":
        winnings = int(bet * multiplier)
        user["balance"] += winnings
        user["total_earned"] += winnings
        user["games_played"] += 1
        if len(user.get("history", [])) >= 10:
            user["history"] = user["history"][1:]
        user["history"].append(f"+{winnings} ({multiplier:.2f}x)")
        save_users(db)
        return jsonify({"success": True, "balance": user["balance"], "winnings": winnings})
    
    elif action == "crash":
        user["games_played"] += 1
        if len(user.get("history", [])) >= 10:
            user["history"] = user["history"][1:]
        user["history"].append(f"-{bet} (انفجر)")
        save_users(db)
        return jsonify({"success": True, "balance": user["balance"]})
    
    elif action == "get_balance":
        return jsonify({"balance": user["balance"], "banned": user["banned"]})
    
    return jsonify({"success": False})

# ==================== بوت تيليجرام ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    if user.get("banned", False):
        await update.message.reply_text("🚫 أنت محظور!")
        return
    
    # الحصول على رابط السيرفر (من البيئة أو المحلي)
    webapp_url = os.environ.get('WEBAPP_URL', 'http://localhost:8080')
    
    keyboard = [
        [InlineKeyboardButton("🚀 افتح لعبة الصاروخ", 
                             web_app=WebAppInfo(url=f"{webapp_url}?user_id={user_id}"))],
        [InlineKeyboardButton("💰 رصيدي", callback_data="balance"),
         InlineKeyboardButton("📊 إحصائياتي", callback_data="stats")],
        [InlineKeyboardButton("📋 آخر 5 ألعاب", callback_data="history")]
    ]
    if is_admin(user_id):
        keyboard.append([InlineKeyboardButton("⚙️ لوحة التحكم", callback_data="admin_panel")])
    
    await update.message.reply_text(
        f"🎮 **مرحباً في Epic Rocket!**\n\n"
        f"💰 رصيدك: {user['balance']:,} عملة\n"
        f"🏆 الأرباح: {user.get('total_earned', 0):,}\n"
        f"🎮 عدد الألعاب: {user.get('games_played', 0)}\n\n"
        f"⚠️ اضغط الزر لفتح اللعبة!",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    user = get_user(user_id)
    
    if data == "balance":
        await query.edit_message_text(f"💰 **رصيدك:** {user['balance']:,} عملة", parse_mode="Markdown")
    elif data == "stats":
        await query.edit_message_text(
            f"📊 **إحصائياتك:**\n\n"
            f"💰 الرصيد: {user['balance']:,}\n"
            f"🏆 الأرباح: {user.get('total_earned', 0):,}\n"
            f"🎮 عدد الألعاب: {user.get('games_played', 0)}",
            parse_mode="Markdown"
        )
    elif data == "history":
        history = user.get("history", [])
        if not history:
            history = ["لا توجد ألعاب بعد"]
        text = "📋 **آخر النتائج:**\n\n" + "\n".join([f"{i+1}. {h}" for i, h in enumerate(history[-5:])])
        await query.edit_message_text(text, parse_mode="Markdown")
    elif data == "admin_panel" and is_admin(user_id):
        keyboard = [
            [InlineKeyboardButton("💸 إرسال عملات", callback_data="admin_send")],
            [InlineKeyboardButton("🚫 حظر مستخدم", callback_data="admin_ban")],
            [InlineKeyboardButton("✅ فك الحظر", callback_data="admin_unban")],
            [InlineKeyboardButton("🔙 رجوع", callback_data="back_main")]
        ]
        await query.edit_message_text("⚙️ **لوحة التحكم**", 
                                     reply_markup=InlineKeyboardMarkup(keyboard),
                                     parse_mode="Markdown")
    elif data == "admin_send" and is_admin(user_id):
        await query.edit_message_text("📤 استخدم: `/give @username المبلغ`", parse_mode="Markdown")
    elif data == "admin_ban" and is_admin(user_id):
        await query.edit_message_text("🚫 استخدم: `/ban @username`", parse_mode="Markdown")
    elif data == "admin_unban" and is_admin(user_id):
        await query.edit_message_text("✅ استخدم: `/unban @username`", parse_mode="Markdown")
    elif data == "back_main":
        await start(update, context)

async def give_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    try:
        username = context.args[0].replace("@", "")
        amount = int(context.args[1])
        db = load_users()
        for uid in db["users"]:
            if username in uid:
                db["users"][uid]["balance"] += amount
                save_users(db)
                await update.message.reply_text(f"✅ تم إرسال {amount:,} عملة")
                return
        await update.message.reply_text("❌ لم أجد المستخدم!")
    except:
        await update.message.reply_text("❌ استخدم: `/give @username المبلغ`")

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    try:
        username = context.args[0].replace("@", "")
        db = load_users()
        for uid in db["users"]:
            if username in uid:
                db["users"][uid]["banned"] = True
                save_users(db)
                await update.message.reply_text(f"🚫 تم حظر @{username}")
                return
        await update.message.reply_text("❌ لم أجد المستخدم!")
    except:
        await update.message.reply_text("❌ استخدم: `/ban @username`")

async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    try:
        username = context.args[0].replace("@", "")
        db = load_users()
        for uid in db["users"]:
            if username in uid:
                db["users"][uid]["banned"] = False
                save_users(db)
                await update.message.reply_text(f"✅ تم فك الحظر عن @{username}")
                return
        await update.message.reply_text("❌ لم أجد المستخدم!")
    except:
        await update.message.reply_text("❌ استخدم: `/unban @username`")

# ==================== تشغيل البوت ====================
def run_bot():
    app_bot = Application.builder().token(TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CommandHandler("give", give_command))
    app_bot.add_handler(CommandHandler("ban", ban_command))
    app_bot.add_handler(CommandHandler("unban", unban_command))
    app_bot.add_handler(CallbackQueryHandler(handle_callback))
    print("🤖 البوت يعمل...")
    app_bot.run_polling()

# ==================== التشغيل الرئيسي ====================
if __name__ == "__main__":
    import threading
    # تشغيل البوت في خيط منفصل
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    
    # تشغيل السيرفر
    port = int(os.environ.get('PORT', 8080))
    print(f"🌐 السيرفر يعمل على المنفذ {port}")
    app.run(host='0.0.0.0', port=port)