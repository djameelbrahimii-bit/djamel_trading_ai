import os
import requests
import pandas as pd
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("TWELVE_DATA_API_KEY")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Bienvenue sur Djamel Trading AI !\n"
        "EUR/USD - 1 minute\n"
        "Utilise /signal pour analyser le marché."
    )

async def signal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📊 Analyse EUR/USD en cours...")

    try:
        url = "https://api.twelvedata.com/time_series"
        params = {
            "symbol": "EUR/USD",
            "interval": "1min",
            "outputsize": 100,
            "apikey": API_KEY
        }

        response = requests.get(url, params=params, timeout=20)
        data = response.json()

        if "values" not in data:
            await update.message.reply_text(
                "Données indisponibles. Réessaie plus tard."
            )
            return

        df = pd.DataFrame(data["values"])
        df["close"] = pd.to_numeric(df["close"])
        df = df.iloc[::-1].reset_index(drop=True)

        close = df["close"]

        ema9 = close.ewm(span=9, adjust=False).mean()
        ema21 = close.ewm(span=21, adjust=False).mean()

        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        rs = gain.ewm(alpha=1/14, adjust=False).mean() / (
            loss.ewm(alpha=1/14, adjust=False).mean()
        )
        rsi = 100 - (100 / (1 + rs))

        macd = (
            close.ewm(span=12, adjust=False).mean()
            - close.ewm(span=26, adjust=False).mean()
        )
        signal_line = macd.ewm(span=9, adjust=False).mean()

        if (
            ema9.iloc[-2] > ema21.iloc[-2]
            and rsi.iloc[-2] > 50
            and macd.iloc[-2] > signal_line.iloc[-2]
        ):
            result = "🟢 BUY"

        elif (
            ema9.iloc[-2] < ema21.iloc[-2]
            and rsi.iloc[-2] < 50
            and macd.iloc[-2] < signal_line.iloc[-2]
        ):
            result = "🔴 SELL"

        else:
            result = "⏸️ PAS DE SIGNAL"

        message = (
            "🤖 DJAMEL TRADING AI\n\n"
            "💱 EUR/USD\n"
            "⏱️ Bougies : 1 minute\n\n"
            f"📊 Signal : {result}\n"
            f"RSI : {rsi.iloc[-2]:.2f}\n"
            f"EMA 9 : {ema9.iloc[-2]:.5f}\n"
            f"EMA 21 : {ema21.iloc[-2]:.5f}\n\n"
            "⚠️ Signal indicatif, non garanti."
        )

        await update.message.reply_text(message)

    except Exception:
        await update.message.reply_text(
            "Erreur d'analyse. Réessaie plus tard."
        )

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("signal", signal))

app.run_polling()
