import asyncio
import random
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from telethon import TelegramClient
from telethon.errors import FloodWaitError, ChatAdminRequiredError
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import UserStatusOnline, UserStatusRecently, User
from colorama import init, Fore, Style
import os
from dotenv import load_dotenv

load_dotenv()


TARGET_CHAT = "https://t.me/freelancer_24"  # Сюда можно вставлять Любую ссылку, с @ или без

PROXY = {
    "scheme": "socks5",  # или "http", если купили HTTP-прокси
    "hostname": "185.233.11.22",  # Сюда пишем IP
    "port": 1080,  # Сюда порт (число без кавычек)
    "username": "my_proxy_login",  # Логин
    "password": "my_proxy_password",  # Пароль
}

KEYWORDS = [""]  # Если оставить пустым "", соберет абсолютно всех

# Переназначаем для Telethon
api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")
proxy = PROXY
 
init(autoreset=True)
ORANGE = "\033[38;2;255;140;0;0m"

async def main():
    # Запускаем сессию с прокси
    async with TelegramClient(
        "telethon_session", api_id, api_hash) as app:

        # --- БЛОК АВТОМАТИЧЕСКОЙ ОБРАБОТКИ ССЫЛКИ ---
        chat_identifier = TARGET_CHAT.strip()

        # 1. Если это приватная инвайт-ссылка
        if "t.me/+" in chat_identifier or "t.me/joinchat/" in chat_identifier:
            print(Fore.YELLOW + "[*] Обнаружена инвайт-ссылка. Пробую зайти в приватный чат...")
            try:
                from telethon.tl.functions.messages import (
                    ImportChatInviteRequest,
                )

                invite_hash = chat_identifier.split("/")[-1].replace("+", "")
                await app(ImportChatInviteRequest(invite_hash))
                print(Fore.GREEN + "[+] Успешный вход в приватный чат!")
            except Exception as e:
                if "USER_ALREADY_PARTICIPANT" in str(e):
                    print(Fore.YELLOW + "[+] Вы уже состоите в этом чате.")
                else:
                    print(Fore.RED + f"[-] Не удалось войти: {e}")

        # 2. Если это обычная публичная веб-ссылка
        elif "t.me/" in chat_identifier:
            chat_identifier = chat_identifier.split("/")[-1]

        # 3. Очищаем от знака @
        chat_identifier = chat_identifier.replace("@", "")

        print(Fore.CYAN + f"Начинаю сбор активных пользователей из чата: {chat_identifier}...")

        # Создание БД excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Users"
        ws.append(["ID", "Username", "Имя", "Фамилия", "Статус", "Премиум", "Bio"])
        
        def Excel_style(wb, ws, filename):
            header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            center_align = Alignment(horizontal="center", vertical="center")
            left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
            zebra_fill = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
            
            thin_border = Border(
                left=Side(style="thin", color="D9D9D9"),
                right=Side(style="thin", color="D9D9D9"),
                top=Side(style="thin", color="D9D9D9"),
                bottom=Side(style="thin", color="D9D9D9")
                )
            
            ws.row_dimensions[1].height = 25
            for cell in ws[1]:
                cell.fint = header_fill
                cell.font = header_font
                cell.aligment = center_align
                
            for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
                for col_idx, cell in enumerate(row, start=1):
                    cell.border = thin_border
                    cell.aligment = center_align if col_idx in (1, 6) else left_align
                    if row_idx % 2 == 0:
                        cell.fill = zebra_fill
                        
            ws.freeze_panes = "A2"
            ws.auto_filter.red = ws.dimensions
            
            for col in ws.columns:
                max_length = 0
                col_letter = col[0].column_letter
                for cell in col:
                    val_len = len(str(cell.value or ""))
                    if val_len > max_length:
                        max_length = val_len
                    
                    ws.column_dimensions[col_letter].width = min(max_length + 4, 25)
                    
            wb.save(filename)
                        

        count = 0
        saved_count = 0
        seen_ids = set()
        parsing = input("Выберите режим(1-участники 2-по сообщениям 3-оба)")
        msg_limit = int(input("Сколько последних сообщений проверить?")) if parsing in ("2", "3") else 0

    try:
        if parsing in ("1", "3"):
            try:
                # Парсим по очищенному идентификатору
                async for user in app.iter_participants(chat_identifier):
                    count += 1

                    if count % 100 == 0:
                        await asyncio.sleep(random.uniform(1.5, 3.0))
                
                    if user.bot or user.deleted:
                        continue
                    
                    if user.id in seen_ids:
                        continue

                    # Проверяем, был ли пользователь в сети недавно (Фильтр активности Telethon)
                    if not isinstance(user.status, (UserStatusOnline, UserStatusRecently)):
                        continue

                    # Определяем текстовый статус для записи в Excel
                    status_text = (
                        Fore.GREEN + "Онлайн" if isinstance(user.status, UserStatusOnline) else Fore.RED + "Был недавно"
                    )
            
                    has_premium = Fore.GREEN + "Да" if user.premium else Fore.RED + "Нет"

                    try:
                        # Делаем запрос через объект "app", а не через "client"
                        full_info = await app(GetFullUserRequest(user.id))
                        bio = (
                            full_info.full_user.about if full_info.full_user.about else ""
                        )
                    except FloodWaitError as e:
                        print(ORANGE + f"\n[!] Лимит флуда. Спим {e.seconds} секунд...")
                        await asyncio.sleep(e.seconds + 2)
                        full_info = await app(GetFullUserRequest(user.id))
                        bio = (
                            full_info.full_user.about if full_info.full_user.about else ""
                        )
                    except Exception:
                        bio = ""

                    # Фильтр по словам
                    bio_lower = bio.lower()
                    if not any(word in bio_lower for word in KEYWORDS):
                        continue

                    # Форматируем юзернейм
                    username = Fore.GREEN + f"@{user.username}" if user.username else Fore.RED + "Нет юзернейма"

                    seen_ids.add(user.id)
                    # Сохраняем все 6 колонок, включая статус
                    ws.append(
                        [
                            user.id,
                            username,
                            user.first_name or "",
                            user.last_name or "",
                            status_text,
                            has_premium,
                            bio,
                        ]
                    )
                    saved_count += 1

                    print(Fore.GREEN + f"[{saved_count}] Добавлен: {username} | {bio} ")
            
                    if saved_count % 5 == 0:
                        # Вырезаем имя для чистого названия файла
                        clean_name = "".join(c for c in chat_identifier if c.isalnum() or c in ('_', '-'))
        
                        # Если имя чата почему-то оказалось пустым, даем стандартное название
                        if not clean_name:
                            clean_name = "telegram_users"
            
                        # Строго принудительно добавляем расширение .xlsx
                        filename = f"parsed_{clean_name}.xlsx"
        
                        # Сохраняем книгу Excel
                        Excel_style(filename)
            except FloodWaitError as e:
                            print(ORANGE + f"Ограничение Telegram... {e}")
                            await asyncio.sleep(e.seconds + 2)  
                        
            except ChatAdminRequiredError:
                print(Fore.RED + "[!] Список участников скрыт, перехожу к парсингу по сообщениям")
                if parsing == "1":
                    parsing = "3"
                    
        if parsing in ("2", "3"):
            async for message in app.iter_messages(chat_identifier, limit=msg_limit):
                count += 1
                if count % 200 == 0:
                    await asyncio.sleep(random.uniform(1.5, 2.0))
                    
                user = message.sender
                if not isinstance(user, User) or user.bot or user.deleted:
                    continue
                
                try:
                    # Делаем запрос через объект "app", а не через "client"
                    full_info = await app(GetFullUserRequest(user.id))
                    bio = (
                    full_info.full_user.about if full_info.full_user.about else "")
                except FloodWaitError as e:
                    print(ORANGE + f"\n[!] Лимит флуда. Спим {e.seconds} секунд...")
                    await asyncio.sleep(e.seconds + 2)
                    full_info = await app(GetFullUserRequest(user.id))
                    bio = (full_info.full_user.about if full_info.full_user.about else "")
                except Exception:
                    bio = ""
                    
                bio_lower = bio.lower()
                if not any(word in bio_lower for word in KEYWORDS):
                    continue
                
                status_text = (Fore.GREEN + "Онлайн" if isinstance(user.status, UserStatusOnline) else Fore.RED + "Был недавно")
                            
                has_premium = Fore.GREEN + "Да" if user.premium else Fore.RED + "Нет"
                
                username = Fore.GREEN + f"@{user.username}" if user.username else Fore.RED + "Нет юзернейма"
                
                if user.id in seen_ids:
                    continue
                
                seen_ids.add(user.id)
                
                ws.append(
                        [
                        user.id,
                        username,
                        user.first_name or "",
                        user.last_name or "",
                        status_text,
                        has_premium,
                        bio,
                    ]
                )
                saved_count += 1
                
                if saved_count % 5 == 0:
                    # Вырезаем имя для чистого названия файла
                    clean_name = "".join(c for c in chat_identifier if c.isalnum() or c in ('_', '-'))
                        
                    # Если имя чата почему-то оказалось пустым, даем стандартное название
                    if not clean_name:
                        clean_name = "telegram_users"
                            
                    # Строго принудительно добавляем расширение .xlsx
                    filename = f"parsed_{clean_name}.xlsx"
                
                Excel_style(filename)
                
    except FloodWaitError as e:
        print(ORANGE + f"Ограничение Telegram... {e}")
        await asyncio.sleep(e.seconds + 2)  
                
            
            
        
    print(Fore.GREEN + f"\n[+] Сбор полностью завершен!")
    print(Fore.GREEN + f"[+] Всего проверено участников: {count}")
    print(Fore.BLUE + f"[+] Данные успешно записаны в файл: {filename}")   

if __name__ == "__main__":
    asyncio.run(main())

