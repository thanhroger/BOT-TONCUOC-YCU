import math
import requests
from telegram import (
    Update, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# ================== CONFIG ==================
TOKEN = "8225253506:AAEvAskGwU_5_RBupbO-GTp9H-glaiLKFu8"

SHEET_ID = "1-g1LPhzIQoY0YpcHv5y3V-6f04ijI6ZoFErR95FzV9c"
API_KEY = "AIzaSyAamXi0vOO1F8hlbJCzPLAGI1yQzzNX7kk"
SHEET_NAME = "DATA_NO_CUOC"

PAGE_SIZE = 15

# ================== LOAD DATA ==================

def load_data():
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{SHEET_NAME}?key={API_KEY}"
    r = requests.get(url, timeout=30)
    data = r.json()

    values = data.get("values", [])
    if len(values) < 2:
        return []

    headers = values[0]

    def idx(colname):
        for i, h in enumerate(headers):
            if h.strip().lower() == colname.lower():
                return i
        return None

    cols = {
        "ten": idx("Tên khách hàng"),
        "hd": idx("Số hợp đồng"),
        "tb": idx("Số TB"),
        "dt": idx("Số ĐT liên hệ"),
        "diachi": idx("Địa chỉ TBC"),
        "ql": idx("Hình thức quản lý"),
        "ctv": idx("Mã CTV"),
        "dv": idx("Dịch vụ"),
        "ton": idx("TỒN"),
        "c20": idx("Chặn ngày 20"),
        "c21": idx("Chặn ngày 21"),
        "c25": idx("Chặn ngày 25"),
        "xa": idx("Xã"),
    }

    rows = []

    for row in values[1:]:
        try:
            def get(i):
                if i is None or i >= len(row):
                    return ""
                return str(row[i]).strip()

            ton_raw = get(cols["ton"]).replace(",", "").replace(".", "")
            ton = int(ton_raw) if ton_raw.isdigit() else 0

            rows.append({
                "ten": get(cols["ten"]),
                "hd": get(cols["hd"]),
                "tb": get(cols["tb"]),
                "dt": get(cols["dt"]),
                "diachi": get(cols["diachi"]),
                "ql": get(cols["ql"]),
                "ctv": get(cols["ctv"]).upper(),
                "dv": get(cols["dv"]),
                "ton": ton,
                "c20": get(cols["c20"]).upper(),
                "c21": get(cols["c21"]).upper(),
                "c25": get(cols["c25"]).upper(),
                "xa": get(cols["xa"]),
            })
        except:
            continue

    print("✅ Loaded", len(rows), "records")
    return rows

DB = []

# ================== UI ==================

def main_keyboard():
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("📋 Tra cứu nợ cước")],
            [KeyboardButton("🔄 Tải lại dữ liệu")],
            [KeyboardButton("ℹ️ Hướng dẫn")]
        ],
        resize_keyboard=True
    )

# ================== BOT ==================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "🤖 *BOT TRA CỨU NỢ CƯỚC YCU*\n\n"
        "👉 Cách dùng:\n"
        "• Bấm *📋 Tra cứu nợ cước* → chọn *CTV*\n"
        "• Hoặc *gõ thẳng SỐ THUÊ BAO* để tra nhanh\n\n"
        "💡 *Mẹo:* Chạm vào *HĐ/TB* để copy. Chạm *SĐT* để gọi.",
        reply_markup=main_keyboard(),
        parse_mode="Markdown"
    )

async def reload_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global DB
    DB = load_data()
    await update.message.reply_text("🔄 Đã tải lại dữ liệu từ Google Sheet.")

# ================== TEXT ==================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if text == "ℹ️ Hướng dẫn":
        await start(update, context)
        return

    if text == "🔄 Tải lại dữ liệu":
        await reload_data(update, context)
        return

    if text == "📋 Tra cứu nợ cước":
        # Hiện danh sách CTV
        ctv_list = sorted({x["ctv"] for x in DB if x["ctv"]})
        if not ctv_list:
            await update.message.reply_text("❌ Không có CTV trong dữ liệu.")
            return

        buttons = []
        row = []
        for i, ctv in enumerate(ctv_list, start=1):
            row.append(InlineKeyboardButton(ctv, callback_data=f"CTV|{ctv}"))
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)

        await update.message.reply_text(
            "👉 *Chọn MÃ CTV:*",
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
        return

    # ====== CÒN LẠI: TRA CỨU THEO THUÊ BAO ======
    key = text.lower()
    tb_results = [x for x in DB if key in x["tb"].lower()]

    if tb_results:
        await show_tb_detail(update, tb_results)
        return

    await update.message.reply_text("❌ Không hiểu yêu cầu. Bấm *Tra cứu nợ cước* hoặc nhập *Số thuê bao*.", parse_mode="Markdown")

# ================== TRA CỨU THEO TB ==================

async def show_tb_detail(update: Update, results):
    if not results:
        await update.message.reply_text("❌ Không tìm thấy thuê bao này.")
        return

    for x in results:
        chan = []
        if x.get("c20") == "X":
            chan.append("20")
        if x.get("c25") == "X":
            chan.append("25")

        chan_txt = ""
        if chan:
            chan_txt = "⛔ *Chặn:* " + ", ".join(chan) + "\n"

        text = (
            f"👤 *{x['ten']}*\n"
            f"📄 HĐ: `{x['hd']}`   📋\n"
            f"📱 TB: `{x['tb']}`   📋\n"
            f"📞 SĐT: {x['dt']}   📞\n"
            f"📍 ĐC: {x['diachi']}\n"
            f"🏘 Xã: {x['xa']}\n"
            f"📦 DV: {x['dv']}\n"
            f"💰 Tồn: {x['ton']:,} đ\n"
            f"{chan_txt}"
        )

        buttons = []
        if x["dt"]:
            buttons.append([InlineKeyboardButton("📞 GỌI", url=f"tel:{x['dt']}")])

        await update.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(buttons) if buttons else None,
            parse_mode="Markdown"
        )

# ================== MENU CLICK ==================

async def menu_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("CTV|"):
        _, ma = data.split("|", 1)
        context.user_data.clear()
        context.user_data["ctv"] = ma

        keyboard = [
            [InlineKeyboardButton("📌 Lấy tồn CĐ", callback_data="TON_CD")],
            [InlineKeyboardButton("📌 Lấy tồn DĐ", callback_data="TON_DD")],
            [InlineKeyboardButton("⛔ Chặn ngày 20", callback_data="CHAN20")],
            [InlineKeyboardButton("⛔ Chặn ngày 25", callback_data="CHAN25")],
        ]

        await query.edit_message_text(
            f"✅ *CTV:* {ma}\n👉 Chọn chức năng:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        return

    action = data
    ma = context.user_data.get("ctv")
    if not ma:
        await query.edit_message_text("❌ Vui lòng chọn lại CTV.")
        return

    data_all = [x for x in DB if x["ctv"] == ma]

    if action == "TON_CD":
        data_all = [x for x in data_all if x["dv"] == "CĐ" and x["ton"] > 0]
    elif action == "TON_DD":
        data_all = [x for x in data_all if x["dv"] == "DĐ" and x["ton"] > 0]
    elif action == "CHAN20":
        data_all = [x for x in data_all if x["c20"] == "X"]
    elif action == "CHAN25":
        data_all = [x for x in data_all if x["c25"] == "X"]

    if not data_all:
        await query.edit_message_text("❌ Không có dữ liệu phù hợp.")
        return

    # Sort theo Xã, rồi tiền tồn giảm dần
    data_all.sort(key=lambda x: (x["xa"], -x["ton"]))

    context.user_data["result"] = data_all

    # Tách theo Xã
    xa_map = {}
    for x in data_all:
        xa_map.setdefault(x["xa"], []).append(x)

    buttons = []
    for xa in xa_map:
        buttons.append([InlineKeyboardButton(f"📍 {xa}", callback_data=f"XA|{xa}")])

    total_kh = len(data_all)
    total_tien = sum(x["ton"] for x in data_all)

    await query.edit_message_text(
        f"📊 *Tổng:* {total_kh} KH – {total_tien:,} đ\n👉 Chọn *XÃ*:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

# ================== CHỌN XÃ ==================

async def xa_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _, xa = query.data.split("|", 1)

    data = context.user_data.get("result", [])
    data_xa = [x for x in data if x["xa"] == xa]

    context.user_data["data_xa"] = data_xa
    context.user_data["page"] = 0
    context.user_data["xa"] = xa

    await show_page(query, context)

# ================== SHOW PAGE ==================

async def show_page(query, context):
    data = context.user_data["data_xa"]
    page = context.user_data["page"]
    xa = context.user_data["xa"]

    total = len(data)
    pages = math.ceil(total / PAGE_SIZE)

    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    sub = data[start:end]

    text = (
        f"📍 *XÃ: {xa}*\n"
        f"📄 Trang {page+1}/{pages}\n"
        f"💡 _Chạm HĐ/TB để copy – chạm SĐT để gọi_\n\n"
    )

    for i, x in enumerate(sub, start=1):
        chan = []
        if x.get("c20") == "X":
            chan.append("20")
        if x.get("c25") == "X":
            chan.append("25")

        chan_txt = ""
        if chan:
            chan_txt = "⛔ *Chặn:* " + ", ".join(chan) + "\n"

        text += (
            f"{i}. *{x['ten']}*\n"
            f"   📄 HĐ: `{x['hd']}`   📋\n"
            f"   📱 TB: `{x['tb']}`   📋\n"
            f"   📞 SĐT: {x['dt']}   📞\n"
            f"   💰 Tồn: {x['ton']:,} đ\n"
            f"   📦 DV: {x['dv']}\n"
            f"{'   ' + chan_txt if chan_txt else ''}\n"
        )

    buttons = []
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Trước", callback_data="PAGE|PREV"))
    if page < pages - 1:
        nav.append(InlineKeyboardButton("➡️ Sau", callback_data="PAGE|NEXT"))
    if nav:
        buttons.append(nav)

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons) if buttons else None,
        parse_mode="Markdown"
    )

# ================== PAGE CLICK ==================

async def page_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("PAGE"):
        _, direction = data.split("|")
        if direction == "NEXT":
            context.user_data["page"] += 1
        else:
            context.user_data["page"] -= 1

        await show_page(query, context)

# ================== MAIN ==================

def main():
    global DB
    DB = load_data()

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reload", reload_data))

    app.add_handler(CallbackQueryHandler(menu_click, pattern="^(CTV\\||TON_|CHAN)"))
    app.add_handler(CallbackQueryHandler(xa_click, pattern="^XA\\|"))
    app.add_handler(CallbackQueryHandler(page_click, pattern="^PAGE\\|"))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("🤖 Bot nợ cước running...")
    app.run_polling()

if __name__ == "__main__":
    main()
