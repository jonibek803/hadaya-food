# Hadaya Food

Telegram orqali taom buyurtma qilish boti va Telegram Web App.

## Fayllar
- `bot.py` — Telegram bot va buyurtmalar.
- `index.html` — mijozlar menyusi, savat va xarita.
- `requirements.txt` — Python kutubxonalari.
- `config.example.txt` — sozlamalar namunasi. Haqiqiy tokenni GitHub'ga joylamang.
- `install.sh` — Ubuntu serverga o'rnatish skripti.

## Sozlamalar
Serverda `config.example.txt` nusxasini `config.txt` deb yarating va qiymatlarni to'ldiring:
- `BOT_TOKEN` — BotFather tokeni.
- `ADMIN_IDS` — admin Telegram ID raqami.
- `GROUP_ID` — buyurtmalar tushadigan guruh ID; bo'sh qolsa, xabar adminlarga boradi.
- `RADIUS_KM` — yetkazib berish radiusi.
- `PAY_TOKEN` — Telegram Payments provayder tokeni (karta to'lovi uchun).
- `PHONE` — mijozlarga ko'rsatiladigan telefon.
- `PUBLIC_URL` — server domeni; bo'sh bo'lsa, bot cloudflared tunnel ochishga urinadi.

## Ubuntu server
Loyihani `/opt/hadaya` ichiga joylang. `config.txt` yarating va to'ldiring, keyin `sudo bash install.sh` bajaring. Skript Ubuntu 24.04 uchun yozilgan.

**Xavfsizlik:** haqiqiy token, admin ID va `config.txt` faylini repozitoriyga joylamang. Serverda JSON ma'lumotlar doimiy diskda saqlanishi kerak.
