# -*- coding: utf-8 -*-
"""
برنامه تبدیل گفتار به متن با Vosk - نسخه حرفه‌ای 5.0 (Pro Workspace & PiP Dock)
- حل کامل بیرون‌زدگی متن‌ها از کادر و چیدمان منعطف دو ردیفه/گروه‌بندی‌شده
- تغییر کامل زبان UI (فارسی <-> انگلیسی) در تمام پنجره‌ها و دیالوگ‌ها (اصلی، مدیریت مدل‌ها، جزوه و ماکرو)
- آیکون/پنجره شناور حرفه‌ای PiP با حلقه پیشرفت، وضعیت ضبط، تغییر زبان سریع و مینی‌نوار شناور
- سیستم پیشرفته جزوه‌برداری صوتی و مدیریت مباحث شبیه EndNote / Notion (موضوع‌بندی، تگ‌گذاری، نقل‌قول، ارجاع/منبع، جستجو و خروجی Markdown/BibTeX/TXT)
"""

import sys
import json
import threading
import queue
import os
import re
import socket
import time
import shutil
import zipfile
import subprocess
import webbrowser
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, quote_plus

import requests
import sounddevice as sd
import keyboard
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QVBoxLayout, QHBoxLayout,
    QSystemTrayIcon, QMenu, QAction, QFrame, QComboBox, QRadioButton,
    QDialog, QProgressDialog, QMessageBox, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QTabWidget, QTextEdit, QFileDialog,
    QGroupBox, QGridLayout, QCheckBox, QListWidget, QListWidgetItem,
    QSplitter, QSizePolicy
)
from PyQt5.QtCore import Qt, QPoint, QSize, pyqtSignal, QObject, QTimer, QThread, QSettings, QRectF
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QFont, QConicalGradient
from vosk import Model, KaldiRecognizer

# =============================================
#  تنظیمات ماکروها و اکشن‌های قابل توسعه
# =============================================
DEFAULT_MACROS = {
    "باز کن مرورگر": {"type": "url", "value": "https://www.google.com"},
    "گوگل اسکالر": {"type": "url", "value": "https://scholar.google.com"},
    "چت جی پی تی": {"type": "url", "value": "https://chatgpt.com"},
    "ماشین حساب": {"type": "command", "value": "calc.exe"},
    "نوت پد": {"type": "command", "value": "notepad.exe"},
    "ذخیره فایل": {"type": "hotkey", "value": "ctrl+s"},
    "انتخاب همه": {"type": "hotkey", "value": "ctrl+a"},
    "برش": {"type": "hotkey", "value": "ctrl+x"},
    "تیتر جدید": {"type": "text", "value": "\n### "},
    "نکته مهم": {"type": "text", "value": "\n> **نکته کلیدی:** "},
}

# =============================================
#  ترجمه‌های کامل رابط کاربری در تمام صفحات (UI)
# =============================================
UI_STRINGS = {
    'fa': {
        'wait_title': '⏳ لطفاً صبر کنید...',
        'wait_text': 'در حال بارگذاری...',
        'no_model': '📥 هیچ مدلی یافت نشد. لطفاً مدل دانلود کنید.',
        'record_start': '👂 برای شروع ضبط، دکمه را بزنید',
        'recording': '🔴 در حال ضبط...',
        'stop': '⏹ توقف',
        'start': '🎤 شروع',
        'stopped': '✅ ضبط متوقف شد',
        'lang_changed': '🔄 زبان به {name} تغییر کرد',
        'lang_selector': 'زبان تشخیص:',
        'manage_models': '📥 مدیریت مدل‌ها',
        'notes_btn': '📓 جزوه و پژوهش',
        'macros_btn': '⚙️ ماکروها',
        'quick_search_btn': '🔎 سرچ متن',
        'title_hint': '⚡ سرچ • جزوه • ماکرو',
        'debug_label': '📂 زبان‌های موجود: {list}',
        'debug_empty': '📂 زبان‌های موجود: (هیچ)',
        'status_timer_off': '⏱️ تایمر: غیرفعال | حالت: {mode} | زبان: {lang} | شروع: Ctrl+Shift+S | توقف: Ctrl+Shift+X | زبان: Ctrl+Shift+L',
        'status_timer_on': '⏱️ تایمر فعال: {time} | حالت: {mode} | زبان: {lang} | شروع: Ctrl+Shift+S | توقف: Ctrl+Shift+X | زبان: Ctrl+Shift+L',
        'mode_off': 'خاموش‌کن',
        'mode_on': 'روشن‌کن',
        'timer_action_off': '⏱️ تایمر: ضبط خاموش شد',
        'timer_action_off_already': '⏱️ تایمر: ضبط در حال حاضر خاموش است',
        'timer_action_on': '⏱️ تایمر: ضبط روشن شد',
        'timer_action_on_already': '⏱️ تایمر: ضبط در حال حاضر روشن است',
        'cmd_delete': '🗑️ پاک شد',
        'cmd_copy': '📋 کپی',
        'cmd_paste': '📋 چسباندن',
        'cmd_enter': '⏎ Enter',
        'cmd_undo': '↩️ Undo',
        'cmd_lang_en': '⚡ زبان → انگلیسی',
        'cmd_lang_fa': '⚡ Language → Persian',
        'clipboard_fallback': '📋 کپی شد (تایپ نشد)',
        'tray_message': 'در پس‌زمینه فعال است.',
        'tray_show': 'نمایش پنجره',
        'tray_quit': 'خروج',
        'model_manager_title': 'مدیریت مدل‌های زبان',
        'download_btn': '📥 دانلود انتخاب‌شده‌ها',
        'close_btn': 'بستن',
        'no_selection': 'هیچ مدلی برای دانلود انتخاب نشده.',
        'download_progress': 'در حال دانلود {name}...',
        'download_error': 'دانلود {code} ناموفق: {error}',
        'download_complete': 'دانلود مدل‌ها کامل شد.',
        'ui_lang': 'زبان برنامه:',
        'persian': 'فارسی',
        'english': 'English',
        'search_placeholder': 'جستجوی مدل...',
        'model_name': 'نام مدل',
        'size': 'حجم',
        'language': 'زبان',
        'license': 'مجوز',
        'notes': 'توضیحات',
        'download': 'دانلود',
        'status': 'وضعیت',
        'not_downloaded': 'دانلود نشده',
        'downloaded': 'دانلود شده',
        'downloading': 'در حال دانلود',
        'add_local_model': '➕ افزودن مدل محلی',
        'select_model_folder': 'انتخاب پوشه مدل',
        'model_path': 'مسیر مدل',
        'model_lang': 'کد زبان (مثال: fa)',
        'add_model': 'افزودن مدل',
        'help_tab': 'راهنما',
        'help_text': '''
        <h2>راهنمای مدیریت مدل‌ها و فرمان‌های صوتی</h2>
        <p>برای استفاده از برنامه، باید حداقل یک مدل زبان دانلود کنید.</p>
        <h3>روش‌های افزودن مدل:</h3>
        <ul>
            <li><b>دانلود از سرور:</b> از لیست مدل‌ها، مدل مورد نظر را انتخاب کرده و روی دکمه دانلود کلیک کنید.</li>
            <li><b>افزودن مدل محلی:</b> اگر مدلی را از قبل دانلود کرده‌اید، می‌توانید آن را به برنامه معرفی کنید.</li>
        </ul>
        <h3>فرمان‌های صوتی سریع (سرچ، جزوه شبیه Notion/EndNote، نگارش و زبان):</h3>
        <ul>
            <li><b>تغییر زبان:</b> «انگلیسی کن» / «برو انگلیسی» یا در حالت انگلیسی «persian» / «farsi»</li>
            <li><b>سرچ در وب:</b> «جستجو کن ...» یا «سرچ کن ...» یا «search ...»</li>
            <li><b>ثبت در مبحث فعلی جزوه:</b> «یادداشت کن ...» یا «نوت ...» یا «note ...»</li>
            <li><b>ایجاد مبحث/فصل جدید:</b> «مبحث جدید ...» یا «فصل جدید ...» یا «topic ...»</li>
            <li><b>ثبت منبع / رفرنس (EndNote):</b> «منبع ...» یا «رفرنس ...» یا «citation ...»</li>
            <li><b>ثبت نقل‌قول / نکته کلیدی:</b> «نکته مهم ...» یا «نقل قول ...» یا «quote ...»</li>
            <li><b>نگارش و ویرایش:</b> «نقطه»، «ویرگول»، «علامت سوال»، «خط جدید»، «پاراگراف بعد»، «بولت»، «پاک کن»، «کپی»، «پیست»، «انجام شد»</li>
        </ul>
        <p>مدل‌های رسمی Vosk را از <a href="https://alphacephei.com/vosk/models">این صفحه</a> دانلود کنید و مطمئن شوید پوشه مدل شامل زیرپوشه‌های am, conf, graph, ivector باشد.</p>
        ''',
        'internet_status': '🌐 اینترنت: {status}',
        'online': 'متصل',
        'offline': 'قطع',
        'checking': 'بررسی...',
        'refresh_models': '🔄 بروزرسانی لیست مدل‌ها',
        'eta': 'زمان باقیمانده: {time}',
        'speed': 'سرعت: {speed}',
        'downloaded_size': 'دانلود شده: {downloaded} از {total}',
        'download_finished': '✅ دانلود کامل شد!',
        'download_failed': '❌ دانلود ناموفق: {error}',
        'cancel': 'لغو',
        'confirm_delete': 'آیا از حذف مدل {name} اطمینان دارید؟',
        'delete': '🗑️ حذف',
        'delete_model': 'حذف مدل',
        'app_title': 'برنامه تبدیل گفتار به متن',
        'author': 'ساخته شده توسط MA.AD.GH',
        'version': 'نسخه 5.0 Pro',
        'auto_type': 'تایپ خودکار',
        'clipboard_only': 'فقط کپی در کلیپ‌بورد',
        'hover_expand': 'باز شدن با ماوس',
        'compact_mode': 'آیکون شناور',
        'expand_window': 'باز کردن پنجره',
        'switch_lang_menu': '🔄 تغییر زبان تشخیص',
        'compact_tooltip': '<b>داک شناور PiP</b><br>کلیک: باز کردن پنجره<br>دابل‌کلیک: شروع/توقف ضبط<br>راست‌کلیک: منوی سریع<br>کشیدن: جابه‌جایی',
        # دفترچه جزوه و پژوهش (Notion / EndNote style)
        'notes_dialog_title': '📓 فضای کار جزوه‌برداری و پژوهش (Notion / EndNote)',
        'topics_header': '📚 مباحث / پروژه‌ها',
        'new_topic_placeholder': 'نام مبحث جدید...',
        'add_topic_btn': '➕ مبحث',
        'del_topic_btn': '🗑️ حذف مبحث',
        'search_notes_placeholder': '🔍 جستجو در یادداشت‌ها، تگ‌ها و منابع...',
        'note_type_label': 'نوع بلوک:',
        'block_note': '📝 یادداشت',
        'block_heading': '📌 تیتر بخش',
        'block_quote': '💬 نقل‌قول / نکته کلیدی',
        'block_citation': '📖 منبع / ارجاع (EndNote)',
        'block_todo': '☑️ اقدام / کار پژوهشی',
        'tags_placeholder': 'تگ‌ها (مثلاً: #فصل۱ #مکانیک)',
        'source_placeholder': 'منبع / نویسنده / سال (اختیاری)',
        'quick_note_placeholder': 'متن یادداشت جدید را بنویسید یا با صدا بگویید «یادداشت کن ...»',
        'add_entry_btn': '➕ افزودن به مبحث',
        'copy_topic_btn': '📋 کپی مبحث',
        'export_md_btn': '💾 خروجی Markdown',
        'export_bib_btn': '📚 خروجی BibTeX منابع',
        'clear_topic_btn': '🧹 پاک کردن مبحث',
        'copied_title': 'کپی شد',
        'copied_msg': 'محتوای مبحث در کلیپ‌بورد کپی شد.',
        'saved_title': 'ذخیره شد',
        'saved_msg': 'فایل با موفقیت ذخیره شد:\n{path}',
        'default_topic': 'جزوه عمومی',
        # پنجره ماکروها
        'macros_dialog_title': '⚙️ مدیریت ماکروها و فرمان‌های سیستمی',
        'macros_info': 'هر زمان عبارت ماکرو با صدا گفته شود، اکشن مربوطه اجرا می‌شود (انواع: hotkey مثل ctrl+s، url، command مثل calc.exe، text).',
        'macro_phrase_ph': 'عبارت صوتی (مثلاً: باز کن یوتیوب)',
        'macro_val_ph': 'مقدار (مثلاً: https://youtube.com یا ctrl+shift+n)',
        'macro_add_btn': '➕ افزودن/بروزرسانی',
        'macro_del_btn': '🗑️ حذف انتخاب‌شده',
        'macro_col_phrase': 'عبارت صوتی',
        'macro_col_type': 'نوع اکشن',
        'macro_col_val': 'مقدار / دستور',
        'error_title': 'خطا',
        'macro_missing_err': 'هم عبارت صوتی و هم مقدار را وارد کنید.',
        'local_invalid_err': 'لطفاً مسیر معتبر پوشه مدل و کد زبان (مثل fa یا en) را وارد کنید.',
        'local_missing_mdl': 'مدل نامعتبر است: فایل am/final.mdl پیدا نشد.',
    },
    'en': {
        'wait_title': '⏳ Please wait...',
        'wait_text': 'Loading...',
        'no_model': '📥 No model found. Please download a model.',
        'record_start': '👂 Press the button to start recording',
        'recording': '🔴 Recording...',
        'stop': '⏹ Stop',
        'start': '🎤 Start',
        'stopped': '✅ Stopped',
        'lang_changed': '🔄 Language changed to {name}',
        'lang_selector': 'Recognition lang:',
        'manage_models': '📥 Models',
        'notes_btn': '📓 Research Notes',
        'macros_btn': '⚙️ Macros',
        'quick_search_btn': '🔎 Search Text',
        'title_hint': '⚡ Search • Notes • Macros',
        'debug_label': '📂 Available languages: {list}',
        'debug_empty': '📂 Available languages: (none)',
        'status_timer_off': '⏱️ Timer: off | Mode: {mode} | Lang: {lang} | Start: Ctrl+Shift+S | Stop: Ctrl+Shift+X | Switch: Ctrl+Shift+L',
        'status_timer_on': '⏱️ Timer: {time} | Mode: {mode} | Lang: {lang} | Start: Ctrl+Shift+S | Stop: Ctrl+Shift+X | Switch: Ctrl+Shift+L',
        'mode_off': 'Turn off',
        'mode_on': 'Turn on',
        'timer_action_off': '⏱️ Timer: recording stopped',
        'timer_action_off_already': '⏱️ Timer: recording is already off',
        'timer_action_on': '⏱️ Timer: recording started',
        'timer_action_on_already': '⏱️ Timer: recording is already on',
        'cmd_delete': '🗑️ Deleted',
        'cmd_copy': '📋 Copied',
        'cmd_paste': '📋 Pasted',
        'cmd_enter': '⏎ Enter',
        'cmd_undo': '↩️ Undo',
        'cmd_lang_en': '⚡ Language → English',
        'cmd_lang_fa': '⚡ Language → Persian',
        'clipboard_fallback': '📋 Copied to clipboard (not typed)',
        'tray_message': 'Running in background.',
        'tray_show': 'Show Window',
        'tray_quit': 'Quit',
        'model_manager_title': 'Language Model Manager',
        'download_btn': '📥 Download selected',
        'close_btn': 'Close',
        'no_selection': 'No model selected for download.',
        'download_progress': 'Downloading {name}...',
        'download_error': 'Download {code} failed: {error}',
        'download_complete': 'Model download complete.',
        'ui_lang': 'UI Lang:',
        'persian': 'فارسی',
        'english': 'English',
        'search_placeholder': 'Search models...',
        'model_name': 'Model Name',
        'size': 'Size',
        'language': 'Language',
        'license': 'License',
        'notes': 'Notes',
        'download': 'Download',
        'status': 'Status',
        'not_downloaded': 'Not Downloaded',
        'downloaded': 'Downloaded',
        'downloading': 'Downloading',
        'add_local_model': '➕ Add Local Model',
        'select_model_folder': 'Select Model Folder',
        'model_path': 'Model Path',
        'model_lang': 'Language Code (e.g., fa)',
        'add_model': 'Add Model',
        'help_tab': 'Help',
        'help_text': '''
        <h2>Model Management & Voice Commands Help</h2>
        <p>To use the application, you need to download at least one language model.</p>
        <h3>How to add a model:</h3>
        <ul>
            <li><b>Download from server:</b> Select a model from the list and click the download button.</li>
            <li><b>Add local model:</b> If you already have a model downloaded, you can add it to the application.</li>
        </ul>
        <h3>Voice Commands (Search, Notion/EndNote Notes, Formatting & Language):</h3>
        <ul>
            <li><b>Switch language:</b> "persian" / "farsi" or in Persian "انگلیسی کن"</li>
            <li><b>Web search:</b> "search ..." or "google ..." or "جستجو کن ..."</li>
            <li><b>Add note to active topic:</b> "note ..." or "یادداشت کن ..."</li>
            <li><b>Create new topic/chapter:</b> "topic ..." or "مبحث جدید ..."</li>
            <li><b>Add citation/reference (EndNote):</b> "citation ..." or "منبع ..."</li>
            <li><b>Add quote/key insight:</b> "quote ..." or "نکته مهم ..."</li>
            <li><b>Formatting & editing:</b> "period", "comma", "question mark", "new line", "new paragraph", "bullet", "delete all", "copy", "paste", "undo"</li>
        </ul>
        <p>Download official Vosk models from <a href="https://alphacephei.com/vosk/models">this page</a>. The model folder must contain am, conf, graph, ivector subfolders.</p>
        ''',
        'internet_status': '🌐 Net: {status}',
        'online': 'Online',
        'offline': 'Offline',
        'checking': 'Checking...',
        'refresh_models': '🔄 Refresh Model List',
        'eta': 'Time remaining: {time}',
        'speed': 'Speed: {speed}',
        'downloaded_size': 'Downloaded: {downloaded} of {total}',
        'download_finished': '✅ Download complete!',
        'download_failed': '❌ Download failed: {error}',
        'cancel': 'Cancel',
        'confirm_delete': 'Are you sure you want to delete model {name}?',
        'delete': '🗑️ Delete',
        'delete_model': 'Delete Model',
        'app_title': 'Speech to Text',
        'author': 'Created by MA.AD.GH',
        'version': 'Version 5.0 Pro',
        'auto_type': 'Auto type',
        'clipboard_only': 'Clipboard only',
        'hover_expand': 'Expand on hover',
        'compact_mode': 'Floating icon',
        'expand_window': 'Show window',
        'switch_lang_menu': '🔄 Switch Recognition Lang',
        'compact_tooltip': '<b>Floating PiP Dock</b><br>Click: open window<br>Double-click: start/stop recording<br>Right-click: quick menu<br>Drag: move',
        # Study & Research Workspace (Notion / EndNote style)
        'notes_dialog_title': '📓 Study & Research Workspace (Notion / EndNote)',
        'topics_header': '📚 Topics / Chapters',
        'new_topic_placeholder': 'New topic title...',
        'add_topic_btn': '➕ Topic',
        'del_topic_btn': '🗑️ Delete Topic',
        'search_notes_placeholder': '🔍 Search notes, tags, and citations...',
        'note_type_label': 'Block type:',
        'block_note': '📝 Note',
        'block_heading': '📌 Section Heading',
        'block_quote': '💬 Quote / Key Insight',
        'block_citation': '📖 Citation / Reference (EndNote)',
        'block_todo': '☑️ Action / Research Task',
        'tags_placeholder': 'Tags (e.g. #chapter1 #mechanics)',
        'source_placeholder': 'Source / Author / Year (optional)',
        'quick_note_placeholder': 'Type a note or say "note ..." while recording',
        'add_entry_btn': '➕ Add to Topic',
        'copy_topic_btn': '📋 Copy Topic',
        'export_md_btn': '💾 Export Markdown',
        'export_bib_btn': '📚 Export BibTeX',
        'clear_topic_btn': '🧹 Clear Topic',
        'copied_title': 'Copied',
        'copied_msg': 'Topic content copied to clipboard.',
        'saved_title': 'Saved',
        'saved_msg': 'File saved successfully:\n{path}',
        'default_topic': 'General Notes',
        # Macros Dialog
        'macros_dialog_title': '⚙️ Macros & System Actions Manager',
        'macros_info': 'Whenever a macro phrase is spoken, its action runs automatically (types: hotkey like ctrl+s, url, command like calc.exe, text).',
        'macro_phrase_ph': 'Voice phrase (e.g. open youtube)',
        'macro_val_ph': 'Value (e.g. https://youtube.com or ctrl+shift+n)',
        'macro_add_btn': '➕ Add / Update',
        'macro_del_btn': '🗑️ Delete Selected',
        'macro_col_phrase': 'Voice Phrase',
        'macro_col_type': 'Action Type',
        'macro_col_val': 'Value / Command',
        'error_title': 'Error',
        'macro_missing_err': 'Please enter both voice phrase and value.',
        'local_invalid_err': 'Please select a valid model folder and language code (e.g., fa or en).',
        'local_missing_mdl': 'Invalid Vosk model: am/final.mdl was not found.',
    }
}

# =============================================
#  توابع کمکی برای مدیریت مدل‌ها و فایل‌ها
# =============================================
def _application_base_dir():
    """Return the folder that contains the .py/.exe so models stay beside the app."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = _application_base_dir()
MODEL_DIR = os.path.join(BASE_DIR, "models")
LOCAL_REGISTRY_FILE = os.path.join(MODEL_DIR, ".local_models.json")
NOTES_DIR = os.path.join(BASE_DIR, "notes")
NOTES_DB_FILE = os.path.join(NOTES_DIR, "research_notebooks.json")
MACROS_FILE = os.path.join(BASE_DIR, "macros.json")

LANGUAGE_NAMES = {
    'fa': ('فارسی', 'Persian'), 'en': ('انگلیسی', 'English'), 'ru': ('روسی', 'Russian'),
    'de': ('آلمانی', 'German'), 'fr': ('فرانسوی', 'French'), 'es': ('اسپانیایی', 'Spanish'),
    'it': ('ایتالیایی', 'Italian'), 'nl': ('هلندی', 'Dutch'), 'cn': ('چینی', 'Chinese'),
    'zh': ('چینی', 'Chinese'), 'hi': ('هندی', 'Hindi'), 'pt': ('پرتغالی', 'Portuguese'),
    'ar': ('عربی', 'Arabic'), 'tr': ('ترکی', 'Turkish'), 'vn': ('ویتنامی', 'Vietnamese'),
    'ja': ('ژاپنی', 'Japanese'), 'ko': ('کره‌ای', 'Korean'), 'uk': ('اوکراینی', 'Ukrainian'),
    'kz': ('قزاقی', 'Kazakh'), 'sv': ('سوئدی', 'Swedish'), 'pl': ('لهستانی', 'Polish'),
    'cs': ('چکی', 'Czech'), 'uz': ('ازبکی', 'Uzbek'), 'ca': ('کاتالان', 'Catalan'),
    'el': ('یونانی', 'Greek'), 'eo': ('اسپرانتو', 'Esperanto'), 'br': ('برتون', 'Breton'),
    'gu': ('گجراتی', 'Gujarati'), 'tg': ('تاجیکی', 'Tajik'), 'te': ('تلوگو', 'Telugu'),
    'ky': ('قرقیزی', 'Kyrgyz'), 'ka': ('گرجی', 'Georgian'), 'tl': ('فیلیپینی', 'Filipino'),
    'spk': ('تشخیص گوینده', 'Speaker ID')
}

def get_model_language_code(model_name):
    if not model_name:
        return None
    name = os.path.basename(str(model_name).rstrip('/\\')).lower()
    m = re.match(r'^vosk-model-(?:small-)?([a-z]{2})(?:-|$)', name)
    if m:
        return m.group(1)
    if name.startswith('vosk-model-spk'):
        return 'spk'
    m = re.match(r'^([a-z]{2})(?:-|$)', name)
    return m.group(1) if m else None

def _model_root_from_path(path):
    if not path:
        return None
    path = os.path.abspath(path)
    if os.path.isfile(os.path.join(path, 'am', 'final.mdl')):
        return path
    if not os.path.isdir(path):
        return None
    for root, dirs, files in os.walk(path):
        rel = os.path.relpath(root, path)
        depth = 0 if rel == '.' else rel.count(os.sep) + 1
        if depth > 3:
            dirs[:] = []
            continue
        if os.path.basename(root) == 'am' and 'final.mdl' in files:
            return os.path.dirname(root)
    return None

def _load_local_registry():
    try:
        with open(LOCAL_REGISTRY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def _save_local_registry(data):
    os.makedirs(MODEL_DIR, exist_ok=True)
    tmp = LOCAL_REGISTRY_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LOCAL_REGISTRY_FILE)

def load_macros_config():
    if not os.path.isfile(MACROS_FILE):
        save_macros_config(DEFAULT_MACROS)
        return dict(DEFAULT_MACROS)
    try:
        with open(MACROS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, dict):
                merged = dict(DEFAULT_MACROS)
                merged.update(data)
                return merged
    except Exception:
        pass
    return dict(DEFAULT_MACROS)

def save_macros_config(macros):
    os.makedirs(os.path.dirname(MACROS_FILE), exist_ok=True)
    tmp = MACROS_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(macros, f, ensure_ascii=False, indent=2)
    os.replace(tmp, MACROS_FILE)

def load_notebooks_db(default_topic_name="جزوه عمومی"):
    os.makedirs(NOTES_DIR, exist_ok=True)
    if os.path.isfile(NOTES_DB_FILE):
        try:
            with open(NOTES_DB_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict) and data.get("topics"):
                    return data
        except Exception:
            pass
    return {
        "active_topic": default_topic_name,
        "topics": {
            default_topic_name: []
        }
    }

def save_notebooks_db(db):
    os.makedirs(NOTES_DIR, exist_ok=True)
    tmp = NOTES_DB_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    os.replace(tmp, NOTES_DB_FILE)

def scan_installed_models():
    found = {}
    registry = _load_local_registry()
    candidates = []
    for base in (BASE_DIR, MODEL_DIR):
        if not os.path.isdir(base):
            continue
        try:
            for item in os.listdir(base):
                p = os.path.abspath(os.path.join(base, item))
                if os.path.isdir(p):
                    candidates.append(p)
        except OSError:
            pass
    for key, meta in registry.items():
        if isinstance(meta, dict) and meta.get('path'):
            candidates.append(meta['path'])

    seen_paths = set()
    for candidate in candidates:
        root = _model_root_from_path(candidate)
        if not root:
            continue
        root = os.path.abspath(root)
        if root in seen_paths:
            continue
        seen_paths.add(root)
        model_name = os.path.basename(root)
        reg = registry.get(model_name, {}) if isinstance(registry.get(model_name), dict) else {}
        lang = reg.get('lang') or get_model_language_code(model_name)
        if not lang:
            continue
        found[model_name] = {
            'name': model_name, 'path': root, 'lang': lang,
            'external': not root.startswith(os.path.abspath(MODEL_DIR) + os.sep)
        }
    return found

def get_downloaded_models():
    return sorted({m['lang'] for m in scan_installed_models().values()})

def get_installed_model_names():
    return set(scan_installed_models().keys())

def find_model_path(lang_code):
    if not lang_code:
        return None
    installed = scan_installed_models()
    if lang_code in installed:
        return installed[lang_code]['path']
    matches = [m for m in installed.values() if m['lang'] == lang_code]
    if not matches:
        return None
    matches.sort(key=lambda m: (('small' in m['name'] or 'nano' in m['name']), m['name']))
    return matches[0]['path']

def parse_size(size_str):
    if size_str is None:
        return 0
    s = str(size_str).strip().upper().replace('IB', 'B')
    m = re.match(r'^\s*([0-9]+(?:\.[0-9]+)?)\s*([KMGT]?B?|[KMGT])?\s*$', s)
    if not m:
        return 0
    value = float(m.group(1)); unit = (m.group(2) or 'B').rstrip('B')
    return int(value * {'':1,'K':1024,'M':1024**2,'G':1024**3,'T':1024**4}.get(unit,1))

def format_size(bytes_size):
    value = float(bytes_size or 0)
    for unit in ['B','KB','MB','GB','TB']:
        if value < 1024 or unit == 'TB':
            return f"{value:.1f} {unit}"
        value /= 1024.0

def check_internet():
    for url in ('https://alphacephei.com/vosk/models', 'https://www.google.com/generate_204'):
        try:
            r = requests.get(url, timeout=(3, 5), stream=True, allow_redirects=True)
            ok = 200 <= r.status_code < 500
            r.close()
            if ok:
                return True
        except requests.RequestException:
            pass
    try:
        with socket.create_connection(('1.1.1.1', 443), timeout=2):
            return True
    except OSError:
        return False

# =============================================
#  کلاس‌های کمکی برای دریافت و دانلود مدل
# =============================================
class _VoskTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]; self.in_tr=False; self.in_td=False
        self.cells=[]; self.cell_text=[]; self.cell_href=None; self.current_group=''
    def handle_starttag(self, tag, attrs):
        tag=tag.lower()
        if tag=='tr': self.in_tr=True; self.cells=[]
        elif tag=='td' and self.in_tr:
            self.in_td=True; self.cell_text=[]; self.cell_href=None
        elif tag=='a' and self.in_td:
            self.cell_href=dict(attrs).get('href')
    def handle_data(self, data):
        if self.in_td: self.cell_text.append(data)
    def handle_endtag(self, tag):
        tag=tag.lower()
        if tag=='td' and self.in_td:
            txt=' '.join(''.join(self.cell_text).split())
            self.cells.append((txt,self.cell_href)); self.in_td=False
        elif tag=='tr' and self.in_tr:
            if self.cells: self.rows.append(self.cells)
            self.in_tr=False

_FALLBACK_MODEL_ROWS = [
('vosk-model-small-en-us-0.15','40M'),('vosk-model-en-us-0.22','1.8G'),('vosk-model-en-us-0.22-lgraph','128M'),('vosk-model-en-us-0.42-gigaspeech','2.3G'),
('vosk-model-en-us-daanzu-20200905','1.0G'),('vosk-model-en-us-daanzu-20200905-lgraph','129M'),('vosk-model-en-us-librispeech-0.2','845M'),('vosk-model-small-en-us-zamia-0.5','49M'),('vosk-model-en-us-aspire-0.2','1.4G'),('vosk-model-en-us-0.21','1.6G'),
('vosk-model-en-in-0.5','1G'),('vosk-model-small-en-in-0.4','36M'),('vosk-model-small-cn-0.22','42M'),('vosk-model-cn-0.22','1.3G'),('vosk-model-cn-kaldi-multicn-0.15','1.5G'),
('vosk-model-ru-0.42','1.8G'),('vosk-model-small-ru-0.22','45M'),('vosk-model-ru-0.22','1.5G'),('vosk-model-ru-0.10','2.5G'),
('vosk-model-small-fr-0.22','41M'),('vosk-model-fr-0.22','1.4G'),('vosk-model-small-fr-pguyot-0.3','39M'),('vosk-model-fr-0.6-linto-2.2.0','1.5G'),
('vosk-model-de-0.21','1.9G'),('vosk-model-de-tuda-0.6-900k','4.4G'),('vosk-model-small-de-zamia-0.3','49M'),('vosk-model-small-de-0.15','45M'),
('vosk-model-small-es-0.42','39M'),('vosk-model-es-0.42','1.4G'),('vosk-model-small-pt-0.3','31M'),('vosk-model-pt-fb-v0.1.1-20220516_2113','1.6G'),
('vosk-model-el-gr-0.7','1.1G'),('vosk-model-small-tr-0.3','35M'),('vosk-model-small-vn-0.4','32M'),('vosk-model-vn-0.4','78M'),
('vosk-model-small-it-0.22','48M'),('vosk-model-it-0.22','1.2G'),('vosk-model-small-nl-0.22','39M'),('vosk-model-nl-spraakherkenning-0.6','860M'),('vosk-model-nl-spraakherkenning-0.6-lgraph','100M'),
('vosk-model-small-ca-0.4','42M'),('vosk-model-ar-mgb2-0.4','318M'),('vosk-model-ar-0.22-linto-1.1.0','1.3G'),('vosk-model-small-ar-tn-0.1-linto','158M'),('vosk-model-ar-tn-0.1-linto','517M'),
('vosk-model-fa-0.42','1.6G'),('vosk-model-small-fa-0.42','53M'),('vosk-model-fa-0.5','1G'),('vosk-model-small-fa-0.5','60M'),('vosk-model-tl-ph-generic-0.6','320M'),
('vosk-model-small-uk-v3-nano','73M'),('vosk-model-small-uk-v3-small','133M'),('vosk-model-uk-v3','343M'),('vosk-model-uk-v3-lgraph','325M'),
('vosk-model-small-kz-0.42','58M'),('vosk-model-kz-0.42','1.3G'),('vosk-model-small-sv-rhasspy-0.15','289M'),('vosk-model-small-ja-0.22','48M'),('vosk-model-ja-0.22','1Gb'),
('vosk-model-small-eo-0.42','42M'),('vosk-model-small-hi-0.22','42M'),('vosk-model-hi-0.22','1.5Gb'),('vosk-model-small-cs-0.4-rhasspy','44M'),('vosk-model-small-pl-0.22','50M'),
('vosk-model-small-uz-0.22','49M'),('vosk-model-small-ko-0.22','82M'),('vosk-model-br-0.8','70M'),('vosk-model-gu-0.42','700M'),('vosk-model-small-gu-0.42','100M'),
('vosk-model-tg-0.22','327M'),('vosk-model-small-tg-0.22','50M'),('vosk-model-small-te-0.42','58M'),('vosk-model-small-ky-0.42','49M'),('vosk-model-ky-0.42','1.1G'),
('vosk-model-small-ka-0.42','45M'),('vosk-model-ka-0.42','700M'),('vosk-model-spk-0.4','13M')]

def fallback_model_catalog():
    installed=get_installed_model_names(); out={}
    for name,size in _FALLBACK_MODEL_ROWS:
        lang=get_model_language_code(name) or 'other'
        out[name]={'name':name,'url':f'https://alphacephei.com/vosk/models/{name}.zip','size':size,
                   'size_bytes':parse_size(size),'wer':'','notes':'Official Vosk model','license':'','lang':lang,
                   'downloaded':name in installed}
    return out

class ModelFetcher(QThread):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    def __init__(self):
        super().__init__(); self.models_url='https://alphacephei.com/vosk/models'
    def run(self):
        try:
            response=requests.get(self.models_url, timeout=12)
            response.raise_for_status()
            models=self.parse_models(response.text)
            if not models: raise ValueError('No Vosk model rows found in the page')
            self.finished.emit(models)
        except Exception as e:
            self.error.emit(str(e))
    def parse_models(self, html_text):
        parser=_VoskTableParser(); parser.feed(html_text)
        models={}; installed=get_installed_model_names(); current_group=''
        for cells in parser.rows:
            texts=[c[0] for c in cells]
            links=[c[1] for c in cells]
            model_idx=None
            for i,href in enumerate(links):
                if href and href.lower().endswith('.zip') and 'vosk-model-' in href:
                    model_idx=i; break
            if model_idx is None:
                if texts and texts[0] and all(not x for x in texts[1:]): current_group=texts[0]
                continue
            href=links[model_idx]
            url=urljoin(self.models_url, href)
            name=texts[model_idx].strip() or os.path.basename(url).rsplit('.',1)[0]
            if not name.startswith('vosk-model-'): continue
            size=texts[model_idx+1] if len(texts)>model_idx+1 else '?'
            wer=texts[model_idx+2] if len(texts)>model_idx+2 else ''
            notes=texts[model_idx+3] if len(texts)>model_idx+3 else ''
            license_text=texts[model_idx+4] if len(texts)>model_idx+4 else ''
            lang=get_model_language_code(name) or 'other'
            models[name]={'name':name,'url':url,'size':size,'size_bytes':parse_size(size),'wer':wer,
                          'notes':notes,'license':license_text,'lang':lang,'group':current_group,
                          'downloaded':name in installed}
        return models

class ModelDownloader(QThread):
    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(str, bool, str)
    eta_updated = pyqtSignal(str)
    def __init__(self, model_name, url, save_path):
        super().__init__(); self.model_name=model_name; self.url=url; self.save_path=save_path; self._is_cancelled=False
    def cancel(self): self._is_cancelled=True
    def run(self):
        temp_extract=None
        try:
            os.makedirs(os.path.dirname(self.save_path), exist_ok=True)
            response=requests.get(self.url, stream=True, timeout=(10,60)); response.raise_for_status()
            total=int(response.headers.get('content-length',0) or 0); downloaded=0; started=time.time(); speed=0.0
            with open(self.save_path,'wb') as f:
                for chunk in response.iter_content(chunk_size=128*1024):
                    if self._is_cancelled:
                        raise RuntimeError('Cancelled')
                    if not chunk: continue
                    f.write(chunk); downloaded += len(chunk)
                    elapsed=max(time.time()-started,0.001); speed=downloaded/elapsed
                    self.progress.emit(downloaded,total,format_size(speed)+'/s')
                    if total and speed:
                        self.eta_updated.emit(self.format_time((total-downloaded)/speed))
            if self._is_cancelled: raise RuntimeError('Cancelled')
            temp_extract=os.path.join(MODEL_DIR,'.extract-'+re.sub(r'[^A-Za-z0-9._-]','_',self.model_name))
            if os.path.exists(temp_extract): shutil.rmtree(temp_extract, ignore_errors=True)
            os.makedirs(temp_extract,exist_ok=True)
            with zipfile.ZipFile(self.save_path,'r') as z:
                base=os.path.abspath(temp_extract)+os.sep
                for member in z.infolist():
                    dest=os.path.abspath(os.path.join(temp_extract,member.filename))
                    if not (dest+os.sep).startswith(base) and dest != base[:-1]:
                        raise ValueError('Unsafe path in ZIP archive')
                z.extractall(temp_extract)
            root=_model_root_from_path(temp_extract)
            if not root: raise ValueError('Downloaded ZIP is not a valid Vosk ASR model (am/final.mdl missing)')
            target=os.path.abspath(os.path.join(MODEL_DIR,self.model_name))
            if os.path.exists(target): shutil.rmtree(target)
            if os.path.abspath(root)==os.path.abspath(temp_extract):
                os.replace(temp_extract,target); temp_extract=None
            else:
                shutil.move(root,target)
            self.finished.emit(self.model_name,True,'Download complete')
        except Exception as e:
            self.finished.emit(self.model_name,False,str(e))
        finally:
            try:
                if os.path.exists(self.save_path): os.remove(self.save_path)
            except OSError: pass
            if temp_extract and os.path.exists(temp_extract): shutil.rmtree(temp_extract,ignore_errors=True)
    @staticmethod
    def format_time(seconds):
        seconds=max(0,int(seconds))
        if seconds<60: return f'{seconds}s'
        if seconds<3600: return f'{seconds//60}m {seconds%60}s'
        return f'{seconds//3600}h {(seconds%3600)//60}m'

class ModelLoadWorker(QThread):
    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)
    def __init__(self,path): super().__init__(); self.path=path
    def run(self):
        try: self.loaded.emit(Model(self.path))
        except Exception as e: self.failed.emit(str(e))

class InternetCheckWorker(QThread):
    checked = pyqtSignal(bool)
    def run(self): self.checked.emit(check_internet())

class LocalModelImporter(QThread):
    finished = pyqtSignal(str, str, bool, str)
    def __init__(self, source, lang): super().__init__(); self.source=source; self.lang=lang
    def run(self):
        try:
            root=_model_root_from_path(self.source)
            if not root: raise ValueError('am/final.mdl was not found in the selected folder')
            name=os.path.basename(root.rstrip('/\\')) or f'local-{self.lang}'
            if not name.startswith('vosk-model-'):
                name=f'vosk-model-{self.lang}-local-{re.sub(r"[^A-Za-z0-9._-]","_",name)}'
            target=os.path.abspath(os.path.join(MODEL_DIR,name))
            source_abs=os.path.abspath(root)
            os.makedirs(MODEL_DIR,exist_ok=True)
            if source_abs != target:
                if os.path.exists(target): raise FileExistsError(f'{name} already exists')
                shutil.copytree(source_abs,target)
            reg=_load_local_registry(); reg[name]={'lang':self.lang,'path':target}; _save_local_registry(reg)
            self.finished.emit(name,self.lang,True,'')
        except Exception as e:
            self.finished.emit('',self.lang,False,str(e))

# =============================================
#  کلاس تشخیص گفتار
# =============================================
class SpeechRecognizer(QObject):
    text_ready = pyqtSignal(str)
    error = pyqtSignal(str)
    stopped = pyqtSignal()

    def __init__(self, lang_code='fa'):
        super().__init__()
        self.lang_code = lang_code
        self.model_path = find_model_path(lang_code)
        if not self.model_path:
            raise FileNotFoundError(f"مدل برای زبان {lang_code} پیدا نشد!")
        self.is_running = False
        self.audio_queue = queue.Queue(maxsize=8)
        self.model = None
        self.stream = None
        self._stop_event = threading.Event()
        self._thread = None
        self._state_lock = threading.RLock()

    def start(self):
        with self._state_lock:
            if self.is_running:
                return
            if not self.model:
                self.model = Model(self.model_path)

            self._stop_event.clear()
            self.is_running = True
            while True:
                try:
                    self.audio_queue.get_nowait()
                except queue.Empty:
                    break

            self._thread = threading.Thread(
                target=self._recognize_loop,
                name="VoskRecognition",
                daemon=True
            )
            self._thread.start()

    def stop(self):
        with self._state_lock:
            self.is_running = False
            self._stop_event.set()
            stream = self.stream

        if stream is not None:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass

        self._thread = None

    def _recognize_loop(self):
        stream = None
        try:
            recognizer = KaldiRecognizer(self.model, 16000)

            def callback(indata, frames, time_info, status):
                if self._stop_event.is_set():
                    return
                try:
                    self.audio_queue.put_nowait(bytes(indata))
                except queue.Full:
                    try:
                        self.audio_queue.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        self.audio_queue.put_nowait(bytes(indata))
                    except queue.Full:
                        pass

            stream = sd.RawInputStream(
                samplerate=16000,
                channels=1,
                dtype='int16',
                callback=callback,
                blocksize=4000,
                latency='low'
            )

            with self._state_lock:
                self.stream = stream

            stream.start()

            while not self._stop_event.is_set():
                try:
                    data = self.audio_queue.get(timeout=0.10)
                except queue.Empty:
                    continue

                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result())
                    text = result.get("text", "").strip()
                    if text:
                        self.text_ready.emit(text)

            try:
                final_result = json.loads(recognizer.FinalResult())
                final_text = final_result.get("text", "").strip()
                if final_text:
                    self.text_ready.emit(final_text)
            except Exception:
                pass

        except Exception as e:
            if not self._stop_event.is_set():
                self.error.emit(str(e))
        finally:
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass

            with self._state_lock:
                if self.stream is stream:
                    self.stream = None
                self.is_running = False

            self.stopped.emit()

# =============================================
#  تابع ساخت آیکون پیشرفته PiP (با نمایش زبان و وضعیت ضبط)
# =============================================
def create_app_icon(width=64, height=64, recording=False, lang_badge=""):
    """ساخت آیکون میکروفون مدرن با حلقه وضعیت و نشانگر زبان"""
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    # حلقه بیرونی درخشان
    ring_rect = QRectF(2, 2, width - 4, height - 4)
    if recording:
        ring_pen = QPen(QColor(255, 82, 82), max(2.5, width * 0.06))
    else:
        ring_pen = QPen(QColor(56, 189, 248), max(2.0, width * 0.05))
    painter.setPen(ring_pen)
    painter.setBrush(QBrush(QColor(18, 22, 36, 245)))
    painter.drawEllipse(ring_rect)

    # دایره داخلی
    margin = max(5, int(width * 0.11))
    inner_color = QColor(220, 38, 38) if recording else QColor(37, 99, 235)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(inner_color))
    painter.drawEllipse(margin, margin, width - 2 * margin, height - 2 * margin)

    # بدنه میکروفون
    painter.setBrush(QBrush(QColor(255, 255, 255)))
    pen = QPen(QColor(255, 255, 255))
    pen.setWidth(max(2, int(width * 0.035)))
    painter.setPen(pen)
    rect_x = int(width * 0.36)
    rect_y = int(height * 0.22)
    rect_w = int(width * 0.28)
    rect_h = int(height * 0.34)
    painter.drawRoundedRect(rect_x, rect_y, rect_w, rect_h, 5, 5)

    # پایه میکروفون
    painter.drawLine(int(width * 0.5), int(height * 0.58), int(width * 0.5), int(height * 0.74))
    painter.drawArc(int(width * 0.33), int(height * 0.44), int(width * 0.34), int(height * 0.26), 180 * 16, 180 * 16)
    painter.drawLine(int(width * 0.38), int(height * 0.74), int(width * 0.62), int(height * 0.74))

    # نشانگر زبان کوچک گوشه پایین-راست (در سایزهای بزرگ‌تر از 36px)
    if lang_badge and width >= 36:
        badge_w = int(width * 0.38)
        badge_h = int(height * 0.26)
        bx = width - badge_w - 2
        by = height - badge_h - 2
        painter.setPen(QPen(QColor(255, 255, 255, 180), 1))
        painter.setBrush(QBrush(QColor(15, 23, 42, 240)))
        painter.drawRoundedRect(bx, by, badge_w, badge_h, 5, 5)
        font = QFont("Segoe UI", max(7, int(width * 0.14)), QFont.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(bx, by, badge_w, badge_h), Qt.AlignCenter, lang_badge.upper()[:2])

    painter.end()
    return pixmap

# =============================================
#  پنجره پیشرفته جزوه‌برداری و پژوهش (Notion / EndNote Style)
# =============================================
class StudyNotesDialog(QDialog):
    def __init__(self, parent_window):
        super().__init__(parent_window)
        self.parent_window = parent_window
        self.ui_lang = parent_window.ui_lang
        self.strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.setWindowTitle(self.strings['notes_dialog_title'])
        self.resize(980, 620)
        self.setLayoutDirection(Qt.RightToLeft if self.ui_lang == 'fa' else Qt.LeftToRight)
        self.setStyleSheet("""
            QDialog, QWidget { background: #141726; color: #ecf0f1; font-size: 13px; }
            QListWidget { background: #1c2036; color: #f5f6fa; border: 1px solid #384166; border-radius: 8px; padding: 4px; }
            QListWidget::item { padding: 8px; border-radius: 6px; margin-bottom: 2px; }
            QListWidget::item:selected { background: #2980b9; color: white; font-weight: bold; }
            QTextEdit, QLineEdit, QComboBox {
                background: #1c2036; color: #f5f6fa; border: 1px solid #384166; border-radius: 8px; padding: 7px;
            }
            QPushButton {
                background: #2c3e50; color: white; border-radius: 7px; padding: 7px 12px; font-weight: bold;
            }
            QPushButton:hover { background: #3b536b; }
        """)

        main_layout = QHBoxLayout(self)

        # ستون کناری: مباحث / پروژه‌ها (مثل Notion Sidebar)
        left_panel = QWidget()
        left_panel.setFixedWidth(250)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        lbl_topics = QLabel(self.strings['topics_header'])
        lbl_topics.setStyleSheet("font-weight: bold; font-size: 14px; color: #38bdf8;")
        left_layout.addWidget(lbl_topics)

        self.topics_list = QListWidget()
        self.topics_list.currentItemChanged.connect(self.on_topic_changed)
        left_layout.addWidget(self.topics_list)

        new_topic_row = QHBoxLayout()
        self.new_topic_input = QLineEdit()
        self.new_topic_input.setPlaceholderText(self.strings['new_topic_placeholder'])
        new_topic_row.addWidget(self.new_topic_input)

        add_topic_btn = QPushButton(self.strings['add_topic_btn'])
        add_topic_btn.setStyleSheet("background: #27ae60;")
        add_topic_btn.clicked.connect(self.create_topic)
        new_topic_row.addWidget(add_topic_btn)
        left_layout.addLayout(new_topic_row)

        del_topic_btn = QPushButton(self.strings['del_topic_btn'])
        del_topic_btn.setStyleSheet("background: #c0392b;")
        del_topic_btn.clicked.connect(self.delete_topic)
        left_layout.addWidget(del_topic_btn)

        main_layout.addWidget(left_panel)

        # ستون اصلی: محتوای مبحث، جستجو، بلوک‌ها و منابع EndNote
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # نوار جستجو
        search_bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(self.strings['search_notes_placeholder'])
        self.search_input.textChanged.connect(self.render_active_topic)
        search_bar.addWidget(self.search_input)
        right_layout.addLayout(search_bar)

        # نمایشگر ساختاریافته جزوه
        self.editor = QTextEdit()
        self.editor.setReadOnly(True)
        right_layout.addWidget(self.editor, 1)

        # فرم افزودن دستی/سریع بلوک جدید (یادداشت، تیتر، نقل‌قول، رفرنس EndNote)
        add_group = QFrame()
        add_group.setStyleSheet("QFrame { background: #1a1f34; border: 1px solid #384166; border-radius: 10px; padding: 6px; }")
        add_grid = QGridLayout(add_group)

        add_grid.addWidget(QLabel(self.strings['note_type_label']), 0, 0)
        self.block_type_combo = QComboBox()
        self.block_type_combo.addItem(self.strings['block_note'], "note")
        self.block_type_combo.addItem(self.strings['block_heading'], "heading")
        self.block_type_combo.addItem(self.strings['block_quote'], "quote")
        self.block_type_combo.addItem(self.strings['block_citation'], "citation")
        self.block_type_combo.addItem(self.strings['block_todo'], "todo")
        add_grid.addWidget(self.block_type_combo, 0, 1)

        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText(self.strings['tags_placeholder'])
        add_grid.addWidget(self.tags_input, 0, 2)

        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText(self.strings['source_placeholder'])
        add_grid.addWidget(self.source_input, 0, 3)

        self.entry_input = QLineEdit()
        self.entry_input.setPlaceholderText(self.strings['quick_note_placeholder'])
        self.entry_input.returnPressed.connect(self.add_manual_entry)
        add_grid.addWidget(self.entry_input, 1, 0, 1, 3)

        add_entry_btn = QPushButton(self.strings['add_entry_btn'])
        add_entry_btn.setStyleSheet("background: #2980b9;")
        add_entry_btn.clicked.connect(self.add_manual_entry)
        add_grid.addWidget(add_entry_btn, 1, 3)

        right_layout.addWidget(add_group)

        # دکمه‌های خروجی و مدیریت
        btn_row = QHBoxLayout()
        copy_all_btn = QPushButton(self.strings['copy_topic_btn'])
        copy_all_btn.clicked.connect(self.copy_all)
        btn_row.addWidget(copy_all_btn)

        save_md_btn = QPushButton(self.strings['export_md_btn'])
        save_md_btn.setStyleSheet("background: #27ae60;")
        save_md_btn.clicked.connect(self.save_to_markdown)
        btn_row.addWidget(save_md_btn)

        save_bib_btn = QPushButton(self.strings['export_bib_btn'])
        save_bib_btn.setStyleSheet("background: #8e44ad;")
        save_bib_btn.clicked.connect(self.export_bibtex)
        btn_row.addWidget(save_bib_btn)

        clear_btn = QPushButton(self.strings['clear_topic_btn'])
        clear_btn.setStyleSheet("background: #c0392b;")
        clear_btn.clicked.connect(self.clear_current_topic)
        btn_row.addWidget(clear_btn)

        btn_row.addStretch()
        close_btn = QPushButton(self.strings['close_btn'])
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        right_layout.addLayout(btn_row)

        main_layout.addWidget(right_panel, 1)
        self.populate_topics()

    def populate_topics(self):
        db = self.parent_window.notebooks_db
        active = db.get("active_topic")
        self.topics_list.blockSignals(True)
        self.topics_list.clear()
        for topic_name in db.get("topics", {}):
            count = len(db["topics"][topic_name])
            item = QListWidgetItem(f"{topic_name} ({count})")
            item.setData(Qt.UserRole, topic_name)
            self.topics_list.addItem(item)
            if topic_name == active:
                self.topics_list.setCurrentItem(item)
        if self.topics_list.currentRow() < 0 and self.topics_list.count() > 0:
            self.topics_list.setCurrentRow(0)
        self.topics_list.blockSignals(False)
        self.render_active_topic()

    def _current_topic_name(self):
        item = self.topics_list.currentItem()
        if item:
            return item.data(Qt.UserRole)
        return self.parent_window.notebooks_db.get("active_topic")

    def on_topic_changed(self, current, previous):
        if current:
            topic = current.data(Qt.UserRole)
            self.parent_window.notebooks_db["active_topic"] = topic
            save_notebooks_db(self.parent_window.notebooks_db)
            self.render_active_topic()

    def create_topic(self):
        name = self.new_topic_input.text().strip()
        if not name:
            return
        db = self.parent_window.notebooks_db
        db["topics"].setdefault(name, [])
        db["active_topic"] = name
        save_notebooks_db(db)
        self.new_topic_input.clear()
        self.populate_topics()

    def delete_topic(self):
        topic = self._current_topic_name()
        db = self.parent_window.notebooks_db
        if not topic or len(db["topics"]) <= 1:
            return
        db["topics"].pop(topic, None)
        db["active_topic"] = next(iter(db["topics"].keys()))
        save_notebooks_db(db)
        self.populate_topics()

    def add_manual_entry(self):
        text = self.entry_input.text().strip()
        if not text:
            return
        btype = self.block_type_combo.currentData()
        tags = self.tags_input.text().strip()
        source = self.source_input.text().strip()
        self.parent_window.append_notebook_entry(
            text=text, block_type=btype, tags=tags, source=source
        )
        self.entry_input.clear()
        self.populate_topics()

    def render_active_topic(self):
        topic = self._current_topic_name()
        db = self.parent_window.notebooks_db
        entries = db.get("topics", {}).get(topic, [])
        query = self.search_input.text().strip().lower()

        lines = [f"# {topic}\n"]
        for idx, item in enumerate(entries, 1):
            text = item.get("text", "")
            btype = item.get("type", "note")
            tags = item.get("tags", "")
            source = item.get("source", "")
            ts = item.get("time", "")
            haystack = f"{text} {tags} {source}".lower()
            if query and query not in haystack:
                continue

            meta_parts = [p for p in (ts, tags, f"Ref: {source}" if source else "") if p]
            meta_str = f"  `[{' | '.join(meta_parts)}]`" if meta_parts else ""

            if btype == "heading":
                lines.append(f"\n## 📌 {text}{meta_str}")
            elif btype == "quote":
                lines.append(f"> 💬 **{text}**{meta_str}")
            elif btype == "citation":
                lines.append(f"- 📖 **[Ref #{idx}]** {text}{meta_str}")
            elif btype == "todo":
                lines.append(f"- [ ] {text}{meta_str}")
            else:
                lines.append(f"- {text}{meta_str}")

        self.editor.setPlainText("\n".join(lines))

    def copy_all(self):
        QApplication.clipboard().setText(self.editor.toPlainText())
        QMessageBox.information(self, self.strings['copied_title'], self.strings['copied_msg'])

    def save_to_markdown(self):
        os.makedirs(NOTES_DIR, exist_ok=True)
        topic = self._current_topic_name() or "notes"
        safe_topic = re.sub(r'[^\w\-]+', '_', topic)
        default_name = os.path.join(NOTES_DIR, f"{safe_topic}_{datetime.now().strftime('%Y%m%d_%H%M')}.md")
        path, _ = QFileDialog.getSaveFileName(self, self.strings['export_md_btn'], default_name, "Markdown (*.md);;Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
            QMessageBox.information(self, self.strings['saved_title'], self.strings['saved_msg'].format(path=path))

    def export_bibtex(self):
        os.makedirs(NOTES_DIR, exist_ok=True)
        topic = self._current_topic_name() or "references"
        entries = self.parent_window.notebooks_db.get("topics", {}).get(topic, [])
        bib_items = []
        for idx, item in enumerate(entries, 1):
            if item.get("type") == "citation" or item.get("source"):
                title = item.get("text", "Untitled").replace("{", "").replace("}", "")
                author = item.get("source") or "Unknown Author"
                year = datetime.now().strftime("%Y")
                bib_items.append(
                    f"@misc{{ref_{idx}_{year},\n"
                    f"  author = {{{author}}},\n"
                    f"  title = {{{title}}},\n"
                    f"  year = {{{year}}},\n"
                    f"  note = {{{item.get('tags', '')}}}\n"
                    f"}}"
                )
        if not bib_items:
            bib_items.append("% No citations recorded in this topic yet.")
        default_name = os.path.join(NOTES_DIR, f"references_{datetime.now().strftime('%Y%m%d')}.bib")
        path, _ = QFileDialog.getSaveFileName(self, self.strings['export_bib_btn'], default_name, "BibTeX (*.bib);;Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n\n".join(bib_items))
            QMessageBox.information(self, self.strings['saved_title'], self.strings['saved_msg'].format(path=path))

    def clear_current_topic(self):
        topic = self._current_topic_name()
        if topic:
            self.parent_window.notebooks_db["topics"][topic] = []
            save_notebooks_db(self.parent_window.notebooks_db)
            self.populate_topics()

# =============================================
#  پنجره مدیریت ماکروها و اکشن‌های سیستم
# =============================================
class MacrosDialog(QDialog):
    def __init__(self, parent_window):
        super().__init__(parent_window)
        self.parent_window = parent_window
        self.ui_lang = parent_window.ui_lang
        self.strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.setWindowTitle(self.strings['macros_dialog_title'])
        self.resize(760, 480)
        self.setLayoutDirection(Qt.RightToLeft if self.ui_lang == 'fa' else Qt.LeftToRight)
        self.setStyleSheet("""
            QDialog, QWidget { background: #1a1a2e; color: #ecf0f1; font-size: 13px; }
            QLineEdit, QComboBox { background: #2c3e50; color: white; border: 1px solid #555; border-radius: 6px; padding: 6px; }
            QTableWidget { background: #20243a; color: #ecf0f1; border: 1px solid #444; }
            QHeaderView::section { background: #2c3e50; color: white; padding: 6px; }
            QPushButton { background: #2980b9; color: white; border-radius: 6px; padding: 7px 12px; font-weight: bold; }
            QPushButton:hover { background: #3498db; }
        """)
        layout = QVBoxLayout(self)

        info = QLabel(self.strings['macros_info'])
        info.setWordWrap(True)
        layout.addWidget(info)

        form = QHBoxLayout()
        self.phrase_input = QLineEdit()
        self.phrase_input.setPlaceholderText(self.strings['macro_phrase_ph'])
        form.addWidget(self.phrase_input)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["hotkey", "url", "command", "text"])
        form.addWidget(self.type_combo)

        self.value_input = QLineEdit()
        self.value_input.setPlaceholderText(self.strings['macro_val_ph'])
        form.addWidget(self.value_input)

        add_btn = QPushButton(self.strings['macro_add_btn'])
        add_btn.setStyleSheet("background: #27ae60;")
        add_btn.clicked.connect(self.add_or_update)
        form.addWidget(add_btn)
        layout.addLayout(form)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([
            self.strings['macro_col_phrase'],
            self.strings['macro_col_type'],
            self.strings['macro_col_val']
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        bottom = QHBoxLayout()
        del_btn = QPushButton(self.strings['macro_del_btn'])
        del_btn.setStyleSheet("background: #c0392b;")
        del_btn.clicked.connect(self.delete_selected)
        bottom.addWidget(del_btn)
        bottom.addStretch()
        close_btn = QPushButton(self.strings['close_btn'])
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)

        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(0)
        for phrase, cfg in sorted(self.parent_window.macros.items()):
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(phrase))
            self.table.setItem(r, 1, QTableWidgetItem(str(cfg.get("type", "text"))))
            self.table.setItem(r, 2, QTableWidgetItem(str(cfg.get("value", ""))))

    def add_or_update(self):
        phrase = self.phrase_input.text().strip()
        val = self.value_input.text().strip()
        if not phrase or not val:
            QMessageBox.warning(self, self.strings['error_title'], self.strings['macro_missing_err'])
            return
        self.parent_window.macros[phrase] = {"type": self.type_combo.currentText(), "value": val}
        save_macros_config(self.parent_window.macros)
        self.phrase_input.clear()
        self.value_input.clear()
        self.refresh_table()

    def delete_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return
        phrase = self.table.item(row, 0).text()
        self.parent_window.macros.pop(phrase, None)
        save_macros_config(self.parent_window.macros)
        self.refresh_table()

# =============================================
#  پنجره اصلی
# =============================================
class FloatingWindow(QWidget):
    hotkey_switch_requested = pyqtSignal()
    hotkey_start_requested = pyqtSignal()
    hotkey_stop_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.is_recording = False
        self.recognizer = None
        self._recognizer_cache = {}
        self.current_lang = 'fa'
        self.ui_lang = 'fa'
        self.timer_seconds = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self.on_timer_tick)
        self.timer_mode = "off"
        self.models = fallback_model_catalog()
        self.downloaders = {}
        self.is_online = False
        self.fetcher = None
        self.internet_worker = None
        self.model_loader = None
        self.model_importer = None
        self.model_wait_dialog = None
        self.model_manager_dialog = None
        self.drag_pos = None
        self._drag_start_global = None
        self._did_drag = False
        self.last_recognized_text = ""
        self.notebooks_db = load_notebooks_db(UI_STRINGS['fa']['default_topic'])
        self.macros = load_macros_config()

        self.settings = QSettings("MAADGH", "VoskSpeechToText")
        self.auto_type_enabled = self.settings.value("auto_type", True, type=bool)
        self.hover_expand_enabled = self.settings.value("hover_expand", False, type=bool)
        self.compact_mode = False
        self._collapse_timer = QTimer(self)
        self._collapse_timer.setSingleShot(True)
        self._collapse_timer.timeout.connect(self._collapse_if_pointer_left)
        self._cancel_model_load = False
        self.model_loading = False

        # اسپلش screen
        self.splash = QDialog(self)
        self.splash.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.splash.setStyleSheet("background: #1a1a2e; color: white; border-radius: 12px;")
        splash_layout = QVBoxLayout()
        splash_layout.addWidget(QLabel(UI_STRINGS['fa']['wait_title']))
        splash_layout.addWidget(QLabel(UI_STRINGS['fa']['wait_text']))
        self.splash.setLayout(splash_layout)
        self.splash.setFixedSize(300, 150)
        self.splash.show()

        self.init_ui()
        self.init_tray()
        self.hotkey_switch_requested.connect(self.switch_language)
        self.hotkey_start_requested.connect(self.start_recording)
        self.hotkey_stop_requested.connect(self.stop_recording)
        self.setup_hotkeys()

        self.is_online = False
        self.update_internet_status()
        self.refresh_language_list()
        self.check_internet_async()

        self.internet_timer = QTimer(self)
        self.internet_timer.timeout.connect(self.check_internet_async)
        self.internet_timer.start(10000)

        self.splash.accept()
        self.splash = None

    # =====================
    #  رابط کاربری بدون بیرون‌زدگی متن
    # =====================
    def init_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("""
            QWidget#main_container {
                background: rgba(18, 20, 32, 242);
                border-radius: 16px;
                border: 1px solid #444c6e;
            }
            QLabel {
                color: #eee;
                font-size: 13px;
                padding: 2px;
                background: transparent;
                border: none;
            }
            QPushButton {
                border-radius: 9px;
                font-size: 12px;
                font-weight: bold;
                padding: 6px 12px;
                color: white;
            }
            QPushButton#close_btn {
                background: transparent;
                color: #ff6b6b;
                border: none;
                font-size: 16px;
                border-radius: 10px;
                padding: 2px 6px;
            }
            QPushButton#close_btn:hover {
                background: #c0392b;
                color: white;
            }
            QPushButton#minimize_btn {
                background: transparent;
                color: #cbd5e1;
                border: none;
                font-size: 16px;
                padding: 2px 6px;
            }
            QPushButton#minimize_btn:hover {
                background: #334155;
                color: white;
            }
            QPushButton#timer_btn {
                background: #2c3e50;
                color: #ecf0f1;
                border: 1px solid #555;
                min-width: 28px;
                max-width: 28px;
                min-height: 28px;
                max-height: 28px;
                padding: 0px;
                font-size: 14px;
            }
            QPushButton#timer_btn:hover {
                background: #34495e;
            }
            QPushButton#record_btn {
                min-width: 96px;
                min-height: 36px;
                font-size: 13px;
                padding: 6px 14px;
                background: #2c3e50;
            }
            QPushButton#record_btn:hover {
                background: #34495e;
            }
            QComboBox {
                background: #252b42;
                color: #ecf0f1;
                border: 1px solid #4b5578;
                border-radius: 8px;
                padding: 5px 10px;
                min-height: 24px;
                font-size: 12px;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox QAbstractItemView {
                background: #252b42;
                color: #ecf0f1;
                selection-background-color: #3b82f6;
            }
            QCheckBox {
                color: #e2e8f0;
                font-size: 12px;
                spacing: 6px;
                padding: 2px 4px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 15px;
                height: 15px;
                border-radius: 4px;
                border: 1px solid #64748b;
                background: #1e293b;
            }
            QCheckBox::indicator:checked {
                background: #22c55e;
                border: 1px solid #22c55e;
            }
            QRadioButton {
                color: #e2e8f0;
                font-size: 12px;
                spacing: 5px;
                padding: 2px 4px;
                background: transparent;
            }
            QRadioButton::indicator {
                width: 14px;
                height: 14px;
                border-radius: 7px;
                border: 1px solid #64748b;
                background: #1e293b;
            }
            QRadioButton::indicator:checked {
                background: #22c55e;
                border: 1px solid #22c55e;
            }
            QPushButton#compact_button {
                background: rgba(15, 23, 42, 245);
                border: 2px solid #38bdf8;
                border-radius: 34px;
                padding: 2px;
            }
            QPushButton#compact_button:hover {
                background: rgba(30, 58, 138, 245);
                border: 2px solid #ffffff;
            }
            #title_bar {
                background: rgba(30, 35, 56, 220);
                border-radius: 14px 14px 0 0;
                padding: 2px 6px;
            }
        """)

        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])

        # کانتینر اصلی برای جلوگیری از تداخل استایل و محاسبه دقیق حاشیه
        self.main_container = QFrame(self)
        self.main_container.setObjectName("main_container")

        # نوار عنوان
        title_bar = QFrame()
        self.title_bar_widget = title_bar
        title_bar.setObjectName("title_bar")
        title_bar.setFixedHeight(36)
        title_bar_layout = QHBoxLayout(title_bar)
        title_bar_layout.setContentsMargins(10, 0, 10, 0)
        title_bar_layout.setSpacing(8)

        icon_label = QLabel()
        icon_label.setPixmap(create_app_icon(22, 22, recording=False))
        title_bar_layout.addWidget(icon_label)

        self.quick_title_hint = QLabel(strings['title_hint'])
        self.quick_title_hint.setStyleSheet("color: #cbd5e1; font-size: 11px;")
        title_bar_layout.addWidget(self.quick_title_hint)
        title_bar_layout.addStretch()

        self.internet_status_label = QLabel("🌐 " + strings['checking'])
        self.internet_status_label.setStyleSheet("color: #f1c40f; font-size: 11px;")
        title_bar_layout.addWidget(self.internet_status_label)

        self.minimize_btn = QPushButton("━")
        self.minimize_btn.setObjectName("minimize_btn")
        self.minimize_btn.setFixedSize(28, 28)
        self.minimize_btn.clicked.connect(self.minimize_to_tray)
        title_bar_layout.addWidget(self.minimize_btn)

        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("close_btn")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.clicked.connect(self.quit_app)
        title_bar_layout.addWidget(self.close_btn)

        title_bar.mousePressEvent = self.title_bar_mouse_press
        title_bar.mouseMoveEvent = self.title_bar_mouse_move

        # ردیف اول تنظیمات: انتخاب زبان تشخیص، زبان UI و ابزارها
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(8)

        self.lang_selector_label = QLabel(strings['lang_selector'])
        self.lang_selector_label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        row1_layout.addWidget(self.lang_selector_label)

        self.lang_selector = QComboBox()
        self.lang_selector.setMinimumWidth(190)
        self.lang_selector.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.lang_selector.currentIndexChanged.connect(self.on_language_selected)
        row1_layout.addWidget(self.lang_selector)

        self.ui_lang_label = QLabel(strings['ui_lang'])
        self.ui_lang_label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        row1_layout.addWidget(self.ui_lang_label)

        self.ui_lang_selector = QComboBox()
        self.ui_lang_selector.setMinimumWidth(95)
        self.ui_lang_selector.addItem(strings['persian'], "fa")
        self.ui_lang_selector.addItem(strings['english'], "en")
        self.ui_lang_selector.currentIndexChanged.connect(self.on_ui_language_changed)
        row1_layout.addWidget(self.ui_lang_selector)

        row1_layout.addStretch()

        self.manage_models_btn = QPushButton(strings['manage_models'])
        self.manage_models_btn.setStyleSheet("background: #2563eb;")
        self.manage_models_btn.clicked.connect(self.open_model_manager)
        row1_layout.addWidget(self.manage_models_btn)

        self.notes_btn = QPushButton(strings['notes_btn'])
        self.notes_btn.setStyleSheet("background: #0d9488;")
        self.notes_btn.clicked.connect(self.open_notes_dialog)
        row1_layout.addWidget(self.notes_btn)

        self.macros_btn = QPushButton(strings['macros_btn'])
        self.macros_btn.setStyleSheet("background: #7c3aed;")
        self.macros_btn.clicked.connect(self.open_macros_dialog)
        row1_layout.addWidget(self.macros_btn)

        # ردیف دوم تنظیمات: چک‌باکس‌ها با فضای کافی و بدون بیرون‌زدگی
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(14)

        self.auto_type_checkbox = QCheckBox(strings['auto_type'])
        self.auto_type_checkbox.setChecked(self.auto_type_enabled)
        self.auto_type_checkbox.toggled.connect(self.set_auto_type)
        row2_layout.addWidget(self.auto_type_checkbox)

        self.hover_expand_checkbox = QCheckBox(strings['hover_expand'])
        self.hover_expand_checkbox.setChecked(self.hover_expand_enabled)
        self.hover_expand_checkbox.toggled.connect(self.set_hover_expand)
        row2_layout.addWidget(self.hover_expand_checkbox)

        self.compact_mode_checkbox = QCheckBox(strings['compact_mode'])
        self.compact_mode_checkbox.setChecked(False)
        self.compact_mode_checkbox.toggled.connect(lambda checked: self.enter_compact_mode() if checked else self.expand_from_compact())
        row2_layout.addWidget(self.compact_mode_checkbox)

        row2_layout.addStretch()

        # کادر نمایش متن تشخیص داده‌شده
        self.text_label = QLabel(strings['record_start'])
        self.text_label.setWordWrap(True)
        self.text_label.setMinimumHeight(44)
        self.text_label.setStyleSheet("""
            background: rgba(15, 23, 42, 180);
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 8px 12px;
            font-size: 14px;
            color: #f8fafc;
        """)
        self.text_label.setAlignment(Qt.AlignCenter)

        # ردیف کنترل ضبط، سرچ و تایمر
        control_layout = QHBoxLayout()
        control_layout.setSpacing(10)

        self.record_btn = QPushButton(strings['start'])
        self.record_btn.setObjectName("record_btn")
        self.record_btn.clicked.connect(self.toggle_recording)
        control_layout.addWidget(self.record_btn)

        self.quick_search_btn = QPushButton(strings['quick_search_btn'])
        self.quick_search_btn.setMinimumHeight(36)
        self.quick_search_btn.setStyleSheet("background: #1d4ed8;")
        self.quick_search_btn.clicked.connect(self.search_last_or_clipboard)
        control_layout.addWidget(self.quick_search_btn)

        control_layout.addStretch()

        self.timer_frame = QFrame()
        self.timer_frame.setStyleSheet("QFrame { border: 1px solid #475569; border-radius: 9px; background: rgba(30, 41, 59, 150); }")
        timer_layout = QHBoxLayout(self.timer_frame)
        timer_layout.setSpacing(4)
        timer_layout.setContentsMargins(6, 3, 6, 3)
        self.timer_minus_btn = QPushButton("−")
        self.timer_minus_btn.setObjectName("timer_btn")
        self.timer_minus_btn.clicked.connect(lambda: self.adjust_timer(-5))
        timer_layout.addWidget(self.timer_minus_btn)
        self.timer_label = QLabel("00:00")
        self.timer_label.setStyleSheet("color: #facc15; font-size: 14px; font-weight: bold; min-width: 46px; border: none;")
        self.timer_label.setAlignment(Qt.AlignCenter)
        timer_layout.addWidget(self.timer_label)
        self.timer_plus_btn = QPushButton("+")
        self.timer_plus_btn.setObjectName("timer_btn")
        self.timer_plus_btn.clicked.connect(lambda: self.adjust_timer(5))
        timer_layout.addWidget(self.timer_plus_btn)
        control_layout.addWidget(self.timer_frame)

        self.mode_frame = QFrame()
        self.mode_frame.setStyleSheet("QFrame { border: 1px solid #475569; border-radius: 9px; background: rgba(30, 41, 59, 150); }")
        mode_layout = QHBoxLayout(self.mode_frame)
        mode_layout.setSpacing(8)
        mode_layout.setContentsMargins(8, 3, 8, 3)
        self.radio_off = QRadioButton(strings['mode_off'])
        self.radio_off.setChecked(True)
        self.radio_off.toggled.connect(lambda checked: checked and self.set_timer_mode("off"))
        mode_layout.addWidget(self.radio_off)
        self.radio_on = QRadioButton(strings['mode_on'])
        self.radio_on.toggled.connect(lambda checked: checked and self.set_timer_mode("on"))
        mode_layout.addWidget(self.radio_on)
        control_layout.addWidget(self.mode_frame)

        # نوار وضعیت و مدل‌ها
        self.status_label = QLabel(strings['status_timer_off'].format(mode=strings['mode_off'], lang="?"))
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.status_label.setAlignment(Qt.AlignCenter)

        self.debug_label = QLabel(strings['debug_empty'])
        self.debug_label.setWordWrap(True)
        self.debug_label.setStyleSheet("color: #64748b; font-size: 11px;")
        self.debug_label.setAlignment(Qt.AlignCenter)

        # Footer
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(2, 2, 2, 0)
        footer_layout.setSpacing(10)
        self.author_label = QLabel(strings['author'])
        self.author_label.setStyleSheet("color: #64748b; font-size: 11px;")
        footer_layout.addWidget(self.author_label)
        self.version_label = QLabel(strings['version'])
        self.version_label.setStyleSheet("color: #64748b; font-size: 11px;")
        footer_layout.addWidget(self.version_label)
        link_label = QLabel('<a href="https://github.com/mahanneman" style="color: #60a5fa; text-decoration: none;">GitHub</a>')
        link_label.setStyleSheet("font-size: 11px;")
        link_label.setOpenExternalLinks(True)
        footer_layout.addWidget(link_label)
        footer_layout.addStretch()

        # چیدمان داخل کانتینر اصلی
        container_layout = QVBoxLayout(self.main_container)
        container_layout.setContentsMargins(12, 8, 12, 8)
        container_layout.setSpacing(6)
        container_layout.addWidget(title_bar)
        container_layout.addLayout(row1_layout)
        container_layout.addLayout(row2_layout)
        container_layout.addWidget(self.text_label)
        container_layout.addLayout(control_layout)
        container_layout.addWidget(self.status_label)
        container_layout.addWidget(self.debug_label)
        container_layout.addLayout(footer_layout)

        # Compact floating-icon button (PiP Dock)
        self.compact_button = QPushButton(self)
        self.compact_button.setObjectName("compact_button")
        self.compact_button.setIcon(QIcon(create_app_icon(54, 54, recording=False, lang_badge=self.current_lang)))
        self.compact_button.setIconSize(QSize(54, 54))
        self.compact_button.setFixedSize(68, 68)
        self.compact_button.setToolTip(strings.get('compact_tooltip', strings['compact_mode']))
        self.compact_button.setContextMenuPolicy(Qt.CustomContextMenu)
        self.compact_button.customContextMenuRequested.connect(self.show_compact_menu)
        self.compact_button.mousePressEvent = self.compact_mouse_press
        self.compact_button.mouseMoveEvent = self.compact_mouse_move
        self.compact_button.mouseReleaseEvent = self.compact_mouse_release
        self.compact_button.mouseDoubleClickEvent = self.compact_mouse_double_click
        self.compact_button.hide()

        # چیدمان بیرونی پنجره
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(self.main_container)
        outer_layout.addWidget(self.compact_button, 0, Qt.AlignCenter)

        self.setMinimumWidth(860)
        self.adjustSize()
        self.apply_button_tooltips()
        self.apply_ui_direction()

    def _sync_compact_icon(self):
        if hasattr(self, 'compact_button'):
            badge = self.current_lang or ""
            self.compact_button.setIcon(QIcon(create_app_icon(54, 54, recording=self.is_recording, lang_badge=badge)))
            self.compact_button.setToolTip(self._compact_tooltip())
            if self.is_recording:
                self.compact_button.setStyleSheet("""
                    QPushButton#compact_button {
                        background: rgba(45, 12, 18, 245);
                        border: 2px solid #ef4444;
                        border-radius: 34px;
                        padding: 2px;
                    }
                """)
            else:
                self.compact_button.setStyleSheet("""
                    QPushButton#compact_button {
                        background: rgba(15, 23, 42, 245);
                        border: 2px solid #38bdf8;
                        border-radius: 34px;
                        padding: 2px;
                    }
                    QPushButton#compact_button:hover {
                        background: rgba(30, 58, 138, 245);
                        border: 2px solid #ffffff;
                    }
                """)

    def title_bar_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPos()

    def title_bar_mouse_move(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_pos is not None:
            self.move(self.pos() + event.globalPos() - self.drag_pos)
            self.drag_pos = event.globalPos()
            self._clamp_window_to_screen(self)
            event.accept()

    def apply_button_tooltips(self):
        if self.ui_lang == 'fa':
            tips = {
                self.record_btn: '<b>شروع / توقف</b><br>شروع یا توقف دریافت صدا و تبدیل گفتار به متن.',
                self.quick_search_btn: '<b>سرچ سریع</b><br>آخرین متن تشخیص‌داده‌شده یا کلیپ‌بورد را در مرورگر جستجو می‌کند.',
                self.notes_btn: '<b>جزوه و پژوهش</b><br>فضای کار یادداشت‌برداری شبیه Notion و مدیریت منابع شبیه EndNote.',
                self.macros_btn: '<b>ماکروها</b><br>تعریف فرمان صوتی برای باز کردن لینک، اجرای دستور سیستم یا شورتکات.',
                self.timer_minus_btn: '<b>کاهش زمان</b><br>۵ ثانیه از تایمر کم می‌کند.',
                self.timer_plus_btn: '<b>افزایش زمان</b><br>۵ ثانیه به تایمر اضافه می‌کند.',
                self.manage_models_btn: '<b>مدیریت مدل‌ها</b><br>دانلود، افزودن و حذف مدل‌های Vosk.',
                self.minimize_btn: '<b>آیکون شناور</b><br>پنجره را به یک آیکون کوچک PiP تبدیل می‌کند.',
                self.close_btn: '<b>بستن</b><br>خروج کامل از برنامه.',
                self.compact_mode_checkbox: '<b>حالت آیکون شناور</b><br>پنجره کوچک شناور را فعال یا غیرفعال می‌کند.',
                self.hover_expand_checkbox: '<b>باز شدن با ماوس</b><br>وقتی روی آیکون شناور بروید، پنجره باز می‌شود.',
                self.auto_type_checkbox: '<b>تایپ خودکار</b><br>اگر خاموش باشد، متن فقط در کلیپ‌بورد قرار می‌گیرد.'
            }
        else:
            tips = {
                self.record_btn: '<b>Start / Stop</b><br>Start or stop microphone speech recognition.',
                self.quick_search_btn: '<b>Quick Search</b><br>Search the last recognized phrase or clipboard in browser.',
                self.notes_btn: '<b>Study & Research Notes</b><br>Notion-style topic notes & EndNote-style references.',
                self.macros_btn: '<b>Macros</b><br>Configure voice macros for URLs, system commands, or hotkeys.',
                self.timer_minus_btn: '<b>Decrease timer</b><br>Subtracts 5 seconds.',
                self.timer_plus_btn: '<b>Increase timer</b><br>Adds 5 seconds.',
                self.manage_models_btn: '<b>Model Manager</b><br>Download, add or delete Vosk models.',
                self.minimize_btn: '<b>Floating icon</b><br>Turn the window into a compact floating PiP dock.',
                self.close_btn: '<b>Close</b><br>Exit the application.',
                self.compact_mode_checkbox: '<b>Floating icon mode</b><br>Enable or disable the compact floating widget.',
                self.hover_expand_checkbox: '<b>Expand on hover</b><br>Open the window when hovering over the floating icon.',
                self.auto_type_checkbox: '<b>Auto type</b><br>If disabled, recognized text is copied to clipboard only.'
            }
        for widget, tip in tips.items():
            widget.setToolTip(tip)
        self.compact_button.setToolTip(self._compact_tooltip())

    def apply_ui_direction(self):
        direction = Qt.RightToLeft if self.ui_lang == 'fa' else Qt.LeftToRight
        self.setLayoutDirection(direction)
        self.main_container.setLayoutDirection(direction)
        for w in (self.text_label, self.status_label, self.debug_label):
            w.setAlignment(Qt.AlignCenter)
        self.lang_selector.setLayoutDirection(Qt.LeftToRight)
        self.ui_lang_selector.setLayoutDirection(Qt.LeftToRight)
        if not self.compact_mode:
            self.adjustSize()
            self._clamp_window_to_screen(self)

    def on_ui_language_changed(self, index):
        lang_code = self.ui_lang_selector.itemData(index)
        if not lang_code or lang_code == self.ui_lang:
            return
        self.ui_lang = lang_code
        self.update_ui_texts()
        self.apply_ui_direction()

    def update_ui_texts(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.lang_selector_label.setText(strings['lang_selector'])
        self.ui_lang_label.setText(strings['ui_lang'])
        self.manage_models_btn.setText(strings['manage_models'])
        if hasattr(self, 'notes_btn'):
            self.notes_btn.setText(strings['notes_btn'])
        if hasattr(self, 'macros_btn'):
            self.macros_btn.setText(strings['macros_btn'])
        if hasattr(self, 'quick_search_btn'):
            self.quick_search_btn.setText(strings['quick_search_btn'])
        if hasattr(self, 'quick_title_hint'):
            self.quick_title_hint.setText(strings['title_hint'])
        self.auto_type_checkbox.setText(strings['auto_type'])
        self.hover_expand_checkbox.setText(strings['hover_expand'])
        if hasattr(self, 'compact_mode_checkbox'):
            self.compact_mode_checkbox.setText(strings['compact_mode'])
        if hasattr(self, 'author_label'):
            self.author_label.setText(strings['author'])
        if hasattr(self, 'version_label'):
            self.version_label.setText(strings['version'])
        self.setWindowTitle(strings['app_title'])
        self.record_btn.setText(strings['stop'] if self.is_recording else strings['start'])
        self.record_btn.setStyleSheet('background: #dc2626; color:white;' if self.is_recording else 'background:#2c3e50;color:white;')
        self.radio_off.setText(strings['mode_off'])
        self.radio_on.setText(strings['mode_on'])
        if self.lang_selector.count() == 0:
            self.text_label.setText(strings['no_model'])
        elif self.is_recording:
            self.text_label.setText(strings['recording'])
        else:
            self.text_label.setText(strings['record_start'])
        self.ui_lang_selector.blockSignals(True)
        self.ui_lang_selector.clear()
        self.ui_lang_selector.addItem(strings['persian'], 'fa')
        self.ui_lang_selector.addItem(strings['english'], 'en')
        idx = self.ui_lang_selector.findData(self.ui_lang)
        if idx >= 0:
            self.ui_lang_selector.setCurrentIndex(idx)
        self.ui_lang_selector.blockSignals(False)
        if hasattr(self, 'compact_button'):
            self.compact_button.setToolTip(self._compact_tooltip())
        if hasattr(self, 'tray_show_action'):
            self.tray_show_action.setText(strings['tray_show'])
            self.tray_quit_action.setText(strings['tray_quit'])
            self.tray_compact_action.setText(strings['compact_mode'])
            self.tray_hover_action.setText(strings['hover_expand'])
            self.tray_auto_type_action.setText(strings['auto_type'])
        self.apply_button_tooltips()
        self.refresh_language_list()
        self.update_status_label()
        self.update_debug_label()
        self.update_internet_status()
        self.apply_ui_direction()

    def update_debug_label(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        installed = scan_installed_models()
        if installed:
            names = [m['name'] for m in installed.values()]
            self.debug_label.setText(strings['debug_label'].format(list=', '.join(names)))
        else:
            self.debug_label.setText(strings['debug_empty'])

    def update_internet_status(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        status = strings['online'] if self.is_online else strings['offline']
        self.internet_status_label.setText(strings['internet_status'].format(status=status))
        self.internet_status_label.setStyleSheet(f"color: {'#22c55e' if self.is_online else '#ef4444'}; font-size:11px;")

    def check_internet_async(self):
        if self.internet_worker and self.internet_worker.isRunning():
            return
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.internet_status_label.setText(strings['internet_status'].format(status=strings['checking']))
        self.internet_status_label.setStyleSheet("color:#facc15; font-size:11px;")
        self.internet_worker = InternetCheckWorker(self)
        self.internet_worker.checked.connect(self._internet_checked)
        self.internet_worker.start()

    def _internet_checked(self, online):
        was_online = self.is_online
        self.is_online = bool(online)
        self.update_internet_status()
        if hasattr(self, 'manager_internet_label') and self.manager_internet_label:
            strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
            status = strings['online'] if self.is_online else strings['offline']
            self.manager_internet_label.setText(strings['internet_status'].format(status=status))
            self.manager_internet_label.setStyleSheet(f"color: {'#22c55e' if self.is_online else '#ef4444'};")
        if self.is_online and not was_online:
            self.fetch_models_from_server()

    def fetch_models_from_server(self):
        if self.fetcher and self.fetcher.isRunning():
            return
        self.fetcher = ModelFetcher()
        self.fetcher.finished.connect(self.on_models_fetched)
        self.fetcher.error.connect(self.on_fetch_error)
        self.fetcher.start()

    def _merge_installed_into_catalog(self):
        installed = scan_installed_models()
        for name, meta in installed.items():
            if name not in self.models:
                self.models[name] = {
                    'name': name, 'url': '', 'size': '?', 'size_bytes': 0,
                    'wer': '', 'notes': 'Local model', 'license': '', 'lang': meta['lang'],
                    'downloaded': True
                }
            else:
                self.models[name]['downloaded'] = True
        for name, info in self.models.items():
            info['downloaded'] = name in installed

    def on_models_fetched(self, models):
        self.models = models or fallback_model_catalog()
        self._merge_installed_into_catalog()
        self.is_online = True
        self.refresh_language_list()
        self.update_internet_status()
        if hasattr(self, 'models_table') and self.models_table:
            self.populate_models_table()

    def on_fetch_error(self, error):
        if not self.models:
            self.models = fallback_model_catalog()
        self._merge_installed_into_catalog()
        self.refresh_language_list()
        if hasattr(self, 'models_table') and self.models_table:
            self.populate_models_table()

    def refresh_language_list(self):
        installed = scan_installed_models()
        current = self.current_lang
        by_lang = {}
        for meta in installed.values():
            by_lang.setdefault(meta['lang'], []).append(meta)

        self.lang_selector.blockSignals(True)
        self.lang_selector.clear()
        for lang in sorted(by_lang):
            choices = sorted(by_lang[lang], key=lambda m: (('small' in m['name'] or 'nano' in m['name']), m['name']))
            chosen = choices[0]
            fa, en = LANGUAGE_NAMES.get(lang, (lang, lang))
            display = fa if self.ui_lang == 'fa' else en
            self.lang_selector.addItem(f'{display} — {chosen["name"]}', lang)

        idx = self.lang_selector.findData(current)
        if idx < 0 and self.lang_selector.count() > 0:
            idx = 0
        if idx >= 0:
            self.lang_selector.setCurrentIndex(idx)
            self.current_lang = self.lang_selector.itemData(idx)
        else:
            self.current_lang = None
            strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
            self.text_label.setText(strings['no_model'])
        self.lang_selector.blockSignals(False)
        self._sync_compact_icon()
        self._merge_installed_into_catalog()
        self.update_debug_label()
        self.update_status_label()

    def on_language_selected(self, index):
        if index < 0:
            return
        lang_code = self.lang_selector.itemData(index)
        if not lang_code or lang_code == self.current_lang:
            return
        was_recording = self.is_recording
        if was_recording:
            self.stop_recording()
        self.current_lang = lang_code
        self.recognizer = self._recognizer_cache.get(lang_code)
        self._sync_compact_icon()
        self.update_status_label()
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['lang_changed'].format(name=self.lang_selector.currentText()))
        if was_recording:
            QTimer.singleShot(120, self.start_recording)

    def setup_hotkeys(self):
        try:
            keyboard.add_hotkey('ctrl+shift+l', self.toggle_language_hotkey, suppress=False)
            keyboard.add_hotkey('ctrl+shift+s', self.start_hotkey, suppress=False)
            keyboard.add_hotkey('ctrl+shift+x', self.stop_hotkey, suppress=False)
        except Exception as e:
            self.text_label.setText(f'❌ Hotkey error: {e}') if hasattr(self, 'text_label') else None

    def toggle_language_hotkey(self):
        self.hotkey_switch_requested.emit()

    def start_hotkey(self):
        self.hotkey_start_requested.emit()

    def stop_hotkey(self):
        self.hotkey_stop_requested.emit()

    def switch_language(self):
        if self.lang_selector.count() == 0:
            return
        current_idx = self.lang_selector.currentIndex()
        next_idx = (current_idx + 1) % self.lang_selector.count()
        self.lang_selector.setCurrentIndex(next_idx)

    def _switch_to_lang_code(self, target_lang):
        for i in range(self.lang_selector.count()):
            if self.lang_selector.itemData(i) == target_lang:
                self.lang_selector.setCurrentIndex(i)
                return True
        return False

    def adjust_timer(self, delta):
        self.timer_seconds = max(0, self.timer_seconds + delta)
        self.update_timer_display()
        if self.timer_seconds == 0:
            self.stop_timer()
        elif (self.timer_mode == "on" and not self.is_recording) or (self.timer_mode == "off" and self.is_recording):
            self.start_timer()
        self.update_status_label()

    def update_timer_display(self):
        self.timer_label.setText(self.format_time(self.timer_seconds))

    def format_time(self, seconds):
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def set_timer_mode(self, mode):
        self.timer_mode = mode
        if self.timer_seconds > 0:
            should_run = (mode == "on" and not self.is_recording) or (mode == "off" and self.is_recording)
            if should_run:
                self.start_timer()
            else:
                self.stop_timer()
        self.update_status_label()

    def update_status_label(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        mode_text = strings['mode_off'] if self.timer_mode == 'off' else strings['mode_on']
        lang_text = self.lang_selector.currentText() if self.lang_selector.count() else '?'
        key = 'status_timer_on' if self.timer_seconds > 0 else 'status_timer_off'
        values = {'mode': mode_text, 'lang': lang_text, 'time': self.format_time(self.timer_seconds)}
        self.status_label.setText(strings[key].format(**values))

    def start_timer(self):
        if self.timer_seconds > 0:
            self.timer.start(1000)

    def stop_timer(self):
        self.timer.stop()

    def on_timer_tick(self):
        if self.timer_seconds > 0:
            self.timer_seconds -= 1
            self.update_timer_display()
            if self.timer_seconds == 0:
                self.execute_timer_action()
        else:
            self.stop_timer()

    def execute_timer_action(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        if self.timer_mode == "off":
            if self.is_recording:
                self.stop_recording()
                self.status_label.setText(strings['timer_action_off'])
            else:
                self.status_label.setText(strings['timer_action_off_already'])
        else:
            if not self.is_recording:
                self.start_recording()
                self.status_label.setText(strings['timer_action_on'])
            else:
                self.status_label.setText(strings['timer_action_on_already'])
        self.timer_seconds = 0
        self.update_timer_display()
        self.update_status_label()

    def toggle_recording(self):
        if self.is_recording or self.model_loading or (
            self.model_loader and self.model_loader.isRunning()
        ):
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        if self.is_recording or self.model_loading:
            return

        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        if not self.current_lang or not find_model_path(self.current_lang):
            self.text_label.setText(strings['no_model'])
            self.refresh_language_list()
            return

        self._cancel_model_load = False
        self.is_recording = True
        self.model_loading = True
        self._sync_compact_icon()
        self.record_btn.setText(strings['stop'])
        self.record_btn.setStyleSheet('background:#dc2626;color:white;')
        self.text_label.setText(strings['wait_text'])

        try:
            cached = self._recognizer_cache.get(self.current_lang)
            if cached and cached.model is not None and os.path.isdir(cached.model_path):
                self.recognizer = cached
                self.model_loading = False
                self._finish_start_recording()
                return

            self.recognizer = SpeechRecognizer(self.current_lang)
            self._recognizer_cache[self.current_lang] = self.recognizer
            self.recognizer.text_ready.connect(self.update_text)
            self.recognizer.error.connect(self.on_recognizer_error)
            self.recognizer.stopped.connect(self.on_recognizer_stopped)

            self.model_loader = ModelLoadWorker(self.recognizer.model_path)
            self.model_loader.loaded.connect(self._model_loaded)
            self.model_loader.failed.connect(self._model_load_failed)
            self.model_loader.finished.connect(self._model_loader_finished)
            self.model_loader.start()

        except Exception as e:
            self.model_loading = False
            self.is_recording = False
            self._sync_compact_icon()
            self.record_btn.setText(strings['start'])
            self.record_btn.setStyleSheet("background:#2c3e50;color:white;")
            self.text_label.setText(f'❌ {e}')

    def _model_loaded(self, model):
        if self._cancel_model_load or not self.is_recording:
            return
        if not self.recognizer:
            return
        self.recognizer.model = model
        self.model_loading = False
        self._finish_start_recording()

    def _model_load_failed(self, error):
        if self._cancel_model_load:
            return
        self.model_loading = False
        self.is_recording = False
        self._sync_compact_icon()
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.record_btn.setText(strings['start'])
        self.record_btn.setStyleSheet("background:#2c3e50;color:white;")
        self.text_label.setText(f'❌ {error}')
        self.update_status_label()

    def _model_loader_finished(self):
        sender = self.sender()
        if sender is self.model_loader:
            self.model_loading = False
            self.model_loader = None

    def _finish_start_recording(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        try:
            if self._cancel_model_load or not self.is_recording:
                return

            self.recognizer.start()
            if not self.recognizer.is_running:
                raise RuntimeError('Recognizer did not start')

            self.model_loading = False
            self.is_recording = True
            self._sync_compact_icon()
            self.record_btn.setText(strings['stop'])
            self.record_btn.setStyleSheet('background:#dc2626;color:white;')
            self.text_label.setText(strings['recording'])

            if self.timer_seconds > 0 and self.timer_mode == 'off':
                self.start_timer()

        except Exception as e:
            self.model_loading = False
            self.is_recording = False
            self._sync_compact_icon()
            self.record_btn.setText(strings['start'])
            self.record_btn.setStyleSheet("background:#2c3e50;color:white;")
            self.text_label.setText(f'❌ {e}')

    def on_recognizer_error(self, error):
        self.model_loading = False
        self.is_recording = False
        self._sync_compact_icon()
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.record_btn.setText(strings['start'])
        self.record_btn.setStyleSheet("background: #2c3e50; color: white;")
        self.text_label.setText(f'❌ Audio/recognition error: {error}')
        self.update_status_label()

    def on_recognizer_stopped(self):
        if self.recognizer and self.recognizer.is_running:
            return
        if self.is_recording:
            self.is_recording = False
            self.model_loading = False
            self._sync_compact_icon()
            strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
            self.record_btn.setText(strings['start'])
            self.record_btn.setStyleSheet("background: #2c3e50; color: white;")
            self.update_status_label()

    def stop_recording(self):
        if not self.is_recording and not self.model_loading and not (
            self.model_loader and self.model_loader.isRunning()
        ):
            return

        self._cancel_model_load = True
        self.model_loading = False
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])

        if self.model_loader and self.model_loader.isRunning():
            self.model_loader.requestInterruption()
        if self.recognizer:
            self.recognizer.stop()

        self.is_recording = False
        self._sync_compact_icon()
        self.record_btn.setText(strings['start'])
        self.record_btn.setStyleSheet("background: #2c3e50; color: white;")
        self.text_label.setText(strings['stopped'])
        self.stop_timer()

        if self.timer_seconds > 0 and self.timer_mode == "on":
            self.start_timer()

    def set_auto_type(self, enabled):
        self.auto_type_enabled = bool(enabled)
        self.settings.setValue("auto_type", self.auto_type_enabled)
        if hasattr(self, 'tray_auto_type_action'):
            self.tray_auto_type_action.setChecked(self.auto_type_enabled)
        if hasattr(self, 'auto_type_checkbox') and self.auto_type_checkbox.isChecked() != self.auto_type_enabled:
            self.auto_type_checkbox.blockSignals(True)
            self.auto_type_checkbox.setChecked(self.auto_type_enabled)
            self.auto_type_checkbox.blockSignals(False)

    def set_hover_expand(self, enabled):
        self.hover_expand_enabled = bool(enabled)
        self.settings.setValue("hover_expand", self.hover_expand_enabled)
        if hasattr(self, 'tray_hover_action'):
            self.tray_hover_action.setChecked(self.hover_expand_enabled)
        if hasattr(self, 'hover_expand_checkbox') and self.hover_expand_checkbox.isChecked() != self.hover_expand_enabled:
            self.hover_expand_checkbox.blockSignals(True)
            self.hover_expand_checkbox.setChecked(self.hover_expand_enabled)
            self.hover_expand_checkbox.blockSignals(False)
        if not self.hover_expand_enabled:
            self._collapse_timer.stop()

    def compact_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPos()
            self._drag_start_global = event.globalPos()
            self._did_drag = False
        event.accept()

    def compact_mouse_move(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_pos is not None:
            if self._drag_start_global is not None:
                if (event.globalPos() - self._drag_start_global).manhattanLength() > 5:
                    self._did_drag = True
            self.move(self.pos() + event.globalPos() - self.drag_pos)
            self.drag_pos = event.globalPos()
            self._clamp_window_to_screen(self)
        event.accept()

    def compact_mouse_release(self, event):
        was_drag = self._did_drag
        self.drag_pos = None
        self._drag_start_global = None
        self._did_drag = False
        if event.button() == Qt.LeftButton and not was_drag:
            self.expand_from_compact()
        event.accept()

    def compact_mouse_double_click(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_recording()
        event.accept()

    def enterEvent(self, event):
        if self.compact_mode and self.hover_expand_enabled:
            self._collapse_timer.stop()
            self.expand_from_compact()
        super().enterEvent(event)

    def leaveEvent(self, event):
        super().leaveEvent(event)

    def _collapse_if_pointer_left(self):
        return

    def _screen_for_point(self, point):
        screen = QApplication.screenAt(point)
        if screen is None:
            screen = QApplication.primaryScreen()
        return screen

    def _clamp_window_to_screen(self, widget=None):
        widget = widget or self
        center = widget.frameGeometry().center()
        screen = self._screen_for_point(center)
        if screen is None:
            return
        area = screen.availableGeometry()
        x = max(area.left(), min(widget.x(), area.right() - widget.width() + 1))
        y = max(area.top(), min(widget.y(), area.bottom() - widget.height() + 1))
        widget.move(x, y)

    def enter_compact_mode(self):
        if self.compact_mode:
            return

        normal_center = self.frameGeometry().center()
        self.compact_mode = True
        self._collapse_timer.stop()
        self._sync_compact_icon()

        self.main_container.hide()
        self.compact_button.show()
        self.setFixedSize(76, 76)
        self.move(normal_center.x() - 38, normal_center.y() - 38)
        self._clamp_window_to_screen(self)
        if hasattr(self, 'tray_compact_action'):
            self.tray_compact_action.setChecked(True)
        if hasattr(self, 'compact_mode_checkbox'):
            self.compact_mode_checkbox.blockSignals(True)
            self.compact_mode_checkbox.setChecked(True)
            self.compact_mode_checkbox.blockSignals(False)

    def expand_from_compact(self):
        if not self.compact_mode:
            return

        center = self.frameGeometry().center()
        self.compact_mode = False
        self.compact_button.hide()
        if hasattr(self, 'tray_compact_action'):
            self.tray_compact_action.setChecked(False)

        self.main_container.show()
        self.setMaximumSize(16777215, 16777215)
        self.setMinimumWidth(860)
        self.adjustSize()
        self.move(center.x() - self.width() // 2, center.y() - self.height() // 2)
        self._clamp_window_to_screen(self)
        if hasattr(self, 'compact_mode_checkbox'):
            self.compact_mode_checkbox.blockSignals(True)
            self.compact_mode_checkbox.setChecked(False)
            self.compact_mode_checkbox.blockSignals(False)

    def _compact_tooltip(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        state = ("🔴 ضبط فعال" if self.is_recording else "⚪ آماده") if self.ui_lang == 'fa' else ("🔴 Recording" if self.is_recording else "⚪ Ready")
        lang = (self.current_lang or "-").upper()
        base = strings.get('compact_tooltip', '')
        return f"{base}<br><b>[{state} | {lang}]</b>"

    def show_compact_menu(self, pos):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        menu = QMenu(self)
        expand_action = QAction(strings['expand_window'], self)
        expand_action.triggered.connect(self.expand_from_compact)
        menu.addAction(expand_action)

        rec_label = strings['stop'] if self.is_recording else strings['start']
        rec_action = QAction(rec_label, self)
        rec_action.triggered.connect(self.toggle_recording)
        menu.addAction(rec_action)

        switch_lang_action = QAction(strings['switch_lang_menu'], self)
        switch_lang_action.triggered.connect(self.switch_language)
        menu.addAction(switch_lang_action)

        notes_action = QAction(strings['notes_btn'], self)
        notes_action.triggered.connect(self.open_notes_dialog)
        menu.addAction(notes_action)

        hover_action = QAction(strings['hover_expand'], self)
        hover_action.setCheckable(True)
        hover_action.setChecked(self.hover_expand_enabled)
        hover_action.triggered.connect(self.set_hover_expand)
        menu.addAction(hover_action)

        type_action = QAction(strings['auto_type'], self)
        type_action.setCheckable(True)
        type_action.setChecked(self.auto_type_enabled)
        type_action.triggered.connect(self.set_auto_type)
        menu.addAction(type_action)

        menu.addSeparator()
        quit_action = QAction(strings['tray_quit'], self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)
        menu.exec_(self.compact_button.mapToGlobal(pos))

    def append_notebook_entry(self, text, block_type="note", tags="", source="", topic=None):
        target_topic = topic or self.notebooks_db.get("active_topic") or UI_STRINGS[self.ui_lang]['default_topic']
        self.notebooks_db["topics"].setdefault(target_topic, [])
        self.notebooks_db["active_topic"] = target_topic
        self.notebooks_db["topics"][target_topic].append({
            "type": block_type,
            "text": text,
            "tags": tags,
            "source": source,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        save_notebooks_db(self.notebooks_db)

    def open_notes_dialog(self):
        dlg = StudyNotesDialog(self)
        dlg.exec_()

    def open_macros_dialog(self):
        dlg = MacrosDialog(self)
        dlg.exec_()

    def _web_search(self, query):
        q = (query or "").strip()
        if not q:
            return
        QApplication.clipboard().setText(q)
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(q)}")
        self.text_label.setText(f"🔎 {q}")

    def search_last_or_clipboard(self):
        q = self.last_recognized_text.strip() or QApplication.clipboard().text().strip()
        if q:
            self._web_search(q)

    def _run_macro_action(self, phrase, cfg):
        mtype = cfg.get("type", "text")
        val = cfg.get("value", "")
        if mtype == "url" and val:
            webbrowser.open(val)
            self.text_label.setText(f"🌐 {phrase}")
        elif mtype == "command" and val:
            try:
                subprocess.Popen(val, shell=True)
                self.text_label.setText(f"⚙️ {phrase}")
            except Exception as e:
                self.text_label.setText(f"❌ {e}")
        elif mtype == "hotkey" and val:
            try:
                keyboard.press_and_release(val)
                self.text_label.setText(f"⌨️ {phrase}")
            except Exception as e:
                self.text_label.setText(f"❌ {e}")
        elif mtype == "text" and val:
            self._emit_or_type_text(val)
            self.text_label.setText(f"📝 {phrase}")

    def execute_command(self, text):
        text_lower = text.lower().strip()
        text_clean = text.strip()
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])

        # 1) ماکروهای سفارشی
        for phrase, cfg in self.macros.items():
            if phrase.lower() in text_lower or phrase in text_clean:
                self._run_macro_action(phrase, cfg)
                return True

        # 2) سرچ صوتی
        for prefix in ("جستجو کن ", "سرچ کن ", "بگرد دنبال ", "search ", "google "):
            if text_lower.startswith(prefix):
                query = text_clean[len(prefix):].strip()
                if query:
                    self._web_search(query)
                    return True

        # 3) تغییر مبحث فعال جزوه با صدا (Notion style)
        for prefix in ("مبحث جدید ", "فصل جدید ", "topic "):
            if text_lower.startswith(prefix):
                topic_name = text_clean[len(prefix):].strip()
                if topic_name:
                    self.notebooks_db["topics"].setdefault(topic_name, [])
                    self.notebooks_db["active_topic"] = topic_name
                    save_notebooks_db(self.notebooks_db)
                    self.text_label.setText(f"📚 {topic_name}")
                    return True

        # 4) ثبت منبع / رفرنس صوتی (EndNote style)
        for prefix in ("منبع ", "رفرنس ", "citation "):
            if text_lower.startswith(prefix):
                cite_body = text_clean[len(prefix):].strip()
                if cite_body:
                    self.append_notebook_entry(cite_body, block_type="citation", source=cite_body)
                    QApplication.clipboard().setText(cite_body)
                    self.text_label.setText(f"📖 [{self.notebooks_db.get('active_topic')}] {cite_body}")
                    return True

        # 5) ثبت نکته کلیدی / نقل قول صوتی
        for prefix in ("نکته مهم ", "نقل قول ", "quote "):
            if text_lower.startswith(prefix):
                quote_body = text_clean[len(prefix):].strip()
                if quote_body:
                    self.append_notebook_entry(quote_body, block_type="quote")
                    QApplication.clipboard().setText(quote_body)
                    self.text_label.setText(f"💬 [{self.notebooks_db.get('active_topic')}] {quote_body}")
                    return True

        # 6) نوت‌برداری در مبحث فعال جزوه
        for prefix in ("یادداشت کن ", "نوت ", "جزوه ", "note "):
            if text_lower.startswith(prefix):
                note_body = text_clean[len(prefix):].strip()
                if note_body:
                    self.append_notebook_entry(note_body, block_type="note")
                    QApplication.clipboard().setText(note_body)
                    self.text_label.setText(f"📓 [{self.notebooks_db.get('active_topic')}] {note_body}")
                    return True

        # 7) نگارش و نشانه‌گذاری
        punctuation_map = {
            "نقطه": ".",
            "ویرگول": "،",
            "کاما": "،",
            "علامت سوال": "؟",
            "علامت تعجب": "!",
            "دونقطه": ":",
            "خط جدید": "\n",
            "پاراگراف بعد": "\n\n",
            "بولت": "\n• ",
            "period": ".",
            "comma": ",",
            "question mark": "?",
            "exclamation mark": "!",
            "new paragraph": "\n\n",
            "bullet": "\n• ",
        }
        if text_clean in punctuation_map or text_lower in punctuation_map:
            symbol = punctuation_map.get(text_clean) or punctuation_map[text_lower]
            self._emit_or_type_text(symbol, add_space=False)
            self.text_label.setText(f"✍️ {symbol!r}")
            return True

        # 8) تغییر زبان سریع با صدا
        if self.current_lang == 'fa':
            if any(x in text_clean for x in ["تغییر انگلیسی", "انگلیسی کن", "برو انگلیسی"]) or \
               any(x in text_lower for x in ["change english", "switch to english", "english please"]):
                self._switch_to_lang_code('en')
                self.text_label.setText(strings['cmd_lang_en'])
                return True
        if self.current_lang == 'en':
            if any(x in text_lower for x in [
                "persian", "farsi", "persian change", "farsi change",
                "change to persian", "change to farsi",
                "switch to persian", "switch to farsi", "go persian"
            ]):
                self._switch_to_lang_code('fa')
                self.text_label.setText(strings['cmd_lang_fa'])
                return True

        # 9) فرمان‌های ویرایشی
        commands = {
            "delete all": self.cmd_delete_all,
            "clear": self.cmd_delete_all,
            "پاک کن": self.cmd_delete_all,
            "حذف همه": self.cmd_delete_all,
            "copy": self.cmd_copy,
            "ctrl c": self.cmd_copy,
            "کپی": self.cmd_copy,
            "paste": self.cmd_paste,
            "ctrl v": self.cmd_paste,
            "پیست": self.cmd_paste,
            "بچسبان": self.cmd_paste,
            "enter": self.cmd_enter,
            "new line": self.cmd_enter,
            "اینتر": self.cmd_enter,
            "undo": self.cmd_undo,
            "ctrl z": self.cmd_undo,
            "انجام شد": self.cmd_undo,
            "برگردون": self.cmd_undo,
        }
        for cmd, func in commands.items():
            if cmd in text_lower or cmd in text_clean:
                func()
                self.text_label.setText(f"⚡ {cmd}")
                return True
        return False

    def cmd_delete_all(self):
        keyboard.press_and_release('ctrl+a')
        keyboard.press_and_release('backspace')
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['cmd_delete'])

    def cmd_copy(self):
        keyboard.press_and_release('ctrl+c')
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['cmd_copy'])

    def cmd_paste(self):
        keyboard.press_and_release('ctrl+v')
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['cmd_paste'])

    def cmd_enter(self):
        keyboard.press_and_release('enter')
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['cmd_enter'])

    def cmd_undo(self):
        keyboard.press_and_release('ctrl+z')
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self.text_label.setText(strings['cmd_undo'])

    def _emit_or_type_text(self, text, add_space=True):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        QApplication.clipboard().setText(text)
        if not self.auto_type_enabled:
            self.text_label.setText(strings['clipboard_fallback'])
            return

        payload = (text + " ") if add_space else text

        def type_text():
            try:
                keyboard.write(payload)
            except Exception:
                pass

        threading.Thread(target=type_text, name="TextTyper", daemon=True).start()

    def update_text(self, text):
        self.last_recognized_text = text
        if self.execute_command(text):
            return
        self._emit_or_type_text(text, add_space=True)
        if self.auto_type_enabled:
            self.text_label.setText(f"📝 {text}")

    # =====================
    #  مدیریت مدل‌ها (با ترجمه کامل در تغییر زبان)
    # =====================
    def _dialog_parent(self):
        return self.model_manager_dialog if self.model_manager_dialog and self.model_manager_dialog.isVisible() else self

    def open_model_manager(self):
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        dialog = QDialog(self)
        self.model_manager_dialog = dialog
        dialog.setWindowTitle(strings['model_manager_title'])
        dialog.setWindowModality(Qt.ApplicationModal)
        dialog.setMinimumSize(980, 620)
        dialog.setStyleSheet("""
            QDialog, QWidget {
                background: #1a1a2e;
                color: #ecf0f1;
            }
            QLabel {
                color: #ecf0f1;
            }
            QLineEdit, QTextEdit, QTableWidget {
                background: #20243a;
                color: #ecf0f1;
                border: 1px solid #444;
            }
            QHeaderView::section {
                background: #2c3e50;
                color: white;
                padding: 6px;
                border: 1px solid #444;
            }
            QTableWidget::item {
                background-color: #2c3e50;
                color: #ecf0f1;
            }
            QTableWidget::item:selected {
                background: #4f86c6;
                color: white;
            }
            QPushButton {
                color: white;
                padding: 6px 12px;
                border-radius: 6px;
            }
            QTabBar::tab {
                background: #2c3e50;
                color: white;
                padding: 8px 14px;
            }
            QTabBar::tab:selected {
                background: #4f86c6;
            }
        """)
        layout = QVBoxLayout(dialog)
        tabs = QTabWidget(dialog)

        download_tab = QWidget()
        dl = QVBoxLayout(download_tab)
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(strings['search_placeholder'])
        self.search_input.textChanged.connect(self.filter_models_table)
        self.search_input.setLayoutDirection(Qt.LeftToRight)
        search_row.addWidget(self.search_input)
        self.manager_internet_label = QLabel(strings['internet_status'].format(
            status=strings['online'] if self.is_online else strings['offline']
        ))
        self.manager_internet_label.setStyleSheet(f"color: {'#27ae60' if self.is_online else '#e74c3c'};")
        search_row.addWidget(self.manager_internet_label)
        refresh_btn = QPushButton(strings['refresh_models'])
        refresh_btn.setStyleSheet('background:#2980b9;')
        refresh_btn.clicked.connect(self.refresh_models_from_server)
        search_row.addWidget(refresh_btn)
        dl.addLayout(search_row)

        self.models_table = QTableWidget()
        self.models_table.setColumnCount(7)
        self.models_table.setHorizontalHeaderLabels([
            strings['model_name'], strings['size'], strings['language'],
            strings['license'], strings['notes'], strings['status'], strings['download']
        ])
        self.models_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.models_table.setSelectionMode(QTableWidget.ExtendedSelection)
        self.models_table.setAlternatingRowColors(False)
        self.models_table.setSortingEnabled(False)
        self.models_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.models_table.setLayoutDirection(Qt.LeftToRight)
        dl.addWidget(self.models_table)

        br = QHBoxLayout()
        download_selected_btn = QPushButton(strings['download_btn'])
        download_selected_btn.setStyleSheet('background:#27ae60;')
        download_selected_btn.clicked.connect(self.download_selected_models)
        br.addWidget(download_selected_btn)
        br.addStretch()
        close = QPushButton(strings['close_btn'])
        close.setStyleSheet('background:#c0392b;')
        close.clicked.connect(dialog.accept)
        br.addWidget(close)
        dl.addLayout(br)
        tabs.addTab(download_tab, '📥 ' + strings['download'])

        local_tab = QWidget()
        ll = QVBoxLayout(local_tab)
        group = QGroupBox(strings['add_local_model'])
        grid = QGridLayout(group)
        grid.addWidget(QLabel(strings['model_path']), 0, 0)
        self.local_path_input = QLineEdit()
        self.local_path_input.setLayoutDirection(Qt.LeftToRight)
        grid.addWidget(self.local_path_input, 0, 1)
        browse = QPushButton('📂 ' + strings['select_model_folder'])
        browse.setStyleSheet('background:#2980b9;')
        browse.clicked.connect(self.browse_model_folder)
        grid.addWidget(browse, 0, 2)

        grid.addWidget(QLabel(strings['model_lang']), 1, 0)
        self.local_lang_input = QLineEdit()
        self.local_lang_input.setPlaceholderText('fa, en, de, ...')
        self.local_lang_input.setLayoutDirection(Qt.LeftToRight)
        grid.addWidget(self.local_lang_input, 1, 1)
        add = QPushButton(strings['add_model'])
        add.setStyleSheet('background:#27ae60;')
        add.clicked.connect(self.add_local_model)
        grid.addWidget(add, 1, 2)
        ll.addWidget(group)
        ll.addStretch()
        tabs.addTab(local_tab, '📁 ' + strings['add_local_model'])

        help_tab = QWidget()
        hl = QVBoxLayout(help_tab)
        ht = QTextEdit()
        ht.setHtml(strings['help_text'])
        ht.setReadOnly(True)
        hl.addWidget(ht)
        tabs.addTab(help_tab, '❓ ' + strings['help_tab'])

        layout.addWidget(tabs)
        dialog.setLayoutDirection(Qt.RightToLeft if self.ui_lang == 'fa' else Qt.LeftToRight)
        self.populate_models_table()
        dialog.exec_()
        self.model_manager_dialog = None
        self.models_table = None
        self.search_input = None
        self.manager_internet_label = None
        self.local_path_input = None
        self.local_lang_input = None
        self.refresh_language_list()
        self.update_ui_texts()

    def populate_models_table(self):
        if not hasattr(self, 'models_table') or self.models_table is None:
            return
        strings = UI_STRINGS.get(self.ui_lang, UI_STRINGS['en'])
        self._merge_installed_into_catalog()
        installed = scan_installed_models()
        self.models_table.setRowCount(0)
        for model_name in sorted(self.models):
            info = self.models[model_name]
            row = self.models_table.rowCount()
            self.models_table.insertRow(row)
            name_item = QTableWidgetItem(model_name)
            name_item.setData(Qt.UserRole, model_name)
            self.models_table.setItem(row, 0, name_item)
            self.models_table.setItem(row, 1, QTableWidgetItem(info.get('size', '?')))
            self.models_table.setItem(row, 2, QTableWidgetItem(info.get('lang', '?')))
            self.models_table.setItem(row, 3, QTableWidgetItem(info.get('license', '')))
            notes = info.get('notes', '') or ''
            self.models_table.setItem(row, 4, QTableWidgetItem(notes[:120] + ('…' if len(notes) > 120 else '')))
            is_installed = model_name in installed
            is_downloading = model_name in self.downloaders and self.downloaders[model_name].isRunning()
            if is_installed:
                status_text = strings['downloaded']
                status_color = QColor(39, 174, 96)
            elif is_downloading:
                status_text = strings['downloading']
                status_color = QColor(241, 196, 15)
            else:
                status_text = strings['not_downloaded']
                status_color = QColor(231, 76, 60)
            st = QTableWidgetItem(status_text)
            st.setForeground(status_color)
            self.models_table.setItem(row, 5, st)
            box = QWidget()
            bl = QHBoxLayout(box)
            bl.setContentsMargins(2, 2, 2, 2)
            if is_installed:
                btn = QPushButton('🗑️')
                btn.setToolTip(strings['delete_model'])
                btn.setStyleSheet('background:#c0392b;')
                btn.clicked.connect(lambda _, n=model_name: self.delete_model(n))
            elif info.get('url'):
                btn = QPushButton('⬇️')
                btn.setToolTip(strings['download'])
                btn.setStyleSheet('background:#27ae60;')
                btn.clicked.connect(lambda _, n=model_name: self.download_single_model(n))
            else:
                btn = QPushButton('—')
                btn.setEnabled(False)
            bl.addWidget(btn)
            self.models_table.setCellWidget(row, 6, box)
        self.models_table.resizeRowsToContents()

    def filter_models_table(self):
        q = self.search_input.text().strip().lower()
        for row in range(self.models_table.rowCount()):
            hay = ' '.join((self.models_table.item(row, c).text() if self.models_table.item(row, c) else '') for c in range(6)).lower()
            self.models_table.setRowHidden(row, q not in hay)

    def refresh_models_from_server(self):
        if not self.is_online:
            QMessageBox.warning(
                self._dialog_parent(),
                UI_STRINGS[self.ui_lang]['model_manager_title'],
                '⚠️ ' + UI_STRINGS[self.ui_lang]['offline']
            )
            self.check_internet_async()
            return
        self.fetch_models_from_server()

    def download_single_model(self, model_name):
        info = self.models.get(model_name, {})
        if not info.get('url'):
            QMessageBox.warning(
                self._dialog_parent(),
                UI_STRINGS[self.ui_lang]['model_manager_title'],
                f'URL not available for {model_name}'
            )
            return
        self.start_model_download(model_name, info['url'])

    def download_selected_models(self):
        rows = self.models_table.selectionModel().selectedRows()
        strings = UI_STRINGS[self.ui_lang]
        if not rows:
            QMessageBox.information(
                self._dialog_parent(),
                strings['model_manager_title'],
                strings['no_selection']
            )
            return
        installed = get_installed_model_names()
        for selected in rows:
            item = self.models_table.item(selected.row(), 0)
            model_name = item.data(Qt.UserRole) if item else None
            if model_name and model_name not in installed:
                self.download_single_model(model_name)

    def start_model_download(self, model_name, url):
        strings = UI_STRINGS[self.ui_lang]
        if model_name in self.downloaders and self.downloaders[model_name].isRunning():
            return
        os.makedirs(MODEL_DIR, exist_ok=True)
        zip_path = os.path.join(MODEL_DIR, '.download-' + re.sub(r'[^A-Za-z0-9._-]', '_', model_name) + '.zip')
        dlg = QProgressDialog(
            strings['download_progress'].format(name=model_name),
            strings['cancel'], 0, 100, self._dialog_parent()
        )
        dlg.setWindowTitle(strings['model_manager_title'])
        dlg.setWindowModality(Qt.ApplicationModal)
        dlg.setMinimumDuration(0)
        dlg.show()
        d = ModelDownloader(model_name, url, zip_path)
        self.downloaders[model_name] = d
        if hasattr(self, 'models_table') and self.models_table:
            self.populate_models_table()
        d.progress.connect(lambda cur, total, speed, p=dlg: self.update_download_progress(p, cur, total, speed))
        d.eta_updated.connect(lambda eta, p=dlg: self.update_download_eta(p, eta))
        d.finished.connect(lambda name, ok, msg, p=dlg: self.on_download_finished(p, name, ok, msg))
        dlg.canceled.connect(d.cancel)
        d.start()

    def update_download_progress(self, dlg, current, total, speed):
        strings = UI_STRINGS[self.ui_lang]
        if total > 0:
            dlg.setMaximum(100)
            dlg.setValue(min(100, int(current * 100 / total)))
            dlg.setLabelText(
                strings['downloaded_size'].format(
                    downloaded=format_size(current), total=format_size(total)
                ) + '\n' + strings['speed'].format(speed=speed)
            )
        else:
            dlg.setMaximum(0)
            dlg.setValue(0)
            dlg.setLabelText(
                strings['downloaded_size'].format(
                    downloaded=format_size(current), total='?'
                ) + '\n' + strings['speed'].format(speed=speed)
            )

    def update_download_eta(self, dlg, eta):
        strings = UI_STRINGS[self.ui_lang]
        base = dlg.labelText().split('\n⏱')[0]
        dlg.setLabelText(base + '\n' + strings['eta'].format(time=eta))

    def on_download_finished(self, dlg, model_name, success, msg):
        dlg.close()
        self.downloaders.pop(model_name, None)
        strings = UI_STRINGS[self.ui_lang]
        if success:
            self._merge_installed_into_catalog()
            self.refresh_language_list()
            self.populate_models_table()
            QMessageBox.information(
                self._dialog_parent(),
                strings['model_manager_title'],
                strings['download_finished']
            )
        elif msg != 'Cancelled':
            QMessageBox.critical(
                self._dialog_parent(),
                strings['model_manager_title'],
                strings['download_failed'].format(error=msg)
            )

    def delete_model(self, model_name):
        strings = UI_STRINGS[self.ui_lang]
        installed = scan_installed_models()
        meta = installed.get(model_name)
        if not meta:
            self.populate_models_table()
            return
        if QMessageBox.question(
            self._dialog_parent(), strings['delete_model'],
            strings['confirm_delete'].format(name=model_name),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) != QMessageBox.Yes:
            return
        try:
            if self.recognizer and self.current_lang == meta['lang']:
                self.stop_recording()
                self.recognizer = None
            self._recognizer_cache.pop(meta['lang'], None)
            path = os.path.abspath(meta['path'])
            safe_base = os.path.abspath(MODEL_DIR) + os.sep
            if not path.startswith(safe_base):
                raise PermissionError('External local models are not deleted from their original location.')
            shutil.rmtree(path)
            reg = _load_local_registry()
            reg.pop(model_name, None)
            _save_local_registry(reg)
            self.models.get(model_name, {}).update({'downloaded': False})
            self.refresh_language_list()
            self.populate_models_table()
        except Exception as e:
            QMessageBox.critical(self._dialog_parent(), strings['delete_model'], str(e))

    def browse_model_folder(self):
        p = QFileDialog.getExistingDirectory(
            self._dialog_parent(),
            UI_STRINGS[self.ui_lang]['select_model_folder']
        )
        if p:
            self.local_path_input.setText(p)

    def add_local_model(self):
        strings = UI_STRINGS[self.ui_lang]
        path = self.local_path_input.text().strip()
        lang = self.local_lang_input.text().strip().lower()
        if not path or not lang or not re.fullmatch(r'[a-z]{2,3}', lang):
            QMessageBox.warning(
                self._dialog_parent(),
                strings['add_local_model'],
                strings['local_invalid_err']
            )
            return
        if not _model_root_from_path(path):
            QMessageBox.critical(
                self._dialog_parent(),
                strings['add_local_model'],
                strings['local_missing_mdl']
            )
            return
        wait = QProgressDialog(strings['wait_text'], '', 0, 0, self._dialog_parent())
        wait.setWindowTitle(strings['wait_title'])
        wait.setCancelButton(None)
        wait.setWindowModality(Qt.ApplicationModal)
        wait.show()
        self.model_importer = LocalModelImporter(path, lang)

        def done(name, code, ok, msg):
            wait.close()
            if ok:
                self.models.setdefault(name, {
                    'name': name, 'url': '', 'size': '?', 'size_bytes': 0,
                    'wer': '', 'notes': 'Local model', 'license': '', 'lang': code,
                    'downloaded': True
                })
                self.refresh_language_list()
                self.populate_models_table()
                QMessageBox.information(
                    self._dialog_parent(),
                    strings['add_local_model'],
                    f'✅ {name}'
                )
                self.local_path_input.clear()
                self.local_lang_input.clear()
            else:
                QMessageBox.critical(self._dialog_parent(), strings['add_local_model'], msg)

        self.model_importer.finished.connect(done)
        self.model_importer.start()

    # =====================
    #  سینی سیستم
    # =====================
    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        tray_pixmap = create_app_icon(64, 64, recording=False, lang_badge=self.current_lang)
        self.tray_icon.setIcon(QIcon(tray_pixmap))
        menu = QMenu()
        strings = UI_STRINGS[self.ui_lang]
        self.tray_show_action = QAction(strings['tray_show'], self)
        self.tray_show_action.triggered.connect(self.show_window)
        self.tray_quit_action = QAction(strings['tray_quit'], self)
        self.tray_quit_action.triggered.connect(self.quit_app)
        self.tray_compact_action = QAction(strings['compact_mode'], self)
        self.tray_compact_action.setCheckable(True)
        self.tray_compact_action.setChecked(self.compact_mode)
        self.tray_compact_action.triggered.connect(
            lambda checked: self.enter_compact_mode() if checked else self.expand_from_compact()
        )

        self.tray_hover_action = QAction(strings['hover_expand'], self)
        self.tray_hover_action.setCheckable(True)
        self.tray_hover_action.setChecked(self.hover_expand_enabled)
        self.tray_hover_action.triggered.connect(self.set_hover_expand)

        self.tray_auto_type_action = QAction(strings['auto_type'], self)
        self.tray_auto_type_action.setCheckable(True)
        self.tray_auto_type_action.setChecked(self.auto_type_enabled)
        self.tray_auto_type_action.triggered.connect(self.set_auto_type)

        menu.addAction(self.tray_show_action)
        menu.addAction(self.tray_compact_action)
        menu.addAction(self.tray_hover_action)
        menu.addAction(self.tray_auto_type_action)
        menu.addSeparator()
        menu.addAction(self.tray_quit_action)
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
        self.tray_icon.show()

    def minimize_to_tray(self):
        self.enter_compact_mode()
        if hasattr(self, 'tray_compact_action'):
            self.tray_compact_action.setChecked(True)

    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_window()

    def show_window(self):
        if self.compact_mode:
            self.expand_from_compact()
        self.show()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        if self.recognizer:
            self.recognizer.stop()
        if self.model_loader and self.model_loader.isRunning():
            self.model_loader.requestInterruption()
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        QApplication.quit()

# =============================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app_icon = QIcon(create_app_icon(64, 64, recording=False))
    app.setWindowIcon(app_icon)
    window = FloatingWindow()
    window.show()
    sys.exit(app.exec_())