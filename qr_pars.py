import asyncio
from parser1 import api_hash, api_id
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from colorama import init, Fore, Style

init(autoreset=True)
ORANGE = "\033[38;2;255;140;0;0m"


async def main():
    client = TelegramClient('telethon_session', api_id, api_hash)
    await client.connect()
    
    if not await client.is_user_authorized():
        print(Fore.GREEN +"\n Вход по qr-коду")
        print(ORANGE + "Сканируйте QR-код в приложении Telegram для авторизации через пк.")
        
        qr = await client.qr_login()
        print(Fore.BLUE + f"Ссылка для qr-кода: {qr.url}\n")
    
        
        while not await client.is_user_authorized():
            try:
                await qr.wait(timeout=60)
            except asyncio.TimeoutError:
                print(Fore.RED + "Время ожидания вышло")
            except SessionPasswordNeededError:
                print(ORANGE + "Включена 2FA")
                password = input("Введите пароль: ")
                await client.sign_in(password=password)
                break
        
        print(Fore.GREEN + "Авторизация прошла, сессия создана")
    else:
        print(ORANGE + "Вы уже авторизованы")
        
if __name__ == "__main__":
    asyncio.run(main())
    