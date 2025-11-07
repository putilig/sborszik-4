#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import threading
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue
import imaplib
import email
from email import policy
from email.header import decode_header
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta
import hashlib
import base64
import base58
import urllib.parse
import codecs
import json
import re
import quopri
import binascii
from pathlib import Path
import chardet
import glob

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)
LOG_PATH = os.path.join(RESULTS_DIR, 'email_downloader.log')

def log_to_file(message):
    try:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass

def _infer_imap_host(login: str) -> str:
    try:
        dom = (login.split('@', 1)[1] or '').lower() if '@' in login else ''
    except Exception:
        dom = ''
    
    # Expanded provider configurations with 30+ providers
    mapping = {
        # Priority providers (online.de and yandex.ru as requested)
        'online.de': 'imap.online.de',
        'yandex.ru': 'imap.yandex.com',
        'yandex.com': 'imap.yandex.com',
        'yandex.by': 'imap.yandex.com',
        'yandex.kz': 'imap.yandex.com',
        'yandex.ua': 'imap.yandex.com',
        'ya.ru': 'imap.yandex.com',
        
        # Google
        'gmail.com': 'imap.gmail.com',
        'googlemail.com': 'imap.gmail.com',
        
        # Microsoft
        'outlook.com': 'outlook.office365.com',
        'hotmail.com': 'outlook.office365.com',
        'live.com': 'outlook.office365.com',
        'office365.com': 'outlook.office365.com',
        'msn.com': 'outlook.office365.com',
        
        # Yahoo
        'yahoo.com': 'imap.mail.yahoo.com',
        'yahoo.co.uk': 'imap.mail.yahoo.com',
        'yahoo.de': 'imap.mail.yahoo.com',
        'yahoo.fr': 'imap.mail.yahoo.com',
        'yahoo.it': 'imap.mail.yahoo.com',
        'yahoo.es': 'imap.mail.yahoo.com',
        
        # Mail.ru
        'mail.ru': 'imap.mail.ru',
        'inbox.ru': 'imap.mail.ru',
        'bk.ru': 'imap.mail.ru',
        'list.ru': 'imap.mail.ru',
        
        # German providers
        'web.de': 'imap.web.de',
        'gmx.com': 'imap.gmx.com',
        'gmx.de': 'imap.gmx.de',
        'gmx.net': 'imap.gmx.net',
        'gmx.at': 'imap.gmx.at',
        'gmx.ch': 'imap.gmx.ch',
        't-online.de': 'imap.t-online.de',
        't-online.com': 'imap.t-online.de',
        'freenet.de': 'mx.freenet.de',
        '1und1.de': 'imap.1und1.de',
        '1and1.com': 'imap.1and1.com',
        
        # International providers
        'aol.com': 'imap.aol.com',
        'zoho.com': 'imap.zoho.com',
        'zoho.eu': 'imap.zoho.eu',
        'zoho.in': 'imap.zoho.in',
        'fastmail.com': 'imap.fastmail.com',
        'fastmail.fm': 'imap.fastmail.com',
        'fastmail.cn': 'imap.fastmail.com',
        'icloud.com': 'imap.mail.me.com',
        'me.com': 'imap.mail.me.com',
        'mac.com': 'imap.mail.me.com',
        'mail.com': 'imap.mail.com',
        
        # Chinese providers
        '163.com': 'imap.163.com',
        '126.com': 'imap.126.com',
        'qq.com': 'imap.qq.com',
        'foxmail.com': 'imap.qq.com',
        'vip.qq.com': 'imap.qq.com',
        'sina.com': 'imap.sina.com',
        'sina.cn': 'imap.sina.com',
        'sohu.com': 'imap.sohu.com',
        'sohu.cn': 'imap.sohu.com',
        'aliyun.com': 'imap.aliyun.com',
        'yeah.net': 'imap.yeah.net',
        
        # Russian/Ukrainian providers
        'rambler.ru': 'imap.rambler.ru',
        'rambler.ua': 'imap.rambler.ru',
        'ukr.net': 'imap.ukr.net',
        'i.ua': 'imap.i.ua',
        'meta.ua': 'imap.meta.ua',
        'bigmir.net': 'imap.bigmir.net',
        'km.ua': 'imap.km.ua',
        'yandex.ua': 'imap.yandex.ua',
        
        # Other European providers
        'orange.fr': 'imap.orange.fr',
        'wanadoo.fr': 'imap.orange.fr',
        'sfr.fr': 'imap.sfr.fr',
        'neuf.fr': 'imap.sfr.fr',
        'club-internet.fr': 'imap.sfr.fr',
        'voila.fr': 'imap.voila.fr',
        'libero.it': 'imap.libero.it',
        'inwind.it': 'imap.libero.it',
        'blu.it': 'imap.libero.it',
        'iol.it': 'imap.libero.it',
        'tin.it': 'imap.tin.it',
        'alice.it': 'imap.alice.it',
        'virgilio.it': 'imap.virgilio.it',
        'poste.it': 'imap.poste.it',
        'tele2.it': 'imap.tele2.it',
        
        # Business providers
        'exchange.microsoft.com': 'outlook.office365.com',
        'outlook.office365.com': 'outlook.office365.com',
        'smtp.office365.com': 'outlook.office365.com',
        
        # Encrypted/Secure providers
        'proton.me': '127.0.0.1',
        'protonmail.com': '127.0.0.1',
        'protonmail.ch': '127.0.0.1',
        'tutanota.com': '127.0.0.1',
        'tutanota.de': '127.0.0.1',
        'tutanota.io': '127.0.0.1',
        'tutanota.org': '127.0.0.1',
        
        # Other popular providers
        'hushmail.com': 'imap.hushmail.com',
        'hush.ai': 'imap.hushmail.com',
        'hush.com': 'imap.hushmail.com',
        'runbox.com': 'mail.runbox.com',
        'gandi.net': 'mail.gandi.net',
        'lavabit.com': 'imap.lavabit.com',
        'countermail.com': 'imap.countermail.com',
        'startmail.com': 'imap.startmail.com',
        'vfemail.net': 'imap.vfemail.net',
        'mailfence.com': 'imap.mailfence.com',
        'kolabnow.com': 'imap.kolabnow.com',
        'posteo.de': 'posteo.de',
        'mailbox.org': 'imap.mailbox.org',
        'systeme-mail.de': 'imap.systeme-mail.de',
    }
    
    return mapping.get(dom, f"imap.{dom}" if dom else 'imap.gmail.com')

def decode_mime_header(header):
    if not header:
        return ""
    decoded_parts = decode_header(header)
    parts = []
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            try:
                parts.append(part.decode(encoding or 'utf-8', errors='replace'))
            except Exception:
                parts.append(part.decode('latin-1', errors='replace'))
        else:
            parts.append(part)
    return ''.join(parts).strip()

def decode_all_formats(text):
    decoded_variants = []
    
    try:
        base64_decoded = base64.b64decode(text).decode('utf-8', errors='ignore')
        if base64_decoded and base64_decoded != text and base64_decoded.isprintable():
            decoded_variants.append(('Base64', base64_decoded))
    except Exception:
        pass
    
    try:
        base58_decoded = base58.b58decode(text).decode('utf-8', errors='ignore')
        if base58_decoded and base58_decoded != text and len(base58_decoded) > 3 and base58_decoded.isprintable():
            decoded_variants.append(('Base58', base58_decoded))
    except Exception:
        pass
    
    try:
        base32_decoded = base64.b32decode(text, casefold=True).decode('utf-8', errors='ignore')
        if base32_decoded and base32_decoded != text and base32_decoded.isprintable():
            decoded_variants.append(('Base32', base32_decoded))
    except Exception:
        pass
    
    try:
        ascii85_decoded = base64.a85decode(text).decode('utf-8', errors='ignore')
        if ascii85_decoded and ascii85_decoded != text and ascii85_decoded.isprintable():
            decoded_variants.append(('ASCII85', ascii85_decoded))
    except Exception:
        pass
    
    try:
        base85_decoded = base64.b85decode(text).decode('utf-8', errors='ignore')
        if base85_decoded and base85_decoded != text and base85_decoded.isprintable():
            decoded_variants.append(('Base85', base85_decoded))
    except Exception:
        pass
    
    try:
        url_decoded = urllib.parse.unquote(text)
        if url_decoded and url_decoded != text:
            decoded_variants.append(('URL', url_decoded))
    except Exception:
        pass
    
    try:
        hex_decoded = bytes.fromhex(text.replace(' ', '')).decode('utf-8', errors='ignore')
        if hex_decoded and hex_decoded != text and hex_decoded.isprintable():
            decoded_variants.append(('Hex', hex_decoded))
    except Exception:
        pass
    
    try:
        rot13_decoded = codecs.decode(text, 'rot_13')
        if rot13_decoded and rot13_decoded != text:
            decoded_variants.append(('ROT13', rot13_decoded))
    except Exception:
        pass
    
    try:
        if all(c in '01 \n\r\t' for c in text):
            binary_text = text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\t', '')
            if len(binary_text) % 8 == 0:
                binary_decoded = ''.join(chr(int(binary_text[i:i+8], 2)) for i in range(0, len(binary_text), 8))
                if binary_decoded and binary_decoded.isprintable():
                    decoded_variants.append(('Binary', binary_decoded))
    except Exception:
        pass
    
    try:
        qp_decoded = quopri.decodestring(text.encode()).decode('utf-8', errors='ignore')
        if qp_decoded and qp_decoded != text and qp_decoded.isprintable():
            decoded_variants.append(('Quoted-Printable', qp_decoded))
    except Exception:
        pass
    
    try:
        uu_decoded = binascii.a2b_uu(text).decode('utf-8', errors='ignore')
        if uu_decoded and uu_decoded != text and uu_decoded.isprintable():
            decoded_variants.append(('UUencode', uu_decoded))
    except Exception:
        pass
    
    if len(text) == 32 and all(c in '0123456789abcdefABCDEF' for c in text):
        decoded_variants.append(('MD5_HASH_DETECTED', text))
    
    return decoded_variants

def get_email_body(msg):
    body_text = ''
    body_html = ''
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            cdisp = str(part.get('Content-Disposition'))
            if 'attachment' in (cdisp or '').lower():
                continue
            try:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or 'utf-8'
                    decoded = payload.decode(charset, errors='replace')
                    if ctype == 'text/plain':
                        body_text += decoded
                    elif ctype == 'text/html':
                        body_html += decoded
            except Exception:
                continue
    else:
        try:
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or 'utf-8'
                decoded = payload.decode(charset, errors='replace')
                content_type = msg.get_content_type()
                if content_type == 'text/html':
                    body_html = decoded
                    import re
                    from html import unescape
                    text_content = re.sub(r'<\s*br\s*/?\s*>', '\n', decoded, flags=re.IGNORECASE)
                    text_content = re.sub(r'<[^>]+>', ' ', text_content)
                    text_content = unescape(text_content)
                    text_content = re.sub(r'\s+', ' ', text_content).strip()
                    body_text = text_content
                else:
                    body_text = decoded
        except Exception:
            pass
    return body_text, body_html

def extract_all_headers(msg):
    headers = {}
    for key in msg.keys():
        headers[key] = decode_mime_header(msg.get(key))
    return headers

def try_decode_bytes(raw_bytes, declared_charset=None):
    if not raw_bytes:
        return ""
    if declared_charset:
        try:
            return raw_bytes.decode(declared_charset, errors='replace')
        except Exception:
            pass
    det = chardet.detect(raw_bytes)
    enc = det.get("encoding") or "utf-8"
    try:
        return raw_bytes.decode(enc, errors='replace')
    except Exception:
        return raw_bytes.decode('utf-8', errors='replace')

def process_mime_part(part, part_index):
    info = {}
    ctype = part.get_content_type()
    info["content_type"] = ctype
    fname = part.get_filename()
    if fname:
        info["filename"] = decode_mime_header(fname)
    cte = part.get("Content-Transfer-Encoding", "")
    info["content_transfer_encoding"] = cte
    
    try:
        payload_bytes = part.get_payload(decode=True)
    except Exception:
        raw_payload = part.get_payload()
        if isinstance(raw_payload, str):
            payload_bytes = raw_payload.encode("utf-8", errors="replace")
        else:
            payload_bytes = b""
    
    if not payload_bytes:
        payload_bytes = b""
    
    info["raw_bytes_len"] = len(payload_bytes)
    info["raw_bytes_base64"] = base64.b64encode(payload_bytes).decode('ascii')
    info["raw_bytes_sha1"] = hashlib.sha1(payload_bytes).hexdigest()
    
    declared_charset = None
    try:
        declared_charset = part.get_content_charset()
    except Exception:
        pass
    
    decoded = try_decode_bytes(payload_bytes, declared_charset)
    attempts = {}
    attempts["decoded_guess"] = decoded[:1000] if len(decoded) > 1000 else decoded
    
    try:
        import html as html_module
        unescaped = html_module.unescape(decoded)
        if unescaped != decoded:
            attempts["html_unescaped"] = unescaped[:1000] if len(unescaped) > 1000 else unescaped
    except Exception:
        pass
    
    info["decoding_attempts"] = attempts
    
    if fname:
        info["is_attachment"] = True
        info["attachment_base64"] = base64.b64encode(payload_bytes).decode('ascii')
    
    return info

def save_emails_to_text_file(account_email, all_emails_data):
    safe_account = re.sub(r'[<>:"/\\|?*]', '_', account_email)
    account_folder = os.path.join(RESULTS_DIR, safe_account)
    os.makedirs(account_folder, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    txt_filename = f"emails_{timestamp}.txt"
    txt_filepath = os.path.join(account_folder, txt_filename)
    
    with open(txt_filepath, 'w', encoding='utf-8') as f:
        for i, email_data in enumerate(all_emails_data):
            if i > 0:
                f.write("\n\n\n")  # Three blank lines between messages
            
            f.write(f"=== EMAIL #{i+1} ===\n")
            f.write(f"Account: {account_email}\n")
            f.write(f"UID: {email_data.get('uid', 'N/A')}\n")
            f.write(f"Folder: {email_data.get('folder', 'N/A')}\n")
            f.write(f"Date: {email_data.get('date', 'N/A')}\n")
            f.write(f"Message-ID: {email_data.get('message_id', 'N/A')}\n")
            f.write(f"From: {email_data.get('from', 'N/A')}\n")
            f.write(f"To: {email_data.get('to', 'N/A')}\n")
            f.write(f"Subject: {email_data.get('subject', 'N/A')}\n")
            f.write(f"MD5 Body Text: {email_data.get('md5_body_text', 'N/A')}\n")
            f.write(f"MD5 Body HTML: {email_data.get('md5_body_html', 'N/A')}\n")
            f.write(f"MD5 RFC822: {email_data.get('md5_rfc822', 'N/A')}\n")
            
            f.write("\n--- HEADERS ---\n")
            headers = email_data.get('all_headers', {})
            for key, value in headers.items():
                f.write(f"{key}: {value}\n")
            
            f.write("\n--- BODY TEXT ---\n")
            f.write(email_data.get('body_text', ''))
            
            f.write("\n--- BODY HTML ---\n")
            f.write(email_data.get('body_html', ''))
            
            f.write("\n--- DECODED CONTENT ---\n")
            decoded_content = email_data.get('decoded_content', [])
            for enc_data in decoded_content:
                f.write(f"Encoding: {enc_data.get('encoding', 'N/A')}\n")
                f.write(f"Data: {enc_data.get('data', '')}\n\n")
            
            f.write("\n--- MIME PARTS ---\n")
            mime_parts = email_data.get('mime_parts', [])
            for j, part in enumerate(mime_parts):
                f.write(f"Part {j+1}:\n")
                f.write(f"  Content-Type: {part.get('content_type', 'N/A')}\n")
                f.write(f"  Filename: {part.get('filename', 'N/A')}\n")
                f.write(f"  Content-Transfer-Encoding: {part.get('content_transfer_encoding', 'N/A')}\n")
                f.write(f"  Raw Bytes Length: {part.get('raw_bytes_len', 0)}\n")
                f.write(f"  Raw Bytes SHA1: {part.get('raw_bytes_sha1', 'N/A')}\n")
                
                attempts = part.get('decoding_attempts', {})
                for attempt_key, attempt_value in attempts.items():
                    f.write(f"  {attempt_key}: {attempt_value}\n")
                
                if part.get('is_attachment'):
                    f.write(f"  Attachment Base64: {part.get('attachment_base64', '')}\n")
            
            f.write("\n--- RAW RFC822 BASE64 ---\n")
            f.write(email_data.get('raw_rfc822_base64', ''))
            f.write("\n")
    
    log_to_file(f"Сохранено {len(all_emails_data)} писем в текстовый файл: {txt_filepath}")
    return txt_filepath

def get_folder_list(mail):
    folders = []
    try:
        status, folder_data = mail.list()
        if status == 'OK':
            for folder in folder_data:
                if isinstance(folder, bytes):
                    folder = folder.decode('utf-8')
                # Extract folder name from IMAP LIST response
                if '"' in folder:
                    folder_name = folder.split('"')[-2]
                else:
                    parts = folder.split()
                    folder_name = parts[-1] if parts else folder
                
                if folder_name and not folder_name.startswith('/'):
                    folders.append(folder_name)
    except Exception as e:
        log_to_file(f"Ошибка получения списка папок: {e}")
    
    return folders

class EmailDownloader:
    def __init__(self, ui_logger=None, ui_stats_upd=None, ui_progress=None):
        self.ui_logger = ui_logger
        self.ui_stats_upd = ui_stats_upd
        self.ui_progress = ui_progress
        self.is_running = False
        self.imap_lock = threading.Lock()
        self.metrics = {
            'accounts_total': 0,
            'accounts_processed': 0,
            'emails_downloaded': 0,
            'good': 0,
            'bad': 0,
            'invalid': 0
        }
    
    def _log(self, message, color='black'):
        if self.ui_logger:
            self.ui_logger(message, color)
        log_to_file(message)
    
    def stop(self):
        self.is_running = False
    
    def _process_single_email(self, mail, uid, folder, login):
        try:
            with self.imap_lock:
                status, msg_data = mail.fetch(uid, '(RFC822)')
            if status != 'OK' or not msg_data or not msg_data[0]:
                return None
            
            raw_email = msg_data[0][1]
            if not isinstance(raw_email, bytes):
                return None
            
            msg = email.message_from_bytes(raw_email)
            
            subject = decode_mime_header(msg.get('Subject'))
            from_ = decode_mime_header(msg.get('From'))
            to_ = decode_mime_header(msg.get('To'))
            date_str = msg.get('Date')
            message_id = msg.get('Message-ID')
            
            date_fmt = 'Неизвестно'
            if date_str:
                try:
                    date_dt = parsedate_to_datetime(date_str)
                    date_fmt = date_dt.strftime('%Y-%m-%d %H:%M:%S')
                except Exception:
                    pass
            
            body_text, body_html = get_email_body(msg)
            all_headers = extract_all_headers(msg)
            
            md5_body_text = hashlib.md5(body_text.encode()).hexdigest() if body_text else ''
            md5_body_html = hashlib.md5(body_html.encode()).hexdigest() if body_html else ''
            
            decoded_content = []
            combined_text = f"{subject}\n{body_text}\n{body_html}"
            for line in combined_text.split('\n'):
                if len(line.strip()) > 20:
                    decoded = decode_all_formats(line.strip())
                    if decoded:
                        decoded_content.extend(decoded)
            
            mime_parts_info = []
            part_index = 1
            if msg.is_multipart():
                for part in msg.walk():
                    if part.is_multipart():
                        continue
                    pi = process_mime_part(part, part_index)
                    mime_parts_info.append(pi)
                    part_index += 1
            else:
                pi = process_mime_part(msg, part_index)
                mime_parts_info.append(pi)
            
            email_data = {
                'uid': uid.decode() if isinstance(uid, bytes) else str(uid),
                'folder': folder,
                'subject': subject,
                'from': from_,
                'to': to_,
                'date': date_fmt,
                'message_id': message_id,
                'body_text': body_text,
                'body_html': body_html,
                'md5_body_text': md5_body_text,
                'md5_body_html': md5_body_html,
                'all_headers': all_headers,
                'decoded_content': [{'encoding': enc, 'data': data} for enc, data in decoded_content],
                'mime_parts': mime_parts_info,
                'raw_rfc822_base64': base64.b64encode(raw_email).decode('ascii'),
                'md5_rfc822': hashlib.md5(raw_email).hexdigest()
            }
            
            return email_data
        except Exception as e:
            log_to_file(f"Ошибка обработки письма UID {uid}: {e}")
            return None
    
    def download_emails(self, accounts, filter_type='date', days_from=0, days_to=30, 
                       message_from=1, message_to=100, folders=None, num_threads=1):
        self.is_running = True
        self.metrics['accounts_total'] = len(accounts)
        
        log_to_file(f"===== НАЧАЛО СКАЧИВАНИЯ ПИСЕМ =====")
        log_to_file(f"Всего аккаунтов: {len(accounts)}")
        log_to_file(f"Тип фильтра: {filter_type}")
        
        if filter_type == 'date':
            log_to_file(f"Диапазон: от {days_from} до {days_to} дней назад")
        else:
            log_to_file(f"Диапазон писем: от {message_from} до {message_to}")
        
        self._log(f"Начинаем скачивание из {len(accounts)} аккаунтов...")
        
        if self.ui_stats_upd:
            self.ui_stats_upd(self.metrics)
        
        for account in accounts:
            if not self.is_running:
                log_to_file("Скачивание остановлено пользователем")
                break
            
            login = account.get('login', '')
            password = account.get('password', '')
            host = account.get('host') or _infer_imap_host(login)
            
            log_to_file(f"----- Аккаунт: {login} @ {host} -----")
            self._log(f"Подключение к {login} @ {host}...")
            
            try:
                mail = imaplib.IMAP4_SSL(host, timeout=30)
                mail.login(login, password)
                log_to_file(f"Успешное подключение к {login}")
                
                # Get available folders if not specified
                if not folders:
                    all_folders = get_folder_list(mail)
                    target_folders = all_folders if all_folders else ['INBOX']
                else:
                    target_folders = [f.strip() for f in (folders or ['INBOX']) if f.strip()]
                
                if not target_folders:
                    target_folders = ['INBOX']
                
                all_emails = []
                
                for folder in target_folders:
                    if not self.is_running:
                        break
                    
                    log_to_file(f"  Обработка папки: {folder}")
                    self._log(f"  Папка: {folder}")
                    
                    try:
                        status, _ = mail.select(folder, readonly=True)
                        if status != 'OK':
                            self._log(f"  Не удалось выбрать папку: {folder}", 'red')
                            continue
                        
                        if filter_type == 'date':
                            date_from = (datetime.now() - timedelta(days=days_to)).strftime("%d-%b-%Y")
                            date_to = (datetime.now() - timedelta(days=days_from)).strftime("%d-%b-%Y")
                            search_criteria = f'(SINCE {date_from} BEFORE {date_to})'
                        else:  # message range
                            search_criteria = f'ALL'
                        
                        status, data = mail.search(None, search_criteria)
                        if status != 'OK' or not data or not data[0]:
                            log_to_file(f"  Нет писем в указанном диапазоне")
                            continue
                        
                        uids = data[0].split()
                        
                        # Apply message range filter if specified
                        if filter_type == 'message_range':
                            start_idx = max(0, message_from - 1)
                            end_idx = min(len(uids), message_to)
                            uids = uids[start_idx:end_idx]
                        
                        total_emails = len(uids)
                        log_to_file(f"  Найдено писем: {total_emails}")
                        self._log(f"  Найдено писем: {total_emails}")
                        
                        if num_threads > 1:
                            self._log(f"  Используется {num_threads} потоков для загрузки")
                            with ThreadPoolExecutor(max_workers=num_threads) as executor:
                                futures = {}
                                for uid in uids:
                                    if not self.is_running:
                                        break
                                    future = executor.submit(self._process_single_email, mail, uid, folder, login)
                                    futures[future] = uid
                                
                                completed = 0
                                for future in as_completed(futures):
                                    if not self.is_running:
                                        break
                                    completed += 1
                                    progress = (completed / total_emails) * 100
                                    if self.ui_progress:
                                        self.ui_progress(progress)
                                    
                                    email_data = future.result()
                                    if email_data:
                                        all_emails.append(email_data)
                                        self.metrics['emails_downloaded'] += 1
                                        if self.ui_stats_upd:
                                            self.ui_stats_upd(self.metrics)
                        else:
                            for i, uid in enumerate(uids, 1):
                                if not self.is_running:
                                    break
                                
                                progress = (i / total_emails) * 100
                                if self.ui_progress:
                                    self.ui_progress(progress)
                                
                                email_data = self._process_single_email(mail, uid, folder, login)
                                if email_data:
                                    all_emails.append(email_data)
                                    self.metrics['emails_downloaded'] += 1
                                    if self.ui_stats_upd:
                                        self.ui_stats_upd(self.metrics)
                    
                    except Exception as e:
                        error_msg = f"  Ошибка при обработке папки {folder}: {e}"
                        self._log(error_msg, 'red')
                        log_to_file(error_msg)
                
                if all_emails:
                    # Save in both formats
                    json_file = save_all_emails_to_file(login, all_emails)
                    txt_file = save_emails_to_text_file(login, all_emails)
                    self._log(f"Сохранено {len(all_emails)} писем для {login}", 'green')
                
                mail.logout()
                self.metrics['accounts_processed'] += 1
                self.metrics['good'] += 1
                log_to_file(f"Аккаунт {login} обработан успешно")
            
            except imaplib.IMAP4.error as e:
                error_msg = f"Ошибка аутентификации {login}: {e}"
                self._log(error_msg, 'red')
                log_to_file(error_msg)
                self.metrics['accounts_processed'] += 1
                self.metrics['invalid'] += 1
            except Exception as e:
                error_msg = f"Ошибка подключения к {login}: {e}"
                self._log(error_msg, 'red')
                log_to_file(error_msg)
                self.metrics['accounts_processed'] += 1
                self.metrics['bad'] += 1
            
            if self.ui_stats_upd:
                self.ui_stats_upd(self.metrics)
        
        log_to_file(f"===== СКАЧИВАНИЕ ЗАВЕРШЕНО =====")
        log_to_file(f"Скачано писем: {self.metrics['emails_downloaded']}")
        self._log(f"Скачивание завершено. Скачано: {self.metrics['emails_downloaded']} писем", 'green')
        
        return self.metrics['emails_downloaded']

def save_all_emails_to_file(account_email, all_emails_data):
    safe_account = re.sub(r'[<>:"/\\|?*]', '_', account_email)
    account_folder = os.path.join(RESULTS_DIR, safe_account)
    os.makedirs(account_folder, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    json_filename = f"emails_{timestamp}.json"
    json_filepath = os.path.join(account_folder, json_filename)
    
    output_data = {
        'account': account_email,
        'total_emails': len(all_emails_data),
        'download_timestamp': timestamp,
        'emails': all_emails_data
    }
    
    with open(json_filepath, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    log_to_file(f"Сохранено {len(all_emails_data)} писем в: {json_filepath}")
    return json_filepath

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Email Downloader - Скачивание писем через IMAP (Enhanced)")
        self.root.geometry("1200x800")
        
        self.downloader = EmailDownloader(
            ui_logger=self._log,
            ui_stats_upd=self._update_stats,
            ui_progress=self._update_progress
        )
        
        self.available_folders = []
        self._create_ui()
    
    def _create_ui(self):
        # Create notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Main tab
        main_frame = ttk.Frame(notebook)
        notebook.add(main_frame, text="Основные настройки")
        
        # Accounts section
        accounts_frame = ttk.LabelFrame(main_frame, text="Аккаунты")
        accounts_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(accounts_frame, text="Файл с аккаунтами (email:password или email:password:host):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.accounts_file_var = tk.StringVar()
        ttk.Entry(accounts_frame, textvariable=self.accounts_file_var, width=60).grid(row=0, column=1, padx=5, pady=5)
        
        file_btn_frame = ttk.Frame(accounts_frame)
        file_btn_frame.grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Button(file_btn_frame, text="Выбрать файл", command=self._select_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(file_btn_frame, text="Выбрать папку", command=self._select_folder).pack(side=tk.LEFT, padx=2)
        
        # Filter type selection
        filter_frame = ttk.LabelFrame(main_frame, text="Тип фильтрации")
        filter_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.filter_type_var = tk.StringVar(value="date")
        ttk.Radiobutton(filter_frame, text="По датам", variable=self.filter_type_var, value="date", command=self._toggle_filter_type).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(filter_frame, text="По номерам писем", variable=self.filter_type_var, value="message_range", command=self._toggle_filter_type).pack(side=tk.LEFT, padx=10)
        
        # Date range frame
        self.date_frame = ttk.LabelFrame(main_frame, text="Диапазон дат (дней назад)")
        self.date_frame.pack(fill=tk.X, padx=10, pady=10)
        
        date_inner_frame = ttk.Frame(self.date_frame)
        date_inner_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(date_inner_frame, text="От начала:").pack(side=tk.LEFT, padx=5)
        self.days_from_var = tk.IntVar(value=0)
        ttk.Entry(date_inner_frame, textvariable=self.days_from_var, width=10).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(date_inner_frame, text="До конца:").pack(side=tk.LEFT, padx=5)
        self.days_to_var = tk.IntVar(value=30)
        ttk.Entry(date_inner_frame, textvariable=self.days_to_var, width=10).pack(side=tk.LEFT, padx=5)
        
        # Message range frame
        self.message_frame = ttk.LabelFrame(main_frame, text="Диапазон номеров писем")
        self.message_frame.pack(fill=tk.X, padx=10, pady=10)
        
        message_inner_frame = ttk.Frame(self.message_frame)
        message_inner_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(message_inner_frame, text="От письма №:").pack(side=tk.LEFT, padx=5)
        self.message_from_var = tk.IntVar(value=1)
        ttk.Entry(message_inner_frame, textvariable=self.message_from_var, width=10).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(message_inner_frame, text="До письма №:").pack(side=tk.LEFT, padx=5)
        self.message_to_var = tk.IntVar(value=100)
        ttk.Entry(message_inner_frame, textvariable=self.message_to_var, width=10).pack(side=tk.LEFT, padx=5)
        
        # Initially hide message frame
        self.message_frame.pack_forget()
        
        # Folders section
        folders_frame = ttk.LabelFrame(main_frame, text="Папки")
        folders_frame.pack(fill=tk.X, padx=10, pady=10)
        
        folder_inner_frame = ttk.Frame(folders_frame)
        folder_inner_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(folder_inner_frame, text="Выберите папки:").pack(side=tk.LEFT, padx=5)
        
        self.folder_listbox = tk.Listbox(folder_inner_frame, selectmode=tk.MULTIPLE, height=4)
        self.folder_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        scrollbar = ttk.Scrollbar(folder_inner_frame, orient="vertical", command=self.folder_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.folder_listbox.config(yscrollcommand=scrollbar.set)
        
        # Add common folders
        common_folders = ['INBOX', 'Sent', 'Drafts', 'Trash', 'Spam', 'Archive']
        for folder in common_folders:
            self.folder_listbox.insert(tk.END, folder)
        
        # Advanced settings
        advanced_frame = ttk.LabelFrame(main_frame, text="Дополнительные настройки")
        advanced_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(advanced_frame, text="Количество потоков (1-10):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.num_threads_var = tk.IntVar(value=1)
        ttk.Spinbox(advanced_frame, from_=1, to=10, textvariable=self.num_threads_var, width=10).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        # Control buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.start_btn = ttk.Button(btn_frame, text="▶ Начать скачивание", command=self._start_download)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="⏹ Остановить", command=self._stop_download, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(btn_frame, text="📂 Открыть папку результатов", command=self._open_results).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🔄 Обновить папки", command=self._refresh_folders).pack(side=tk.LEFT, padx=5)
        
        # Stats frame
        stats_frame = ttk.LabelFrame(main_frame, text="Статистика")
        stats_frame.pack(fill=tk.X, padx=10, pady=10)
        
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(stats_grid, text="Всего аккаунтов:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.stat_total = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_total, font=('Arial', 10, 'bold')).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(stats_grid, text="Обработано:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.stat_processed = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_processed, font=('Arial', 10, 'bold')).grid(row=0, column=3, sticky=tk.W, padx=5)
        
        ttk.Label(stats_grid, text="Скачано писем:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.stat_downloaded = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_downloaded, font=('Arial', 10, 'bold'), foreground='blue').grid(row=1, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(stats_grid, text="Успешно:").grid(row=1, column=2, sticky=tk.W, padx=5)
        self.stat_good = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_good, font=('Arial', 10, 'bold'), foreground='green').grid(row=1, column=3, sticky=tk.W, padx=5)
        
        ttk.Label(stats_grid, text="Ошибки:").grid(row=2, column=0, sticky=tk.W, padx=5)
        self.stat_bad = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_bad, font=('Arial', 10, 'bold'), foreground='red').grid(row=2, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(stats_grid, text="Неверные данные:").grid(row=2, column=2, sticky=tk.W, padx=5)
        self.stat_invalid = tk.StringVar(value="0")
        ttk.Label(stats_grid, textvariable=self.stat_invalid, font=('Arial', 10, 'bold'), foreground='orange').grid(row=2, column=3, sticky=tk.W, padx=5)
        
        # Status bar
        self.status_var = tk.StringVar(value="Готов к работе")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.pack(fill=tk.X, padx=10, pady=5)
        
        # Progress bar
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(progress_frame, text="Прогресс:").pack(side=tk.LEFT, padx=5)
        self.progress_bar = ttk.Progressbar(progress_frame, length=400, mode='determinate')
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # Log frame
        log_frame = ttk.LabelFrame(main_frame, text="Лог процесса")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        self.log_text.tag_config('red', foreground='red')
        self.log_text.tag_config('green', foreground='green')
        self.log_text.tag_config('blue', foreground='blue')
        self.log_text.tag_config('orange', foreground='orange')
    
    def _toggle_filter_type(self):
        if self.filter_type_var.get() == "date":
            self.date_frame.pack(fill=tk.X, padx=10, pady=10)
            self.message_frame.pack_forget()
        else:
            self.message_frame.pack(fill=tk.X, padx=10, pady=10)
            self.date_frame.pack_forget()
    
    def _select_file(self):
        filename = filedialog.askopenfilename(
            title="Выберите файл с аккаунтами",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.accounts_file_var.set(filename)
    
    def _select_folder(self):
        folder_path = filedialog.askdirectory(title="Выберите папку с файлами аккаунтов")
        if folder_path:
            # Look for .txt files in the folder
            txt_files = glob.glob(os.path.join(folder_path, "*.txt"))
            if txt_files:
                # Use the first .txt file found or let user choose
                if len(txt_files) == 1:
                    self.accounts_file_var.set(txt_files[0])
                else:
                    # Create a simple selection dialog
                    selection_window = tk.Toplevel(self.root)
                    selection_window.title("Выберите файл с аккаунтами")
                    selection_window.geometry("400x300")
                    
                    ttk.Label(selection_window, text="Найденные файлы:").pack(padx=10, pady=10)
                    
                    listbox = tk.Listbox(selection_window)
                    listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                    
                    for txt_file in txt_files:
                        listbox.insert(tk.END, os.path.basename(txt_file))
                    
                    def on_select():
                        selection = listbox.curselection()
                        if selection:
                            self.accounts_file_var.set(txt_files[selection[0]])
                            selection_window.destroy()
                    
                    ttk.Button(selection_window, text="Выбрать", command=on_select).pack(pady=10)
            else:
                messagebox.showwarning("Предупреждение", f"В папке {folder_path} не найдено .txt файлов")
    
    def _load_accounts(self, filename):
        accounts = []
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    parts = line.split(':')
                    if len(parts) >= 2:
                        account = {
                            'login': parts[0],
                            'password': parts[1],
                            'host': parts[2] if len(parts) > 2 else None
                        }
                        accounts.append(account)
            log_to_file(f"Загружено {len(accounts)} аккаунтов")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить файл: {e}")
            log_to_file(f"Ошибка загрузки аккаунтов: {e}")
        return accounts
    
    def _get_selected_folders(self):
        selected_indices = self.folder_listbox.curselection()
        return [self.folder_listbox.get(i) for i in selected_indices]
    
    def _refresh_folders(self):
        # This would connect to a test account to get real folders
        # For now, just reset to common folders
        self.folder_listbox.delete(0, tk.END)
        common_folders = ['INBOX', 'Sent', 'Drafts', 'Trash', 'Spam', 'Archive', 
                         'Important', 'Starred', 'All Mail', 'Junk', 'Deleted Items']
        for folder in common_folders:
            self.folder_listbox.insert(tk.END, folder)
        self._log("Список папок обновлен", 'blue')
    
    def _start_download(self):
        accounts_file = self.accounts_file_var.get()
        if not accounts_file or not os.path.exists(accounts_file):
            messagebox.showerror("Ошибка", "Выберите файл с аккаунтами")
            return
        
        accounts = self._load_accounts(accounts_file)
        if not accounts:
            messagebox.showerror("Ошибка", "Не найдено аккаунтов в файле")
            return
        
        # Get selected folders
        folders = self._get_selected_folders()
        if not folders:
            folders = ['INBOX']  # Default to INBOX if nothing selected
        
        # Get filter settings
        filter_type = self.filter_type_var.get()
        
        if filter_type == 'date':
            days_from = self.days_from_var.get()
            days_to = self.days_to_var.get()
            if days_from >= days_to:
                messagebox.showerror("Ошибка", "Значение 'От' должно быть меньше значения 'До'")
                return
        else:  # message_range
            days_from = days_to = 0  # Not used for message range filtering
            message_from = self.message_from_var.get()
            message_to = self.message_to_var.get()
            if message_from >= message_to:
                messagebox.showerror("Ошибка", "Номер начала должен быть меньше номера конца")
                return
        
        num_threads = self.num_threads_var.get()
        if num_threads < 1:
            num_threads = 1
        elif num_threads > 10:
            num_threads = 10
        
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("Скачивание запущено...")
        
        thread = threading.Thread(
            target=self._run_download,
            args=(accounts, filter_type, days_from, days_to, 
                  message_from if filter_type == 'message_range' else 1,
                  message_to if filter_type == 'message_range' else 100,
                  folders, num_threads),
            daemon=True
        )
        thread.start()
    
    def _stop_download(self):
        self.downloader.stop()
        self.status_var.set("Остановка...")
        self._log("Запрошена остановка скачивания...", 'orange')
    
    def _run_download(self, accounts, filter_type, days_from, days_to, message_from, message_to, folders, num_threads):
        try:
            downloaded = self.downloader.download_emails(
                accounts=accounts,
                filter_type=filter_type,
                days_from=days_from,
                days_to=days_to,
                message_from=message_from,
                message_to=message_to,
                folders=folders,
                num_threads=num_threads
            )
            self.root.after(0, self._on_complete, downloaded)
        except Exception as e:
            self.root.after(0, self._on_error, str(e))
    
    def _on_complete(self, downloaded_count):
        self._log(f"\nСкачивание завершено. Скачано писем: {downloaded_count}", 'green')
        self.status_var.set(f"Готово. Скачано: {downloaded_count} писем")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.progress_bar['value'] = 100
        messagebox.showinfo("Готово", f"Скачивание завершено!\nСкачано писем: {downloaded_count}\n\nРезультаты сохранены в папке 'results'.")
    
    def _on_error(self, error):
        self._log(f"\nОшибка: {error}", 'red')
        self.status_var.set(f"Ошибка: {error}")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
    
    def _update_stats(self, metrics):
        self.stat_total.set(str(metrics['accounts_total']))
        self.stat_processed.set(str(metrics['accounts_processed']))
        self.stat_downloaded.set(str(metrics['emails_downloaded']))
        self.stat_good.set(str(metrics['good']))
        self.stat_bad.set(str(metrics['bad']))
        self.stat_invalid.set(str(metrics['invalid']))
    
    def _update_progress(self, progress):
        self.progress_bar['value'] = progress
    
    def _log(self, message, color='black'):
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, message + '\n', color)
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')
    
    def _open_results(self):
        import subprocess
        import platform
        
        try:
            if platform.system() == 'Windows':
                os.startfile(RESULTS_DIR)  # type: ignore
            elif platform.system() == 'Darwin':
                subprocess.Popen(['open', RESULTS_DIR])
            else:
                subprocess.Popen(['xdg-open', RESULTS_DIR])
        except Exception as e:
            messagebox.showinfo("Папка результатов", f"Результаты сохранены в: {RESULTS_DIR}")

if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()