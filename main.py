import streamlit as st
from telethon.sync import TelegramClient
from telethon.tl.types import InputMessagesFilterEmpty
import pandas as pd
import asyncio

# Настройка страницы
st.set_page_config(page_title="TG Channel Parser", layout="wide")
st.title("📊 Telegram Channel Parser")

# Боковая панель для настроек
st.sidebar.header("Настройки подключения")
api_id = st.sidebar.text_input("API ID", type="password")
api_hash = st.sidebar.text_input("API Hash", type="password")
phone = st.sidebar.text_input("Номер телефона (с +)", placeholder="+7999...")

channel_url = st.text_input("Ссылка на канал (например, https://t.me/username)")
date_range = st.date_input("Выберите диапазон дат", [])

sort_by = st.selectbox("Сортировать по:", ["Реакциям", "Комментариям"])

if st.button("Запустить сбор данных"):
    if not (api_id and api_hash and phone and channel_url and len(date_range) == 2):
        st.error("Заполни все поля и выбери начало и конец периода!")
    else:
        async def parse():
            client = TelegramClient('session', int(api_id), api_hash)
            await client.start(phone=lambda: phone)
            
            # Если нужен код подтверждения, это сложнее для веба, 
            # поэтому для начала протестируем базовый вход.
            
            all_posts = []
            start_date, end_date = date_range
            
            st.info("Начинаю сбор... Это может занять время.")
            
            async for message in client.iter_messages(channel_url):
                post_date = message.date.date()
                if post_date < start_date: break
                if post_date > end_date: continue
                
                # Считаем реакции
                reactions = 0
                if message.reactions:
                    for r in message.reactions.results:
                        reactions += r.count
                
                # Считаем комменты
                comments = message.replies.replies if message.replies else 0
                
                all_posts.append({
                    "Дата": message.date.strftime("%Y-%m-%d %H:%M"),
                    "Текст": (message.text[:100] + '...') if message.text else "Без текста",
                    "Реакции": reactions,
                    "Комментарии": comments,
                    "Ссылка": f"https://t.me/{channel_url.split('/')[-1]}/{message.id}"
                })
            
            await client.disconnect()
            return all_posts

        # Запуск асинхронной функции
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        data = loop.run_until_complete(parse())
        
        df = pd.DataFrame(data)
        if not df.empty:
            column = "Реакции" if sort_by == "Реакциям" else "Комментарии"
            df = df.sort_values(by=column, ascending=False)
            st.success(f"Найдено постов: {len(df)}")
            st.dataframe(df)
            st.download_button("Скачать в Excel (CSV)", df.to_csv(index=False), "data.csv")
        else:
            st.warning("За этот период ничего не найдено.")
