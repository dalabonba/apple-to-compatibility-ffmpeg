from __future__ import annotations

import sys
import os
import re
import json
import time
import uuid
import shutil
import subprocess
import base64
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QComboBox,
    QProgressBar, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QFrame, QMessageBox
)
from PyQt5.QtCore import QThread, pyqtSignal, QTimer, Qt, QByteArray
from PyQt5.QtGui import QFont, QColor, QBrush, QIcon, QPixmap


# ================================================================
# 狀態常數：每個檔案在佇列中的生命週期
# ================================================================
S_PENDING    = "⏳ 待處理"
S_PROCESSING = "⚙️  處理中"
S_DONE       = "✅ 完成"
S_ERROR      = "❌ 失敗"
S_CANCELLED  = "🚫 已取消"

# 對應的顏色 (背景, 前景)
STATUS_COLORS = {
    S_PENDING:    ("#F5F5F5", "#888888"),
    S_PROCESSING: ("#E3F2FD", "#1565C0"),
    S_DONE:       ("#E8F5E9", "#2E7D32"),
    S_ERROR:      ("#FFEBEE", "#C62828"),
    S_CANCELLED:  ("#FFF3E0", "#E65100"),
}

# 表格欄位
COL_NUM      = 0
COL_FILENAME = 1
COL_STATUS   = 2
COL_DURATION = 3
COL_ELAPSED  = 4
COL_OUTPUT   = 5


# ================================================================
# 工具函式
# ================================================================
ICON_B64 = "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"


def get_icon() -> QIcon:
    raw = base64.b64decode(ICON_B64)
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(raw))
    return QIcon(pixmap)


VIDEO_EXTENSIONS = (
    ".mov", ".mp4", ".m4v", ".mkv", ".avi", ".flv", ".webm", ".wmv", ".3gp",
)


def video_file_filter() -> str:
    """檔案選擇器的過濾字串。Linux 會區分大小寫，而 iPhone 的檔名是 IMG_0001.MOV，所以大小寫都列。"""
    patterns = [f"*{ext}" for ext in VIDEO_EXTENSIONS]
    patterns += [p.upper() for p in patterns]
    return f"Video Files ({' '.join(patterns)})"


def collect_video_files(paths: list[str]) -> list[str]:
    """把拖放進來的檔案與資料夾展開成影片檔清單（資料夾會遞迴搜尋）"""
    found = []
    for path in paths:
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs.sort()
                found += [os.path.join(root, f) for f in sorted(files)
                          if f.lower().endswith(VIDEO_EXTENSIONS)
                          and not f.startswith("._")]  # macOS 在隨身碟留下的中繼檔
        elif path.lower().endswith(VIDEO_EXTENSIONS):
            found.append(path)
    return found


def unique_output_path(path: str) -> str:
    """若檔案已存在，改用「名稱 (1).mp4」，避免覆蓋既有檔案或來源檔"""
    base, ext = os.path.splitext(path)
    candidate, n = path, 1
    while os.path.exists(candidate):
        candidate = f"{base} ({n}){ext}"
        n += 1
    return candidate


def subprocess_options() -> dict:
    """各平台啟動 ffmpeg / ffprobe 時共用的參數"""
    options = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if sys.platform == "win32":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    elif getattr(sys, "frozen", False):
        # PyInstaller 會把 LD_LIBRARY_PATH 指向自帶的函式庫，
        # 系統的 ffmpeg 必須用原本的值，否則可能載入不相容的版本
        env = os.environ.copy()
        original = env.pop("LD_LIBRARY_PATH_ORIG", None)
        env.pop("LD_LIBRARY_PATH", None)
        if original:
            env["LD_LIBRARY_PATH"] = original
        options["env"] = env
    return options


def missing_tools() -> list[str]:
    return [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]


def ffmpeg_install_hint() -> str:
    if sys.platform == "win32":
        return "winget install ffmpeg"
    if sys.platform == "darwin":
        return "brew install ffmpeg"
    if shutil.which("dnf"):
        return "sudo dnf install ffmpeg"
    if shutil.which("pacman"):
        return "sudo pacman -S ffmpeg"
    return "sudo apt install ffmpeg"


# ================================================================
# 媒體資訊：用 ffprobe 讀取，決定要轉哪一條軌道
# ================================================================
HDR_TRANSFERS = ("smpte2084", "arib-std-b67")  # PQ (HDR10)、HLG (iPhone)


@dataclass
class MediaInfo:
    ok: bool = False                 # ffprobe 是否成功讀取
    duration: float = 0.0
    video_index: int | None = None
    audio_index: int | None = None
    audio_skipped: bool = False      # 有音軌，但沒有任何一條能解碼
    transfer: str = ""

    @property
    def is_hdr(self) -> bool:
        return self.transfer in HDR_TRANSFERS


def parse_media_info(text: str) -> MediaInfo:
    """解析 ffprobe 的 JSON 輸出"""
    try:
        data = json.loads(text)
    except ValueError:
        return MediaInfo()
    streams = data.get("streams") or []
    if not streams:
        return MediaInfo()

    info = MediaInfo(ok=True)
    try:
        info.duration = max(0.0, float(data.get("format", {}).get("duration", 0)))
    except ValueError:
        pass

    def disposition(stream, key):
        return stream.get("disposition", {}).get(key, 0)

    def pick(candidates):
        # 優先使用標記為預設的軌道，否則取第一條
        return next((s for s in candidates if disposition(s, "default")),
                    candidates[0] if candidates else None)

    video = pick([s for s in streams if s.get("codec_type") == "video"
                  and not disposition(s, "attached_pic")])
    if video:
        info.video_index = video["index"]
        info.transfer = video.get("color_transfer", "")

    # iPhone 16 之後的「空間音訊」影片同時有 AAC 與 APAC 兩條音軌，
    # ffmpeg 預設挑聲道多的 APAC，但多數版本無法解碼而導致整個轉檔失敗
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    usable = [s for s in audios
              if s.get("codec_name", "unknown") not in ("unknown", "none", "apac")]
    audio = pick(usable)
    if audio:
        info.audio_index = audio["index"]
    info.audio_skipped = bool(audios) and audio is None
    return info


def probe_media(filepath: str, on_start=None, timeout: float = 30) -> MediaInfo:
    """用 ffprobe 取得媒體資訊，失敗時回傳 ok=False。on_start 會收到 process，供外部中止。"""
    options = subprocess_options()
    options["stderr"] = subprocess.DEVNULL  # 警告訊息不可混入 JSON
    try:
        process = subprocess.Popen(
            ["ffprobe", "-v", "error",
             "-show_entries",
             "format=duration:stream=index,codec_type,codec_name,color_transfer"
             ":stream_disposition=default,attached_pic",
             "-of", "json", filepath],
            **options
        )
    except OSError:
        return MediaInfo()
    if on_start:
        on_start(process)
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        return MediaInfo()
    return parse_media_info(output)


@lru_cache(maxsize=1)
def supports_tonemap() -> bool:
    """ffmpeg 是否內建 HDR 轉 SDR 需要的濾鏡（需要編譯時包含 zimg）"""
    try:
        output = subprocess.run(
            ["ffmpeg", "-hide_banner", "-filters"], timeout=15, **subprocess_options()
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return " zscale " in output and " tonemap " in output


def build_ffmpeg_command(source: str, output: str, info: MediaInfo,
                         preset: str, crf: int, tonemap: bool) -> list[str]:
    """組出 ffmpeg 指令"""
    # yuv420p 的寬高必須是偶數，否則 libx264 與 zscale 都會直接失敗，奇數時裁掉 1 像素
    filters = ["crop=trunc(iw/2)*2:trunc(ih/2)*2:0:0:exact=1"]
    if info.is_hdr and tonemap:
        # HDR 直接壓成 8-bit 會泛白，先轉換到一般螢幕的 BT.709 色彩
        filters += [
            # 有些檔案只標了 HDR 曲線而缺少其他色彩標籤，不補上 zscale 會無法轉換
            "setparams=color_primaries=bt2020:colorspace=bt2020nc",
            "zscale=t=linear:npl=100",
            "format=gbrpf32le",
            "zscale=p=bt709",
            "tonemap=hable:desat=0",
            "zscale=t=bt709:m=bt709:r=tv",
        ]
    filters.append("format=yuv420p")

    command = ["ffmpeg", "-hide_banner", "-nostdin", "-y",
               "-progress", "pipe:1", "-nostats", "-i", source]
    if info.video_index is not None:
        command += ["-map", f"0:{info.video_index}"]
        if info.audio_index is not None:
            command += ["-map", f"0:{info.audio_index}"]
    command += [
        "-vf", ",".join(filters),
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-f", "mp4", output,
    ]
    return command


def seconds_to_mmss(s: float) -> str:
    """把浮點秒數轉成 MM:SS 字串，用於顯示影片時長"""
    if s <= 0:
        return "—"
    m, sec = divmod(int(s), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{sec:02d}"
    return f"{m}:{sec:02d}"


# ================================================================
# FFmpegWorker：在背景執行單一檔案的 FFmpeg 工作
# ================================================================
FFMPEG_PROGRESS_PATTERN = re.compile(r"time=(\d+):(\d{2}):(\d{2}(?:\.\d+)?)")
FFMPEG_STATUS_LINE = re.compile(r"^\w+=\s*\S*$")  # -progress 輸出的 key=value
FFMPEG_ERROR_LINE = re.compile(
    r"error|invalid|no such|denied|not found|unable|cannot|could not|no space|unknown", re.I
)


def parse_ffmpeg_progress_line(line: str, total_seconds: float) -> int | None:
    """從 ffmpeg 的進度文字中解析目前進度，回傳 0~99。"""
    if total_seconds <= 0:
        return None

    match = FFMPEG_PROGRESS_PATTERN.search(line)
    if not match:
        return None

    hours, minutes, seconds = match.groups()
    current_seconds = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return max(0, min(int(current_seconds / total_seconds * 100), 99))


def summarize_ffmpeg_error(lines: list[str]) -> str:
    """從 ffmpeg 最後的輸出挑出最能說明原因的一行"""
    lines = [line for line in lines if line and line != "Conversion failed!"]
    if any("No space left" in line for line in lines):
        return "磁碟空間不足"
    reason = next((line for line in lines if FFMPEG_ERROR_LINE.search(line)),
                  lines[-1] if lines else "")
    reason = re.sub(r"^\[[^\]]* @ [^\]]*\]\s*", "", reason)  # 去掉 [mov,mp4 @ 0x55d0] 前綴
    return f"FFmpeg 錯誤：{reason}" if reason else "FFmpeg 回傳錯誤，請確認格式是否支援"


class ProcessThread(QThread):
    """會啟動外部程式的執行緒，可從主執行緒隨時中止"""

    def __init__(self):
        super().__init__()
        self._process: subprocess.Popen | None = None
        self._stop_flag = False

    def _register(self, process: subprocess.Popen):
        # 先登記再檢查旗標，stop() 則是先設旗標再讀 process，兩邊交錯也不會漏掉
        self._process = process
        if self._stop_flag:
            process.kill()

    def stop(self):
        self._stop_flag = True
        process = self._process
        if process and process.poll() is None:
            try:
                process.kill()
            except OSError:
                pass  # 剛好自行結束


class FFmpegWorker(ProcessThread):
    """轉換單一檔案。結束後（finished 訊號）由 state / message / output_file 取得結果。"""
    progress_signal = pyqtSignal(int)     # 目前這個檔案的進度 0~99
    duration_signal = pyqtSignal(float)   # 開始轉檔時確認的影片時長

    def __init__(self, source: str, output_file: str, preset: str, crf: int):
        super().__init__()
        self.source = source
        self.output_file = output_file
        self.preset = preset
        self.crf = crf
        self.state = S_ERROR
        self.message = ""     # 失敗原因，或成功時的附註
        self.details = ""     # ffmpeg 最後的輸出

    def run(self):
        # 先寫到暫存檔，成功才改名：中途取消或失敗都不會留下壞掉的影片
        # 檔名不沿用原名，避免原名很長時超過系統的長度上限
        partial = os.path.join(
            os.path.dirname(self.output_file), f".{uuid.uuid4().hex}.part")
        try:
            self._convert(partial)
        except FileNotFoundError:
            self.message = "找不到 ffmpeg，請確認已安裝並加入 PATH"
        except Exception as e:
            self.message = f"未知錯誤：{e}"
        finally:
            if self._stop_flag and self.state != S_DONE:
                self.state = S_CANCELLED
            self._remove_partial(partial)

    def _convert(self, partial: str):
        info = probe_media(self.source, on_start=self._register)
        if self._stop_flag:
            return
        if info.ok and info.video_index is None:
            self.message = "檔案中沒有影像軌"
            return
        self.duration_signal.emit(info.duration)

        tonemap = info.is_hdr and supports_tonemap()
        command = build_ffmpeg_command(
            self.source, partial, info, self.preset, self.crf, tonemap)
        tail = deque(maxlen=30)
        with subprocess.Popen(command, **subprocess_options()) as process:
            self._register(process)
            for line in process.stdout:
                line = line.strip()
                pct = parse_ffmpeg_progress_line(line, info.duration)
                if pct is not None:
                    self.progress_signal.emit(pct)
                elif not FFMPEG_STATUS_LINE.match(line):
                    tail.append(line)

        if process.returncode != 0:
            if not self._stop_flag:
                self.message = summarize_ffmpeg_error(list(tail))
                self.details = "\n".join(tail)
            return

        # 轉檔期間可能有其他程式建立了同名檔案，改名前再確認一次
        self.output_file = unique_output_path(self.output_file)
        os.replace(partial, self.output_file)
        self.state = S_DONE
        notes = []
        if info.audio_skipped:
            notes.append("音軌格式無法解碼，輸出沒有聲音")
        if info.is_hdr and not tonemap:
            notes.append("ffmpeg 缺少 zscale 濾鏡，HDR 影片顏色可能偏淡")
        self.message = "；".join(notes)

    @staticmethod
    def _remove_partial(path: str):
        for _ in range(5):
            try:
                os.remove(path)
                return
            except FileNotFoundError:
                return
            except OSError:
                time.sleep(0.2)  # Windows 上防毒軟體可能短暫鎖住檔案


# ================================================================
# VideoDurationLoader：背景載入影片時長
# ================================================================
class VideoDurationLoader(ProcessThread):
    def __init__(self, filepath: str):
        super().__init__()
        self.filepath = filepath
        self.duration = 0.0

    def run(self):
        self.duration = probe_media(self.filepath, on_start=self._register).duration


# ================================================================
# BatchConverterUI：主視窗
# ================================================================
class BatchConverterUI(QWidget):

    def __init__(self):
        super().__init__()
        # 佇列：list of dict，每個 dict 存這個檔案的所有狀態
        self._queue: list[dict] = []
        self._duration_loaders: list[VideoDurationLoader] = []
        self._duration_pending: deque[str] = deque()
        self._current_idx = -1      # 正在處理的是第幾個
        self._worker: FFmpegWorker | None = None
        self._running = False       # 批次轉換是否進行中
        self._stop_all = False      # 使用者按下停止時設為 True
        self._output_dir = ""       # 空字串代表與來源檔相同資料夾
        self._batch_start = 0.0
        self._item_start = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self.setAcceptDrops(True)
        self._initUI()

    def closeEvent(self, event):
        """應用關閉時的清理邏輯"""
        if self._running:
            answer = QMessageBox.question(
                self, "轉檔進行中", "仍有影片正在轉換，確定要停止並關閉嗎？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                event.ignore()
                return

        self._timer.stop()
        self._stop_all = True
        self._duration_pending.clear()
        # 必須等執行緒真正結束，否則 QThread 物件被銷毀時整個程式會崩潰
        threads = list(self._duration_loaders)
        if self._worker:
            threads.append(self._worker)
        for thread in threads:
            thread.stop()
        for thread in threads:
            thread.wait()
        event.accept()

    def dragEnterEvent(self, event):
        if not self._running and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        event.acceptProposedAction()
        if not self._add_paths(collect_video_files(paths)):
            self.status_label.setText("⚠️  沒有可加入的影片（格式不支援或已在佇列中）。")

    # ────────────────────────────────────────────────────────────
    # UI 建構
    # ────────────────────────────────────────────────────────────
    def _initUI(self):
        self.setWindowTitle("Apple格式 FFmpeg 批次轉通用格式工具")
        self.resize(880, 620)

        root = QVBoxLayout()
        root.setSpacing(10)
        root.setContentsMargins(16, 16, 16, 16)
        self.setLayout(root)

        # ── 標題 ───────────────────────────────────────────────
        title = QLabel("🎬  Apple格式 FFmpeg 批次轉通用格式工具")
        title.setFont(QFont("", 16, QFont.Bold))
        root.addWidget(title)

        # ── 操作按鈕列（加入 / 移除 / 清空）──────────────────
        btn_row = QHBoxLayout()
        self.btn_add = QPushButton("➕ 加入檔案")
        self.btn_add.setStyleSheet("padding: 7px 14px; font-size: 13px;")
        self.btn_add.clicked.connect(self._add_files)
        btn_row.addWidget(self.btn_add)

        self.btn_remove = QPushButton("➖ 移除選取")
        self.btn_remove.setStyleSheet("padding: 7px 14px; font-size: 13px;")
        self.btn_remove.clicked.connect(self._remove_selected)
        btn_row.addWidget(self.btn_remove)

        self.btn_clear = QPushButton("🗑  清空佇列")
        self.btn_clear.setStyleSheet("padding: 7px 14px; font-size: 13px;")
        self.btn_clear.clicked.connect(self._clear_queue)
        btn_row.addWidget(self.btn_clear)

        self.btn_retry = QPushButton("🔄 重試未完成")
        self.btn_retry.setStyleSheet("padding: 7px 14px; font-size: 13px;")
        self.btn_retry.setToolTip("把失敗與已取消的檔案重新排入佇列")
        self.btn_retry.clicked.connect(self._retry_unfinished)
        btn_row.addWidget(self.btn_retry)

        btn_row.addStretch()

        self.queue_count_label = QLabel("佇列：0 個檔案")
        self.queue_count_label.setStyleSheet("color: #666; font-size: 13px;")
        btn_row.addWidget(self.queue_count_label)

        root.addLayout(btn_row)

        # ── 檔案佇列表格 ──────────────────────────────────────
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["#", "檔案名稱", "狀態", "時長", "耗時", "輸出路徑"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setStyleSheet("""
            QTableWidget { border: 1px solid #E0E0E0; border-radius: 6px; font-size: 13px; }
            QHeaderView::section { background: #F5F5F5; padding: 6px; border: none;
                                   border-bottom: 1px solid #E0E0E0; font-weight: bold; }
            QTableWidget::item { padding: 4px 8px; }
        """)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(COL_NUM,      QHeaderView.Fixed);       self.table.setColumnWidth(COL_NUM, 36)
        hdr.setSectionResizeMode(COL_FILENAME, QHeaderView.Stretch)
        hdr.setSectionResizeMode(COL_STATUS,   QHeaderView.Fixed);       self.table.setColumnWidth(COL_STATUS, 100)
        hdr.setSectionResizeMode(COL_DURATION, QHeaderView.Fixed);       self.table.setColumnWidth(COL_DURATION, 72)
        hdr.setSectionResizeMode(COL_ELAPSED,  QHeaderView.Fixed);       self.table.setColumnWidth(COL_ELAPSED, 64)
        hdr.setSectionResizeMode(COL_OUTPUT,   QHeaderView.Stretch)
        self.table.setMinimumHeight(200)
        root.addWidget(self.table)

        # ── 設定區（分隔線 + 選項）───────────────────────────
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color: #E0E0E0;")
        root.addWidget(sep)

        settings_row = QHBoxLayout()
        settings_row.addWidget(QLabel("⚡ 轉檔速度："))
        self.preset_combo = QComboBox()
        for text, preset in (
            ("ultrafast  ── 最快，檔案較大", "ultrafast"),
            ("medium     ── 速度與體積平衡（推薦）", "medium"),
            ("veryslow   ── 最慢，體積最小", "veryslow"),
        ):
            self.preset_combo.addItem(text, preset)
        self.preset_combo.setCurrentIndex(1)
        self.preset_combo.setMinimumWidth(290)
        settings_row.addWidget(self.preset_combo)
        settings_row.addSpacing(16)

        settings_row.addWidget(QLabel("🎨 畫質："))
        self.quality_combo = QComboBox()
        for text, crf in (("高", 18), ("標準（推薦）", 23), ("較小檔案", 28)):
            self.quality_combo.addItem(text, crf)
        self.quality_combo.setCurrentIndex(1)
        settings_row.addWidget(self.quality_combo)
        settings_row.addSpacing(16)

        settings_row.addWidget(QLabel("📝 輸出後綴："))
        self.suffix_combo = QComboBox()
        for suffix in ("_converted", "_fixed", "_batch", "_out"):
            self.suffix_combo.addItem(suffix, suffix)
        self.suffix_combo.addItem("（使用原檔名）", "")
        self.suffix_combo.setMinimumWidth(130)
        settings_row.addWidget(self.suffix_combo)
        settings_row.addStretch()
        root.addLayout(settings_row)

        output_row = QHBoxLayout()
        output_row.addWidget(QLabel("📁 輸出位置："))
        self.output_dir_label = QLabel("與來源檔相同資料夾")
        self.output_dir_label.setStyleSheet("color: #555;")
        output_row.addWidget(self.output_dir_label, 1)
        self.btn_output_dir = QPushButton("選擇…")
        self.btn_output_dir.clicked.connect(self._choose_output_dir)
        output_row.addWidget(self.btn_output_dir)
        self.btn_output_reset = QPushButton("還原")
        self.btn_output_reset.clicked.connect(lambda: self._set_output_dir(""))
        output_row.addWidget(self.btn_output_reset)
        root.addLayout(output_row)

        # ── 目前檔案進度 ──────────────────────────────────────
        self.cur_file_label = QLabel("目前進度：—")
        self.cur_file_label.setStyleSheet("font-size: 12px; color: #555;")
        root.addWidget(self.cur_file_label)

        cur_prog_row = QHBoxLayout()
        self.cur_progress = QProgressBar()
        self.cur_progress.setValue(0)
        self.cur_progress.setTextVisible(False)
        self.cur_progress.setFixedHeight(14)
        self.cur_progress.setStyleSheet("""
            QProgressBar { border-radius: 7px; background: #E0E0E0; }
            QProgressBar::chunk { border-radius: 7px; background: #2196F3; }
        """)
        cur_prog_row.addWidget(self.cur_progress)
        self.cur_pct_label = QLabel("—")
        self.cur_pct_label.setFixedWidth(38)
        self.cur_pct_label.setStyleSheet("font-size: 12px; color: #555;")
        cur_prog_row.addWidget(self.cur_pct_label)
        root.addLayout(cur_prog_row)

        # ── 整體進度 ──────────────────────────────────────────
        self.overall_label = QLabel("整體進度：0 / 0")
        self.overall_label.setStyleSheet("font-size: 12px; color: #555;")
        root.addWidget(self.overall_label)

        overall_row = QHBoxLayout()
        self.overall_progress = QProgressBar()
        self.overall_progress.setValue(0)
        self.overall_progress.setTextVisible(False)
        self.overall_progress.setFixedHeight(14)
        self.overall_progress.setStyleSheet("""
            QProgressBar { border-radius: 7px; background: #E0E0E0; }
            QProgressBar::chunk { border-radius: 7px; background: #4CAF50; }
        """)
        overall_row.addWidget(self.overall_progress)
        self.overall_pct_label = QLabel("0 / 0")
        self.overall_pct_label.setFixedWidth(48)
        self.overall_pct_label.setStyleSheet("font-size: 12px; color: #555;")
        overall_row.addWidget(self.overall_pct_label)
        root.addLayout(overall_row)

        # ── 計時 + 狀態訊息 ───────────────────────────────────
        bottom_row = QHBoxLayout()
        self.status_label = QLabel("就緒。請加入影片（可直接拖放檔案或資料夾）後按下「開始全部轉換」。")
        self.status_label.setStyleSheet("font-size: 12px; color: #666;")
        bottom_row.addWidget(self.status_label)
        bottom_row.addStretch()
        self.time_label = QLabel("")
        self.time_label.setStyleSheet("font-size: 12px; color: #999;")
        bottom_row.addWidget(self.time_label)
        root.addLayout(bottom_row)

        # ── 主要操作按鈕 ──────────────────────────────────────
        action_row = QHBoxLayout()
        self.btn_start = QPushButton("🚀  開始全部轉換")
        self.btn_start.setStyleSheet("""
            QPushButton { background:#2196F3; color:white; font-weight:bold;
                          padding:11px 20px; font-size:14px; border-radius:6px; }
            QPushButton:hover { background:#1976D2; }
            QPushButton:disabled { background:#B0BEC5; }
        """)
        self.btn_start.clicked.connect(self._start_all)
        action_row.addWidget(self.btn_start)

        self.btn_stop = QPushButton("⏹  停止")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet("""
            QPushButton { background:#F44336; color:white; font-weight:bold;
                          padding:11px 20px; font-size:14px; border-radius:6px; }
            QPushButton:hover { background:#D32F2F; }
            QPushButton:disabled { background:#B0BEC5; }
        """)
        self.btn_stop.clicked.connect(self._stop_all_jobs)
        action_row.addWidget(self.btn_stop)

        root.addLayout(action_row)

        # 轉檔期間不可操作的元件
        self._idle_only_widgets = (
            self.btn_start, self.btn_add, self.btn_remove, self.btn_clear, self.btn_retry,
            self.preset_combo, self.quality_combo, self.suffix_combo,
            self.btn_output_dir, self.btn_output_reset,
        )

    # ────────────────────────────────────────────────────────────
    # 佇列管理
    # ────────────────────────────────────────────────────────────
    def _add_files(self):
        fnames, _ = QFileDialog.getOpenFileNames(
            self, "選擇影片檔案（可多選）", "", video_file_filter()
        )
        self._add_paths(fnames)

    def _add_paths(self, paths: list[str]) -> int:
        """把檔案加入佇列並略過重複項目，回傳實際加入的數量"""
        existing = {item["path"] for item in self._queue}
        added = 0
        for path in paths:
            path = os.path.abspath(path)
            if path in existing:
                continue
            existing.add(path)
            item = {
                "path": path,
                "status": S_PENDING,
                "duration": 0.0,
            }
            self._queue.append(item)
            self._add_table_row(item)
            self._duration_pending.append(path)
            added += 1
        if added:
            self._start_duration_loaders()
            self._refresh_queue_count()
            self._refresh_overall_progress()
        return added

    def _choose_output_dir(self):
        path = QFileDialog.getExistingDirectory(self, "選擇輸出資料夾", self._output_dir)
        if path:
            self._set_output_dir(path)

    def _set_output_dir(self, path: str):
        self._output_dir = path
        self.output_dir_label.setText(path or "與來源檔相同資料夾")
        self.output_dir_label.setToolTip(path)

    def _start_duration_loaders(self):
        MAX_CONCURRENT_LOADERS = 4  # 最多同時跑幾個 ffprobe
        while self._duration_pending and len(self._duration_loaders) < MAX_CONCURRENT_LOADERS:
            loader = VideoDurationLoader(self._duration_pending.popleft())
            loader.finished.connect(lambda loader=loader: self._on_loader_finished(loader))
            self._duration_loaders.append(loader)
            loader.start()

    def _on_loader_finished(self, loader: VideoDurationLoader):
        loader.wait()
        self._duration_loaders.remove(loader)
        self._start_duration_loaders()
        for idx, item in enumerate(self._queue):
            if item["path"] == loader.filepath:
                self._set_duration(idx, loader.duration)
                break

    def _set_duration(self, idx: int, duration: float):
        self._queue[idx]["duration"] = duration
        self.table.item(idx, COL_DURATION).setText(seconds_to_mmss(duration))

    def _add_table_row(self, item: dict):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setRowHeight(row, 30)

        def cell(text, align=Qt.AlignLeft | Qt.AlignVCenter):
            c = QTableWidgetItem(text)
            c.setTextAlignment(align)
            return c

        self.table.setItem(row, COL_NUM,      cell(str(row + 1), Qt.AlignCenter | Qt.AlignVCenter))
        self.table.setItem(row, COL_FILENAME, cell(os.path.basename(item["path"])))
        self.table.item(row, COL_FILENAME).setToolTip(item["path"])
        self.table.setItem(row, COL_DURATION, cell(seconds_to_mmss(item["duration"]), Qt.AlignCenter | Qt.AlignVCenter))
        self.table.setItem(row, COL_ELAPSED,  cell("—", Qt.AlignCenter | Qt.AlignVCenter))
        self.table.setItem(row, COL_OUTPUT,   cell(""))
        self._set_row_status(row, S_PENDING)

    def _set_row_status(self, row: int, status: str):
        c = QTableWidgetItem(status)
        c.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        bg, fg = STATUS_COLORS.get(status, ("#FFF", "#000"))
        c.setBackground(QBrush(QColor(bg)))
        c.setForeground(QBrush(QColor(fg)))
        self.table.setItem(row, COL_STATUS, c)

    def _remove_selected(self):
        rows = sorted(set(i.row() for i in self.table.selectedItems()), reverse=True)
        for row in rows:
            self.table.removeRow(row)
            self._queue.pop(row)
        # 重新編號
        for i in range(self.table.rowCount()):
            self.table.item(i, COL_NUM).setText(str(i + 1))
        self._refresh_queue_count()
        self._refresh_overall_progress()

    def _clear_queue(self):
        self.table.setRowCount(0)
        self._queue.clear()
        self._duration_pending.clear()
        self._refresh_queue_count()
        self._refresh_overall_progress()

    def _retry_unfinished(self):
        """把失敗與已取消的項目改回待處理"""
        count = 0
        for i, item in enumerate(self._queue):
            if item["status"] in (S_ERROR, S_CANCELLED):
                item["status"] = S_PENDING
                self._set_row_status(i, S_PENDING)
                self._set_row_output(i, "")
                count += 1
        self._refresh_overall_progress()
        self.status_label.setText(
            f"已將 {count} 個檔案重新排入佇列。" if count else "沒有失敗或已取消的檔案。")

    def _set_row_output(self, row: int, text: str, tooltip: str = ""):
        cell = self.table.item(row, COL_OUTPUT)
        cell.setText(text)
        cell.setToolTip(tooltip)

    def _refresh_queue_count(self):
        n = len(self._queue)
        self.queue_count_label.setText(f"佇列：{n} 個檔案")

    # ────────────────────────────────────────────────────────────
    # 批次轉換控制
    # ────────────────────────────────────────────────────────────
    def _start_all(self):
        if not any(item["status"] == S_PENDING for item in self._queue):
            self.status_label.setText("⚠️  沒有待處理的檔案（已全部完成或佇列是空的）。")
            return
        missing = missing_tools()
        if missing:
            QMessageBox.warning(
                self, "找不到 FFmpeg",
                f"系統找不到 {'、'.join(missing)}，請先安裝後重新啟動本程式：\n\n{ffmpeg_install_hint()}")
            return

        self._stop_all = False
        self._set_running(True)
        self._batch_start = time.monotonic()
        self._timer.start(1000)
        self._tick()
        self._process_next()

    def _set_running(self, running: bool):
        self._running = running
        for widget in self._idle_only_widgets:
            widget.setEnabled(not running)
        self.btn_stop.setEnabled(running)

    def _process_next(self):
        """找到下一個待處理的項目並開始轉換"""
        next_idx = next(
            (i for i, item in enumerate(self._queue) if item["status"] == S_PENDING),
            None
        )
        if next_idx is None:
            self._on_all_done()
            return

        self._current_idx = next_idx
        item = self._queue[next_idx]
        item["status"] = S_PROCESSING

        # 更新表格狀態
        self._set_row_status(next_idx, S_PROCESSING)
        self.table.scrollToItem(self.table.item(next_idx, 0))

        self._reset_file_progress(item["duration"])
        self.cur_file_label.setText(
            f"目前進度：[{next_idx + 1}/{len(self._queue)}]  {os.path.basename(item['path'])}"
        )

        # 決定輸出路徑
        source = item["path"]
        folder = self._output_dir or os.path.dirname(source)
        stem = os.path.splitext(os.path.basename(source))[0]
        output_file = unique_output_path(
            os.path.join(folder, stem + self.suffix_combo.currentData() + ".mp4"))

        self._item_start = time.monotonic()
        self._worker = FFmpegWorker(
            source, output_file, self.preset_combo.currentData(), self.quality_combo.currentData())
        self._worker.duration_signal.connect(self._on_worker_duration)
        self._worker.progress_signal.connect(self._on_file_progress)
        self._worker.finished.connect(self._on_file_finished)
        self._worker.start()

        self._refresh_overall_progress()
        self.status_label.setText(
            f"⚙️  轉換中：{os.path.basename(item['path'])}"
        )

    def _reset_file_progress(self, duration: float):
        known = duration > 0
        self.cur_progress.setMaximum(100 if known else 0)  # 0 代表跑馬燈
        self.cur_progress.setValue(0)
        self.cur_pct_label.setText("0%" if known else "—")

    def _on_worker_duration(self, duration: float):
        # 加入檔案後馬上開始轉檔時，背景可能還沒讀到時長，以轉檔前讀到的為準
        self._set_duration(self._current_idx, duration)
        self._reset_file_progress(duration)

    def _on_file_progress(self, pct: int):
        self.cur_progress.setValue(pct)
        self.cur_pct_label.setText(f"{pct}%")

    def _on_file_finished(self):
        worker = self._worker
        worker.wait()  # 確保執行緒完全結束，之後才能安全釋放
        self._worker = None
        idx = self._current_idx
        self._queue[idx]["status"] = worker.state
        self._set_row_status(idx, worker.state)
        elapsed_cell = self.table.item(idx, COL_ELAPSED)

        if worker.state == S_DONE:
            elapsed_cell.setText(f"{time.monotonic() - self._item_start:.0f}s")
            name = os.path.basename(worker.output_file)
            note = f"  ⚠️ {worker.message}" if worker.message else ""
            self._set_row_output(idx, name + note, worker.output_file + note)
            self.cur_progress.setMaximum(100)
            self.cur_progress.setValue(100)
            self.cur_pct_label.setText("100%")
        else:
            elapsed_cell.setText("—")
            self._set_row_output(idx, worker.message, worker.details or worker.message)

        if self._stop_all:
            for i, item in enumerate(self._queue):
                if item["status"] == S_PENDING:
                    item["status"] = S_CANCELLED
                    self._set_row_status(i, S_CANCELLED)
        self._refresh_overall_progress()
        self._process_next()

    def _stop_all_jobs(self):
        self._stop_all = True
        if self._worker:
            self._worker.stop()
        self.btn_stop.setEnabled(False)
        self.status_label.setText("🛑  正在停止，等待目前檔案終止...")

    def _on_all_done(self):
        self._timer.stop()
        self._set_running(False)

        done    = sum(1 for item in self._queue if item["status"] == S_DONE)
        error   = sum(1 for item in self._queue if item["status"] == S_ERROR)
        cancelled = sum(1 for item in self._queue if item["status"] == S_CANCELLED)
        total   = len(self._queue)

        self.cur_file_label.setText("目前進度：已結束")
        self.cur_progress.setMaximum(100)
        self.cur_progress.setValue(0)
        self.cur_pct_label.setText("—")

        parts = [f"✅ {done} 成功"]
        if error:     parts.append(f"❌ {error} 失敗")
        if cancelled: parts.append(f"🚫 {cancelled} 取消")
        self.status_label.setText(
            f"{'已停止' if self._stop_all else '全部完成'}！共 {total} 個：{'　'.join(parts)}　"
            f"總耗時 {time.monotonic() - self._batch_start:.0f} 秒")
        self.time_label.setText("")

    # ────────────────────────────────────────────────────────────
    # 進度 / 計時 更新
    # ────────────────────────────────────────────────────────────
    def _refresh_overall_progress(self):
        total = len(self._queue)
        if total == 0:
            self.overall_progress.setMaximum(1)
            self.overall_progress.setValue(0)
            self.overall_label.setText("整體進度：0 / 0")
            self.overall_pct_label.setText("0 / 0")
            return
        done = sum(1 for item in self._queue
                   if item["status"] in (S_DONE, S_ERROR, S_CANCELLED))
        self.overall_progress.setMaximum(total)
        self.overall_progress.setValue(done)
        self.overall_label.setText(f"整體進度：{done} / {total} 完成")
        self.overall_pct_label.setText(f"{done} / {total}")

    def _tick(self):
        now = time.monotonic()
        text = f"已耗時：{now - self._batch_start:.0f} 秒"
        pct = self.cur_progress.value()
        if self._worker and self.cur_progress.maximum() == 100 and pct > 0:
            remaining = (now - self._item_start) * (100 - pct) / pct
            text += f"　此檔約剩 {seconds_to_mmss(max(1, remaining))}"
        self.time_label.setText(text)


# ================================================================
# 入口
# ================================================================
if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("myapp.ffmpeg.batch")

    app = QApplication(sys.argv)
    app.setDesktopFileName("apple-to-compatibility")  # Linux 工作列用來對應圖示
    app.setWindowIcon(get_icon())  # ← 整個 app 都套用

    window = BatchConverterUI()
    window.show()
    sys.exit(app.exec_())
