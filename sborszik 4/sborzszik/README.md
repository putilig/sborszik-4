# Enhanced IMAP Email Downloader

Комплексный клиент для скачивания писем через IMAP с расширенным функционалом.

## Основные возможности

### 🔥 Новые функции
- **Выбор диапазона писем**: Скачивайте письма по номерам (от n до n+)
- **Улучшенная фильтрация по датам**: Укажите количество дней от начала и до конца
- **Dropdown выбора папок**: Мульти-выбор папок с динамическим списком
- **Улучшенный экспорт**: Текстовый формат с разделением 3 пустыми строками
- **Поддержка файлов и папок**: Загружайте как отдельные файлы, так и папки с аккаунтами
- **80+ провайдеров**: Расширенная конфигурация почтовых сервисов

### 📧 Поддерживаемые провайдеры

**Приоритетные провайдеры:**
- online.de (imap.online.de)
- yandex.ru (imap.yandex.com)
- yandex.com, yandex.by, yandex.kz, yandex.ua

**Популярные международные:**
- Gmail, Outlook, Yahoo, Mail.ru
- GMX, Web.de, AOL, Zoho, Fastmail
- iCloud, Mail.com, ProtonMail

**Региональные провайдеры:**
- Китайские (163.com, 126.com, qq.com)
- Российские/Украинские (rambler.ru, ukr.net)
- Европейские (orange.fr, libero.it, poste.it)
- Бизнес провайдеры (office365.com, exchange.microsoft.com)

## Использование

### 1. Подготовка файла с аккаунтами
Создайте текстовый файл в формате:
```
email1@domain.com:password1
email2@domain.com:password2:custom.imap.server
email3@domain.com:password3
```

### 2. Запуск приложения
```bash
python "cborpisem 3/email_downloader.py"
```

### 3. Настройка параметров

#### Фильтрация по датам:
- **От начала**: Сколько дней назад начать (0 = сегодня)
- **До конца**: Сколько дней назад закончить (30 = месяц назад)

#### Фильтрация по номерам писем:
- **От письма №**: Начальный номер письма
- **До письма №**: Конечный номер письма

#### Выбор папок:
- INBOX (Входящие)
- Sent (Отправленные)
- Drafts (Черновики)
- Trash (Корзина)
- Spam (Спам)
- Archive (Архив)
- И другие доступные папки

### 4. Результаты

Программа создаст папку `results` с файлами для каждого аккаунта:
- `emails_YYYYMMDD_HHMMSS.txt` - Основной файл в текстовом формате
- `emails_YYYYMMDD_HHMMSS.json` - Дополнительный файл в JSON формате

## Формат экспорта

### Текстовый формат (основной):
```
=== EMAIL #1 ===
Account: user@domain.com
UID: 123
Folder: INBOX
Date: 2024-01-15 14:30:00
Message-ID: <message@domain.com>
From: sender@domain.com
To: user@domain.com
Subject: Тема письма
MD5 Body Text: d41d8cd98f00b204e9800998ecf8427e
MD5 Body HTML: d41d8cd98f00b204e9800998ecf8427e
MD5 RFC822: d41d8cd98f00b204e9800998ecf8427e

--- HEADERS ---
Received: from mail.domain.com
Content-Type: text/plain; charset=UTF-8
...

--- BODY TEXT ---
Текст письма...

--- BODY HTML ---
<html>...</html>

--- DECODED CONTENT ---
Encoding: Base64
Data: Декодированные данные...

--- MIME PARTS ---
Part 1:
  Content-Type: text/plain
  Raw Bytes Length: 1024
  ...

--- RAW RFC822 BASE64 ---
From: user@domain.com
...




=== EMAIL #2 ===
...
```

### JSON формат (дополнительный):
```json
{
  "account": "user@domain.com",
  "total_emails": 10,
  "download_timestamp": "20240115_143000",
  "emails": [
    {
      "uid": "123",
      "folder": "INBOX",
      "subject": "Тема письма",
      "from": "sender@domain.com",
      "to": "user@domain.com",
      "date": "2024-01-15 14:30:00",
      "message_id": "<message@domain.com>",
      "body_text": "Текст письма...",
      "body_html": "<html>...</html>",
      "md5_body_text": "d41d8cd98f00b204e9800998ecf8427e",
      "md5_body_html": "d41d8cd98f00b204e9800998ecf8427e",
      "all_headers": {...},
      "decoded_content": [...],
      "mime_parts": [...],
      "raw_rfc822_base64": "...",
      "md5_rfc822": "d41d8cd98f00b204e9800998ecf8427e"
    }
  ]
}
```

## Системные требования

- Python 3.7+
- Библиотеки (устанавливаются автоматически):
  - tkinter (входит в состав Python)
  - imaplib (входит в состав Python)
  - email (входит в состав Python)
  - chardet
  - base58

## Безопасность

- Все пароли хранятся только в оперативной памяти
- Поддержка SSL/TLS соединений
- Работа только с доступными для чтения папками
- Логирование ошибок без конфиденциальных данных

## Особенности

- **Многопоточность**: До 10 потоков для ускорения загрузки
- **Автоопределение провайдера**: Более 80 преднастроенных провайдеров
- **Декодирование контента**: Base64, Base58, URL, Hex, ROT13 и др.
- **Анализ MIME частей**: Полная информация о всех частях письма
- **Гибкий экспорт**: Текстовый и JSON форматы
- **Интуитивный интерфейс**: Современный GUI с ttk виджетами

## Лицензия

MIT License

## Поддержка

При возникновении проблем:
1. Проверьте правильность данных аккаунта
2. Убедитесь, что IMAP включен в настройках почты
3. Проверьте доступность провайдера из вашей сети

---

**Версия**: 2.0 Enhanced  
**Последнее обновление**: 2024  
**Автор**: Enhanced Email Client