# ================== BOT TRA CỨU NỢ CƯỚC YCU - V2 FULL ==================
# ================== QUY ƯỚC CODE V2 - KHÔNG ĐƯỢC VI PHẠM ==================
# 1. % = (Tồn đầu kỳ - Còn tồn) / Tồn đầu kỳ * 100
# 2. MẪU SỐ = TỔNG TỒN ĐẦU KỲ (KHÔNG LỌC KH CÒN NỢ)
# 3. "Còn tồn" = tổng TỒN của KH ton > 0
# 4. Áp dụng cho: Dashboard, CTV, DV, Nhóm nợ, Xã
# ======================================================================

import requests
from datetime import datetime, timedelta
from telegram import (
    Update, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# ================== CONFIG ==================
TOKEN = "8477298169:AAGzVlu7ZyTVBu1edKIKc8-WD0UuUkw7oQU"

SHEET_ID = "1-g1LPhzIQoY0YpcHv5y3V-6f04ijI6ZoFErR95FzV9c"
API_KEY = "AIzaSyBdJJLYbKdUISWgT3MLAD5VP-6we5c_QwM"
SHEET_NAME = "DATA_NO_CUOC"

KPI_TARGET = 96.95

# ================== GLOBAL ==================
DB = []
LAST_MODIFIED_TEXT = "Không xác định"
LAST_LOAD_TIME_TEXT = "Chưa tải"

# ================== TIME ==================
def now_vn():
    return datetime.utcnow() + timedelta(hours=7)

def fmt_dt(dt):
    return dt.strftime("%d/%m/%Y %H:%M:%S")

def vn_time_from_iso(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        dt = dt + timedelta(hours=7)
        return fmt_dt(dt)
    except:
        return "Không xác định"

def get_sheet_modified_time():
    try:
        url = f"https://www.googleapis.com/drive/v3/files/{SHEET_ID}?fields=modifiedTime&key={API_KEY}"
        r = requests.get(url, timeout=20)
        j = r.json()
        mt = j.get("modifiedTime")
        if not mt:
            return "Không xác định"
        return vn_time_from_iso(mt)
    except:
        return "Không xác định"

# ================== LOAD DATA ==================
def load_data():
    
    global LAST_MODIFIED_TEXT, LAST_LOAD_TIME_TEXT

    LAST_MODIFIED_TEXT = get_sheet_modified_time()
    LAST_LOAD_TIME_TEXT = fmt_dt(now_vn())

    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{SHEET_NAME}?key={API_KEY}"
    r = requests.get(url, timeout=30)
    data = r.json()

    values = data.get("values", [])
    if len(values) < 2:
        return []

    headers = values[0]

    def idx(col):
        for i, h in enumerate(headers):
            if h.strip().lower() == col.lower():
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
        "tondk": idx("Tồn đầu kỳ"),
        "xa": idx("Xã"),
        "c15": idx("Chặn ngày 15"),
        "c20": idx("Chặn ngày 20"),
        "c21": idx("Chặn ngày 21"),
        "c25": idx("Chặn ngày 25"),
        "c28": idx("Chặn ngày 28"),
    }

    rows = []

    for row in values[1:]:
        try:
            def get(i):
                if i is None or i >= len(row):
                    return ""
                return str(row[i]).strip()

            ton = int(get(cols["ton"]).replace(",", "").replace(".", "") or 0)
            tondk = int(get(cols["tondk"]).replace(",", "").replace(".", "") or 0)

            rows.append({
                "ten": get(cols["ten"]),
                "hd": get(cols["hd"]),
                "tb": get(cols["tb"]),
                "dt": get(cols["dt"]),
                "diachi": get(cols["diachi"]),
                "ql": get(cols["ql"]).strip().upper(),
                "ctv": get(cols["ctv"]).strip().upper(),
                "dv": get(cols["dv"]).strip().upper(),
                "ton": ton,
                "tondk": tondk,
                "xa": get(cols["xa"]),
                "c15": get(cols["c15"]).strip().upper(),
                "c20": get(cols["c20"]).strip().upper(),
                "c21": get(cols["c21"]).strip().upper(),
                "c25": get(cols["c25"]).strip().upper(),
                "c28": get(cols["c28"]).strip().upper(),
            })
        except:
            continue

    print("✅ Loaded", len(rows), "records")
    return rows
# ================== AUTO RELOAD ==================
def ensure_fresh_data():
    global DB
    try:
        DB = load_data()
        print("🔄 Auto reload data from Google Sheet")
    except Exception as e:
        print("❌ Reload error:", e)

# ================== CORE CALC ==================
def split_scope(data):
    sub_all = data
    sub_con = [x for x in data if x["ton"] > 0]
    return sub_all, sub_con

def sum_field(data, field):
    return sum(x.get(field, 0) for x in data)

def calc_scope(data):
    sub_all, sub_con = split_scope(data)

    tdk = sum_field(sub_all, "tondk")
    con = sum_field(sub_con, "ton")
    dathu = tdk - con

    if tdk > 0:
        pct = dathu / tdk * 100
    else:
        pct = 0

    return {
        "tdk": tdk,
        "con": con,
        "dathu": dathu,
        "pct": pct,
        "kh_con": len(sub_con)
    }

def color_by_percent(p, avg):
    if p >= avg:
        return "🟢"
    if p >= avg - 10:
        return "🟡"
    return "🔴"

# ================== UI ==================
def main_keyboard():
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("📊 Dashboard")],
            [KeyboardButton("🏆 Xếp hạng CTV")],
            [KeyboardButton("📋 Danh sách KH tồn")],
            [KeyboardButton("🔍 Tra cứu 1 KH")],
            [KeyboardButton("🔄 Tải lại dữ liệu")],
        ],
        resize_keyboard=True
    )

def header_text():
    return (
        "🤖 *BOT TRA CỨU NỢ CƯỚC YCU (V2)*\n"
        f"🕒 *Sheet cập nhật:* {LAST_MODIFIED_TEXT}\n"
        f"📥 *Bot tải lúc:* {LAST_LOAD_TIME_TEXT}\n\n"
    )

# ================== BUILD DASHBOARD ==================
def build_dashboard(data):
    total = calc_scope(data)

    lines = []
    lines.append("📊 *DASHBOARD TOÀN CỤM*\n")
    lines.append(f"👥 *KH còn tồn:* **{total['kh_con']}**")
    lines.append(f"💼 *Tồn đầu kỳ:* **{total['tdk']:,} đ**")
    lines.append(f"💸 *Đã thu:* **{total['dathu']:,} đ**")
    lines.append(f"💳 *Còn tồn:* **{total['con']:,} đ**")
    lines.append(f"📈 *Hoàn thành:* **{total['pct']:.2f}%**")
    lines.append(f"🎯 *KPI:* **{KPI_TARGET}%**")

    need = max(0, total["tdk"] * KPI_TARGET / 100 - total["dathu"])
    lines.append(f"⚠️ *Cần thu thêm:* **{int(need):,} đ** để đạt KPI\n")

    avg = total["pct"]

    lines.append("📦 *THEO DỊCH VỤ*")
    for dv in ["CĐ", "DĐ"]:
        sub = [x for x in data if x["dv"] == dv]
        if not sub:
            continue
        r = calc_scope(sub)
        icon = color_by_percent(r["pct"], avg)
        lines.append(f"{icon} *{dv}:* KH **{r['kh_con']}** | Còn **{r['con']:,}** | **{r['pct']:.2f}%**")

    lines.append("\n📁 *THEO NHÓM NỢ*")
    for n in ["N1", "N2", "N3"]:
        sub = [x for x in data if x["ql"] == n]
        if not sub:
            continue
        r = calc_scope(sub)
        icon = color_by_percent(r["pct"], avg)
        lines.append(f"{icon} *{n}:* KH **{r['kh_con']}** | Còn **{r['con']:,}** | **{r['pct']:.2f}%**")

    lines.append("\n🏘 *TOP 5 XÃ TỒN NHIỀU TIỀN NHẤT*")

    xa_map = {}
    for x in data:
        xa_map.setdefault(x["xa"], []).append(x)

    rows = []
    for xa, lst in xa_map.items():
        r = calc_scope(lst)
        rows.append((xa, r))

    rows.sort(key=lambda x: x[1]["con"], reverse=True)

    for xa, r in rows[:5]:
        icon = color_by_percent(r["pct"], avg)
        lines.append(f"{icon} *{xa}:* KH **{r['kh_con']}** | Còn **{r['con']:,}** | **{r['pct']:.2f}%**")

    return "\n".join(lines)

# ================== RANK CTV ==================
async def show_rank_ctv_from_message(message):
    ctv_list = sorted({x["ctv"] for x in DB if x["ctv"]})

    rows = []
    for ctv in ctv_list:
        sub = [x for x in DB if x["ctv"] == ctv]
        r = calc_scope(sub)
        rows.append((ctv, r))

    rows.sort(key=lambda x: x[1]["pct"], reverse=True)

    avg_all = calc_scope(DB)["pct"]

    lines = ["🏆 *XẾP HẠNG CTV (% ĐÃ THU)*\n"]

    for i, (ctv, r) in enumerate(rows, 1):
        p = r["pct"]

        if p >= avg_all:
            color = "🟢"
        elif p >= avg_all - 10:
            color = "🟡"
        else:
            color = "🔴"

        medal = ""
        if i == 1:
            medal = "🏆 "
        elif i == 2:
            medal = "🥈 "
        elif i == 3:
            medal = "🥉 "

        kpi_icon = " 🎯" if p >= KPI_TARGET else ""

        lines.append(
            f"{medal}{i}. {color}{kpi_icon} *{ctv}:* **{p:.2f}%** | Còn **{r['con']:,}**"
        )

    buttons = []
    for ctv, _ in rows:
        buttons.append([InlineKeyboardButton(ctv, callback_data=f"CTV_DASH|{ctv}")])

    await message.reply_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

# ================== HELPERS (CHẶN + BASE ROWS) ==================
def get_chan_txt(x):
    for d in ["15","20","21","25","28"]:
        if x.get(f"c{d}") == "X":
            return f"Chặn {d}"
    return ""

def base_rows(ctx):
    rows = [x for x in DB if x["ton"] > 0]

    if ctx.get("ctv"):
        rows = [x for x in rows if x["ctv"] == ctx["ctv"]]

    if ctx.get("dv") and ctx["dv"] != "ALL":
        rows = [x for x in rows if x["dv"] == ctx["dv"]]

    if ctx.get("xa") and ctx["xa"] != "ALL":
        rows = [x for x in rows if x["xa"] == ctx["xa"]]

    if ctx.get("no") and ctx["no"] != "ALL":
        rows = [x for x in rows if x["ql"] == ctx["no"]]

    if ctx.get("chan") and ctx["chan"] != "ALL":
        rows = [x for x in rows if x.get(f"c{ctx['chan']}") == "X"]

    return rows
def normalize_phone(s):
    if not s:
        return ""
    return "".join(c for c in s if c.isdigit())


# ================== SHOW FULL LIST ==================
async def show_full_list(query, rows):
    if not rows:
        await query.edit_message_text("❌ Không có KH.")
        return

    parts = []
    buf = "📄 *DANH SÁCH KH TỒN*\n\n"
    i = 1

    for x in rows:
        chan = get_chan_txt(x)
        nhom = x.get("ql","").strip() or "?"

        if x["dv"] == "CĐ":
            icon_dv = "🏠"
        elif x["dv"] == "DĐ":
            icon_dv = "📱"
        else:
            icon_dv = "📦"

        line_chan = f" / {chan}" if chan else ""

        # ✅ Chuẩn hoá SĐT
        dt = normalize_phone(x.get("dt",""))

        block = (
            f"{i}. 👤 *{x['ten']}*\n"
            f"📄 Số TB: `{x['tb']}`\n"
            f"🧾 Số HĐ: `{x['hd']}`\n"
            f"📞 SĐT: {dt}\n"
            f"🏠 Địa chỉ TBC: {x['diachi']}\n"
            f"💰 *Tiền tồn: {x['ton']:,} đ*\n"
            f"{icon_dv} {x['dv']} / {nhom}{line_chan}\n"
            f"--------------------------------\n"
        )

        if len(buf) + len(block) > 3500:
            parts.append(buf)
            buf = block
        else:
            buf += block

        i += 1

    if buf:
        parts.append(buf)

    await query.edit_message_text(parts[0], parse_mode="Markdown")
    for p in parts[1:]:
        await query.message.reply_text(p, parse_mode="Markdown")


# ================== TRA CỨU 1 KH ==================
async def handle_search_1(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = update.message.text.strip().upper()

    found = []
    for x in DB:
        tb = x["tb"].upper()
        hd = x["hd"].upper()
        if key in tb or key in hd:
            found.append(x)

    if not found:
        await update.message.reply_text("❌ Không tìm thấy KH.")
        return

    lines = ["🔎 *KẾT QUẢ TRA CỨU*\n"]

    for x in found[:20]:
        chan = get_chan_txt(x)
        nhom = x.get("ql","")
        line_chan = f" / {chan}" if chan else ""

        dt = normalize_phone(x.get("dt",""))

        lines.append(
            f"👤 *{x['ten']}*\n"
            f"📄 TB: `{x['tb']}` | 🧾 HĐ: `{x['hd']}`\n"
            f"📞 {dt}\n"
            f"💰 *Tồn:* {x['ton']:,} đ\n"
            f"📦 {x['dv']} / {nhom}{line_chan}\n"
            f"-------------------------"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ================== WIZARD DANH SÁCH KH ==================
async def start_wizard_kh_from_message(message, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    ctvs = sorted({x["ctv"] for x in DB if x["ctv"]})
    buttons = []
    for c in ctvs:
        cnt = len([x for x in DB if x["ctv"] == c and x["ton"] > 0])
        buttons.append([InlineKeyboardButton(f"{c} ({cnt} KH)", callback_data=f"WCTV|{c}")])

    await message.reply_text("👉 Chọn CTV:", reply_markup=InlineKeyboardMarkup(buttons))

# ================== CALLBACK WIZARD ==================
async def wizard_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    ctx = context.user_data

    # ---- CTV ----
    if data.startswith("WCTV|"):
        ctv = data.split("|",1)[1]
        ctx.clear()
        ctx["ctv"] = ctv

        rows = base_rows(ctx)

        cd = len([x for x in rows if x["dv"] == "CĐ"])
        dd = len([x for x in rows if x["dv"] == "DĐ"])

        kb = [
            [InlineKeyboardButton(f"🏠 CĐ ({cd} KH)", callback_data="WDV|CĐ"),
             InlineKeyboardButton(f"📱 DĐ ({dd} KH)", callback_data="WDV|DĐ")],
            [InlineKeyboardButton(f"📦 Tất cả ({len(rows)} KH)", callback_data="WDV|ALL")]
        ]
        await query.edit_message_text(f"CTV: {ctv}\n👉 Chọn Dịch vụ:", reply_markup=InlineKeyboardMarkup(kb))
        return

    # ---- DV ----
    if data.startswith("WDV|"):
        dv = data.split("|",1)[1]
        ctx["dv"] = dv

        rows = base_rows(ctx)
        xa_map = {}
        for x in rows:
            xa_map.setdefault(x["xa"], 0)
            xa_map[x["xa"]] += 1

        buttons = [[InlineKeyboardButton(f"Tất cả ({len(rows)} KH)", callback_data="WXA|ALL")]]
        for xa, cnt in xa_map.items():
            buttons.append([InlineKeyboardButton(f"{xa} ({cnt} KH)", callback_data=f"WXA|{xa}")])

        await query.edit_message_text("👉 Chọn Xã:", reply_markup=InlineKeyboardMarkup(buttons))
        return

    # ---- XA ----
    if data.startswith("WXA|"):
        xa = data.split("|",1)[1]
        ctx["xa"] = xa

        rows = base_rows(ctx)
        n1 = len([x for x in rows if x["ql"]=="N1"])
        n2 = len([x for x in rows if x["ql"]=="N2"])
        n3 = len([x for x in rows if x["ql"]=="N3"])

        kb = [
            [InlineKeyboardButton(f"N1 ({n1} KH)", callback_data="WNO|N1"),
             InlineKeyboardButton(f"N2 ({n2} KH)", callback_data="WNO|N2"),
             InlineKeyboardButton(f"N3 ({n3} KH)", callback_data="WNO|N3")],
            [InlineKeyboardButton(f"Tất cả ({len(rows)} KH)", callback_data="WNO|ALL")]
        ]
        await query.edit_message_text("👉 Chọn Hình thức quản lý:", reply_markup=InlineKeyboardMarkup(kb))
        return

    # ---- NO ----
    if data.startswith("WNO|"):
        no = data.split("|",1)[1]
        ctx["no"] = no

        rows = base_rows(ctx)

        def cnt(d): return len([x for x in rows if x.get(f"c{d}")=="X"])

        kb = [
            [InlineKeyboardButton(f"15 ({cnt('15')} KH)", callback_data="WCH|15"),
             InlineKeyboardButton(f"20 ({cnt('20')} KH)", callback_data="WCH|20"),
             InlineKeyboardButton(f"21 ({cnt('21')} KH)", callback_data="WCH|21")],
            [InlineKeyboardButton(f"25 ({cnt('25')} KH)", callback_data="WCH|25"),
             InlineKeyboardButton(f"28 ({cnt('28')} KH)", callback_data="WCH|28")],
            [InlineKeyboardButton(f"Bỏ lọc ({len(rows)} KH)", callback_data="WCH|ALL")]
        ]
        await query.edit_message_text("👉 Chọn Ngày chặn:", reply_markup=InlineKeyboardMarkup(kb))
        return

    # ---- CHẶN => SHOW ----
    if data.startswith("WCH|"):
        chan = data.split("|",1)[1]
        ctx["chan"] = chan

        rows = base_rows(ctx)
        rows.sort(key=lambda x: -x["ton"])

        await show_full_list(query, rows)
        return

# ================== MENU TEXT ==================
async def reload_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global DB
    DB = load_data()
    await update.message.reply_text("🔄 Đã tải lại dữ liệu")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
        # Auto reload data mỗi khi user bấm chức năng hoặc gõ tra cứu
    ensure_fresh_data()

    if text == "🔄 Tải lại dữ liệu":
        await reload_data(update, context)
        return

    if text == "📊 Dashboard":
        txt = build_dashboard(DB)
        buttons = [
            [InlineKeyboardButton("🏆 Xếp hạng CTV", callback_data="RANK_CTV")],
            [InlineKeyboardButton("📋 Danh sách KH tồn", callback_data="START_WIZARD_KH")],
        ]
        await update.message.reply_text(
            header_text() + txt,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons)
        )
        return

    if text == "🏆 Xếp hạng CTV":
        await show_rank_ctv_from_message(update.message)
        return

    if text == "📋 Danh sách KH tồn":
        await start_wizard_kh_from_message(update.message, context)
        return

    if text == "🔍 Tra cứu 1 KH":
        await tra_cuu_1_kh(update, context)
        return

    if context.user_data.get("MODE") == "SEARCH_1":
        await handle_search_1(update, context)
        return
    if any(ch.isdigit() for ch in text):
        await handle_search_1(update, context)
        return

    await update.message.reply_text("❓ Không hiểu lệnh. Bấm menu bên dưới.")

# ================== CALLBACK ROUTER ==================
async def menu_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    # Auto reload data mỗi khi bấm nút
    ensure_fresh_data()

    data = q.data

    if data == "RANK_CTV":
        await show_rank_ctv_from_message(q.message)
        return

    if data == "START_WIZARD_KH":
        await start_wizard_kh_from_message(q.message, context)
        return

    if data.startswith("CTV_DASH|"):
        ctv = data.split("|", 1)[1]
        sub = [x for x in DB if x["ctv"] == ctv]
        txt = build_dashboard(sub)
        await q.edit_message_text(
            header_text() + f"📊 *BÁO CÁO CTV {ctv}*\n\n" + txt,
            parse_mode="Markdown"
        )
        return

    if data.startswith(("WCTV|","WDV|","WXA|","WNO|","WCH|")):
        await wizard_click(update, context)
        return

# ================== START ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ensure_fresh_data()
    context.user_data.clear()
    await update.message.reply_text(
        header_text() + "👉 Chọn chức năng bên dưới",
        reply_markup=main_keyboard(),
        parse_mode="Markdown"
    )

# ================== MAIN ==================
def main():
    global DB
    DB = load_data()

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(menu_click))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("🤖 Bot YCU V2 FULL running...")
    app.run_polling()

if __name__ == "__main__":
    main()
