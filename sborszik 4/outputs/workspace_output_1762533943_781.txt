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
    mapping = {
        'gmail.com': 'imap.gmail.com',
        'googlemail.com': 'imap.gmail.com',
        'outlook.com': 'outlook.office365.com',
        'hotmail.com': 'outlook.office365.com',
        'live.com': 'outlook.office365.com',
        'office365.com': 'outlook.office365.com',
        'msn.com': 'outlook.office365.com',
        'yahoo.com': 'imap.mail.yahoo.com',
        'yahoo.co.uk': 'imap.mail.yahoo.com',
        'yahoo.de': 'imap.mail.yahoo.com',
        'yahoo.fr': 'imap.mail.yahoo.com',
        'mail.ru': 'imap.mail.ru',
        'inbox.ru': 'imap.mail.ru',
        'bk.ru': 'imap.mail.ru',
        'list.ru': 'imap.mail.ru',
        'yandex.ru': 'imap.yandex.com',
        'yandex.com': 'imap.yandex.com',
        'yandex.by': 'imap.yandex.com',
        'yandex.kz': 'imap.yandex.com',
        'yandex.ua': 'imap.yandex.com',
        'ya.ru': 'imap.yandex.com',
        'proton.me': '127.0.0.1',
        'protonmail.com': '127.0.0.1',
        'protonmail.ch': '127.0.0.1',
        't-online.de': 'imap.t-online.de',
        'online.de': 'imap.online.de',
        'rambler.ru': 'imap.rambler.ru',
        'gmx.com': 'imap.gmx.com',
        'gmx.de': 'imap.gmx.de',
        'gmx.net': 'imap.gmx.net',
        'aol.com': 'imap.aol.com',
        'zoho.com': 'imap.zoho.com',
        'zoho.eu': 'imap.zoho.eu',
        'fastmail.com': 'imap.fastmail.com',
        'fastmail.fm': 'imap.fastmail.com',
        'icloud.com': 'imap.mail.me.com',
        'me.com': 'imap.mail.me.com',
        'mac.com': 'imap.mail.me.com',
        'web.de': 'imap.web.de',
        'mail.com': 'imap.mail.com',
        '163.com': 'imap.163.com',
        '126.com': 'imap.126.com',
        'qq.com': 'imap.qq.com',
        'sina.com': 'imap.sina.com',
        'sohu.com': 'imap.sohu.com',
        'ukr.net': 'imap.ukr.net',
        'i.ua': 'imap.i.ua',
        'meta.ua': 'imap.meta.ua',
        'bigmir.net': 'imap.bigmir.net',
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
    
    def download_emails(self, accounts, days_from, days_to, folders=None, num_threads=1):
        self.is_running = True
        self.metrics['accounts_total'] = len(accounts)
        
        log_to_file(f"===== НАЧАЛО СКАЧИВАНИЯ ПИСЕМ =====")
        log_to_file(f"Всего аккаунтов: {len(accounts)}")
        log_to_file(f"Диапазон: от {days_from} до {days_to} дней назад")
        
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
                        
                        date_from = (datetime.now() - timedelta(days=days_to)).strftime("%d-%b-%Y")
                        date_to = (datetime.now() - timedelta(days=days_from)).strftime("%d-%b-%Y")
                        
                        search_criteria = f'(SINCE {date_from} BEFORE {date_to})'
                        
                        status, data = mail.search(None, search_criteria)
                        if status != 'OK' or not data or not data[0]:
                            log_to_file(f"  Нет писем в указанном диапазоне")
                            continue
                        
                        uids = data[0].split()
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
                    save_all_emails_to_file(login, all_emails)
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

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Email Downloader - Скачивание писем через IMAP")
        self.root.geometry("1000x700")
        
        self.downloader = EmailDownloader(
            ui_logger=self._log,
            ui_stats_upd=self._update_stats,
            ui_progress=self._update_progress
        )
        
        self._create_ui()
    
    def _create_ui(self):
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top_frame, text="Файл с аккаунтами (email:password или email:password:host):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.accounts_file_var = tk.StringVar()
        ttk.Entry(top_frame, textvariable=self.accounts_file_var, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(top_frame, text="Выбрать файл", command=self._select_file).grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Label(top_frame, text="Диапазон дат (дней назад):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        
        date_frame = ttk.Frame(top_frame)
        date_frame.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        ttk.Label(date_frame, text="От:").pack(side=tk.LEFT, padx=5)
        self.days_from_var = tk.IntVar(value=0)
        ttk.Entry(date_frame, textvariable=self.days_from_var, width=10).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(date_frame, text="До:").pack(side=tk.LEFT, padx=5)
        self.days_to_var = tk.IntVar(value=30)
        ttk.Entry(date_frame, textvariable=self.days_to_var, width=10).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(top_frame, text="Папки (через запятую, по умолчанию INBOX):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.folders_var = tk.StringVar(value="INBOX")
        ttk.Entry(top_frame, textvariable=self.folders_var, width=50).grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(top_frame, text="Количество потоков (1-10):").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.num_threads_var = tk.IntVar(value=1)
        ttk.Spinbox(top_frame, from_=1, to=10, textvariable=self.num_threads_var, width=10).grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.start_btn = ttk.Button(btn_frame, text="▶ Начать скачивание", command=self._start_download)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="⏹ Остановить", command=self._stop_download, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(btn_frame, text="📂 Открыть папку результатов", command=self._open_results).pack(side=tk.LEFT, padx=5)
        
        stats_frame = ttk.LabelFrame(self.root, text="Статистика")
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
        
        self.status_var = tk.StringVar(value="Готов к работе")
        status_label = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.pack(fill=tk.X, padx=10, pady=5)
        
        progress_frame = ttk.Frame(self.root)
        progress_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(progress_frame, text="Прогресс:").pack(side=tk.LEFT, padx=5)
        self.progress_bar = ttk.Progressbar(progress_frame, length=400, mode='determinate')
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        log_frame = ttk.LabelFrame(self.root, text="Лог процесса")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        self.log_text.tag_config('red', foreground='red')
        self.log_text.tag_config('green', foreground='green')
        self.log_text.tag_config('blue', foreground='blue')
        self.log_text.tag_config('orange', foreground='orange')
    
    def _select_file(self):
        filename = filedialog.askopenfilename(
            title="Выберите файл с аккаунтами",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.accounts_file_var.set(filename)
    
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
    
    def _start_download(self):
        accounts_file = self.accounts_file_var.get()
        if not accounts_file or not os.path.exists(accounts_file):
            messagebox.showerror("Ошибка", "Выберите файл с аккаунтами")
            return
        
        accounts = self._load_accounts(accounts_file)
        if not accounts:
            messagebox.showerror("Ошибка", "Не найдено аккаунтов в файле")
            return
        
        days_from = self.days_from_var.get()
        days_to = self.days_to_var.get()
        
        if days_from >= days_to:
            messagebox.showerror("Ошибка", "Значение 'От' должно быть меньше значения 'До'")
            return
        
        folders_str = self.folders_var.get()
        folders = [f.strip() for f in folders_str.split(',') if f.strip()]
        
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
            args=(accounts, days_from, days_to, folders, num_threads),
            daemon=True
        )
        thread.start()
    
    def _stop_download(self):
        self.downloader.stop()
        self.status_var.set("Остановка...")
        self._log("Запрошена остановка скачивания...", 'orange')
    
    def _run_download(self, accounts, days_from, days_to, folders, num_threads):
        try:
            downloaded = self.downloader.download_emails(
                accounts=accounts,
                days_from=days_from,
                days_to=days_to,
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
