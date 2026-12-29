import asyncio, json, math, os, re, sys, time, html
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (Message, CallbackQuery, KeyboardButton as B, ReplyKeyboardMarkup as KB,
    InlineKeyboardButton as I, InlineKeyboardMarkup as IK, WebAppInfo, LabeledPrice, PreCheckoutQuery)

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("img", exist_ok=True)
CFG = dict(l.strip().split("=", 1) for l in open("config.txt", encoding="utf-8-sig") if "=" in l)
ADMINS = {int(x) for x in re.findall(r"\d+", CFG.get("ADMIN_IDS", ""))}
GROUP = CFG.get("GROUP_ID", "").strip()
RADIUS = float(CFG.get("RADIUS_KM") or 7)
dp, orders, URL = Dispatcher(), {}, ""
PAY = CFG.get("PAY_TOKEN", "").strip()
SUPABASE_URL = CFG.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = CFG.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()

async def sb_request(method, table, payload=None, query=""):
    if not (SUPABASE_URL and SUPABASE_KEY): return None
    headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=minimal"}
    async with __import__("aiohttp").ClientSession() as s:
        async with s.request(method, f"{SUPABASE_URL}/rest/v1/{table}{query}", headers=headers, json=payload, timeout=15) as r:
            body = await r.text()
            if r.status >= 300: raise RuntimeError(f"Supabase {r.status}: {body[:300]}")
            return json.loads(body) if body else True

async def save_phone_order(user_id, order):
    try:
        await sb_request("POST", "hadaya_pending_orders", {"payload_id": str(user_id), "user_id": user_id, "order_data": order}, "?on_conflict=payload_id")
    except Exception as e: print("Supabase pending save error:", e)

async def load_phone_order(user_id):
    try:
        rows = await sb_request("GET", "hadaya_pending_orders", query=f"?payload_id=eq.{user_id}&select=order_data")
        return rows[0]["order_data"] if rows else None
    except Exception as e:
        print("Supabase pending load error:", e); return None

async def delete_phone_order(user_id):
    try: await sb_request("DELETE", "hadaya_pending_orders", query=f"?payload_id=eq.{user_id}")
    except Exception as e: print("Supabase pending delete error:", e)
private = F.chat.type == "private"
admin = F.from_user.id.in_(ADMINS)

def load():
    try: return json.load(open("data.json", encoding="utf-8"))
    except FileNotFoundError: return {"products": [], "branches": [], "next": 1}
def save(d):
    json.dump(d, open("data.json.tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace("data.json.tmp", "data.json")
def kb(*rows): return KB(keyboard=[[b] for b in rows], resize_keyboard=True)
def home(): return kb(B(text="🍽 Buyurtma berish / Заказать", web_app=WebAppInfo(url=f"{URL}/?v={int(time.time())}")))
def km(a, b, c, d):
    x = math.radians(d - b) * math.cos(math.radians((a + c) / 2))
    return 6371 * math.hypot(x, math.radians(c - a))

class Add(StatesGroup): cat = State(); name = State(); price = State(); photo = State()
class Branch(StatesGroup): name = State(); loc = State()

@dp.message(Command("id"))
async def my_id(m: Message):
    await m.answer(f"Sizning ID: {m.from_user.id}\nChat ID: {m.chat.id}")

@dp.message(CommandStart(), private)
async def start(m: Message, state):
    await state.clear()
    await m.answer("Assalomu alaykum! Hadaya Food'ga xush kelibsiz.\nЗдравствуйте! 👇", reply_markup=home())

@dp.message(Command("cancel"), private)
async def cancel(m: Message, state):
    await state.clear()
    await m.answer("Bekor qilindi.", reply_markup=home())

@dp.message(Command("admin"), private, admin)
async def panel(m: Message, state):
    await state.clear()
    rows = [("➕ Taom qo'shish", "add"), ("🗑 Taom o'chirish", "list"), ("📍 Filial qo'shish", "br"), ("❌ Filial o'chirish", "brlist")]
    await m.answer("Admin panel (bekor qilish: /cancel)", reply_markup=IK(inline_keyboard=[[I(text=t, callback_data=c)] for t, c in rows]))

@dp.callback_query(admin)
async def click(c: CallbackQuery, state):
    d, a = load(), c.data
    if a == "add":
        await state.set_state(Add.cat); await c.message.answer("Kategoriya? (masalan: Lavash)")
    elif a == "br":
        await state.set_state(Branch.name); await c.message.answer("Filial nomi va manzili?")
    elif a in ("list", "brlist"):
        items = [(p["name"], f"del:{p['id']}") for p in d["products"]] if a == "list" else [(b["name"], f"bdel:{i}") for i, b in enumerate(d["branches"])]
        if not items: await c.message.answer("Hozircha yo'q.")
        for k in range(0, len(items), 50):
            await c.message.answer("O'chirish uchun bosing:", reply_markup=IK(inline_keyboard=[[I(text=t[:60], callback_data=x)] for t, x in items[k:k+50]]))
    elif a.startswith("del:"):
        d["products"] = [p for p in d["products"] if p["id"] != int(a[4:])]; save(d); await c.message.answer("O'chirildi ✅")
    elif a.startswith("bdel:") and int(a[5:]) < len(d["branches"]):
        d["branches"].pop(int(a[5:])); save(d); await c.message.answer("O'chirildi ✅")
    await c.answer()

@dp.message(Add.cat, F.text, admin)
async def a_cat(m: Message, state):
    await state.update_data(cat=m.text.strip()[:30]); await state.set_state(Add.name); await m.answer("Taom nomi?")
@dp.message(Add.name, F.text, admin)
async def a_name(m: Message, state):
    await state.update_data(name=m.text.strip()[:60]); await state.set_state(Add.price); await m.answer("Narxi? (masalan: 35000)")
@dp.message(Add.price, F.text, admin)
async def a_price(m: Message, state):
    n = re.sub(r"\D", "", m.text)
    if not n or int(n) == 0: return await m.answer("Faqat raqam yozing.")
    await state.update_data(price=int(n)); await state.set_state(Add.photo); await m.answer("Endi rasmini yuboring.")
@dp.message(Add.photo, F.photo, admin)
async def a_photo(m: Message, state, bot: Bot):
    p, d = await state.get_data(), load()
    p["id"], p["img"] = d["next"], f"img/{d['next']}.jpg"
    await bot.download(m.photo[-1], destination=p["img"])
    d["products"].append(p); d["next"] += 1; save(d); await state.clear()
    await m.answer(f"Qo'shildi ✅ {p['name']}\nYana qo'shish: /admin")

@dp.message(Branch.name, F.text, admin)
async def b_name(m: Message, state):
    await state.update_data(name=m.text.strip()[:120]); await state.set_state(Branch.loc)
    await m.answer("Filial lokatsiyasini yuboring (📎 → Location).")
@dp.message(Branch.loc, F.location, admin)
async def b_loc(m: Message, state):
    d = load()
    d["branches"].append({"name": (await state.get_data())["name"], "lat": m.location.latitude, "lon": m.location.longitude})
    save(d); await state.clear(); await m.answer("Filial qo'shildi ✅")

@dp.message(F.web_app_data, private)
async def got(m: Message):
    data = load()
    menu = {p["id"]: p for p in data["products"]}
    try:
        d = json.loads(m.web_app_data.data)
        items = [(menu[int(i)], int(n)) for i, n in d["items"].items()]
        assert items and all(0 < n <= 50 for _, n in items)
        loc = None
        if d["type"] == "delivery":
            loc = (float(d["loc"][0]), float(d["loc"][1]))
            assert any(km(*loc, b["lat"], b["lon"]) <= RADIUS for b in data["branches"])
    except Exception:
        return await m.answer("Buyurtma qabul qilinmadi (menyu yoki manzil). Qayta urinib ko'ring.", reply_markup=home())
    total = sum(p["price"] * n for p, n in items)
    text = "\n".join(f"• {p['name']} × {n}" for p, n in items)
    text += f"\nJami: {total:,} so'm\nTo'lov: {str(d.get('pay'))[:30]}\n{'Yetkazib berish' if loc else 'Olib ketish: ' + str(d.get('branch'))[:120]}\nIzoh: {str(d.get('note'))[:200]}"
    order_data = {"text": text, "loc": loc, "total": total, "card": str(d.get("pay")) == "Karta"}
    orders[m.from_user.id] = (text, loc, total, order_data["card"])
    await save_phone_order(m.from_user.id, order_data)
    await m.answer(text + "\n\nTasdiqlash uchun raqamingizni yuboring:",
                   reply_markup=kb(B(text="📞 Raqamni yuborish", request_contact=True)))

def pending():
    try: return json.load(open("pending.json", encoding="utf-8"))
    except FileNotFoundError: return {}
def keep(p):
    json.dump(p, open("pending.tmp", "w", encoding="utf-8"), ensure_ascii=False)
    os.replace("pending.tmp", "pending.json")

async def notify(bot, head, o):
    sent = 0
    for chat in ([GROUP] if GROUP else ADMINS):
        try:
            await bot.send_message(chat, f"{head}\n{o['name']}\n{o['phone']}\n{o['text']}")
            if o["loc"]: await bot.send_location(chat, *o["loc"])
            sent += 1
        except Exception as e: print("Yuborilmadi:", e)
    return sent

@dp.message(F.contact, private)
async def phone(m: Message, bot: Bot):
    if m.contact.user_id != m.from_user.id:
        return await m.answer("Avval buyurtma bering.", reply_markup=home())
    saved = orders.pop(m.from_user.id, None)
    if not saved:
        saved = await load_phone_order(m.from_user.id)
        if saved: saved = (saved["text"], saved.get("loc"), saved["total"], saved["card"])
    if not saved:
        return await m.answer("Avval buyurtma bering.", reply_markup=home())
    text, loc, total, card = saved
    await delete_phone_order(m.from_user.id)
    o = {"name": m.from_user.full_name, "phone": m.contact.phone_number, "text": text, "loc": loc, "total": total, "user": m.from_user.id}
    if card and PAY:
        key, p = str(time.time_ns()), pending()
        p[key] = o; keep(p)
        await m.answer("To'lovdan keyin buyurtma qabul qilinadi 👇", reply_markup=home())
        return await bot.send_invoice(m.chat.id, title="Hadaya Food", description="Buyurtma to'lovi", payload=key,
            provider_token=PAY, currency="UZS", prices=[LabeledPrice(label="Buyurtma", amount=total * 100)])
    ok = await notify(bot, "🆕 Yangi buyurtma (to'lanmagan)", o)
    await m.answer("✅ Buyurtmangiz qabul qilindi!" if ok else "Xatolik. Iltimos, qo'ng'iroq qiling.", reply_markup=home())

@dp.pre_checkout_query()
async def checkout(q: PreCheckoutQuery):
    o = pending().get(q.invoice_payload)
    ok = bool(o) and o["user"] == q.from_user.id and q.total_amount == o["total"] * 100
    await q.answer(ok=ok, error_message=None if ok else "Buyurtma eskirgan, qaytadan bering.")

@dp.message(F.successful_payment)
async def paid(m: Message, bot: Bot):
    p, pay = pending(), m.successful_payment
    o = p.pop(pay.invoice_payload, None)
    if not o: return
    keep(p)
    await notify(bot, f"💳 TO'LANDI: {pay.total_amount // 100:,} so'm ({pay.provider_payment_charge_id})", o)
    await m.answer("✅ To'lov qabul qilindi, buyurtmangiz tayyorlanmoqda!", reply_markup=home())

async def index(r): return web.FileResponse("index.html")
async def menu_api(r): return web.json_response({**load(), "radius": RADIUS, "phone": CFG.get("PHONE", "")}, headers={"Cache-Control": "no-store"})

async def tunnel():
    exe = "./cloudflared.exe" if os.name == "nt" else "cloudflared"
    p = await asyncio.create_subprocess_exec(exe, "tunnel", "--url", "http://localhost:8080", stderr=asyncio.subprocess.PIPE)
    while line := await p.stderr.readline():
        found = re.search(r"https://\\w+(-\\w+)+\\.trycloudflare\\.com", line.decode(errors="ignore"))
        if found: return p, found[0]
    sys.exit("Tunnel ochilmadi. Internetni tekshiring.")

async def drain(p):
    while await p.stderr.readline(): pass

async def main():
    global URL
    app = web.Application()
    app.router.add_get("/", index); app.router.add_get("/menu", menu_api); app.router.add_static("/img", "img")
    runner = web.AppRunner(app); await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 8080).start()
    bot = Bot(CFG["BOT_TOKEN"].strip())
    URL = CFG.get("PUBLIC_URL", "").strip().rstrip("/")
    p = None
    if not URL:
        p, URL = await tunnel()
        task = asyncio.create_task(drain(p))
    print("BOT ISHLADI:", URL)
    try: await dp.start_polling(bot)
    finally:
        if p: p.terminate()

asyncio.run(main())