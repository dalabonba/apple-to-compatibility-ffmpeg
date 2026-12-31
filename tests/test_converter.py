"""以真實的 ffmpeg 與 tkinter 視窗測試轉檔流程（Linux 沒有桌面時請用 xvfb-run 執行）"""
import gc
import json
import subprocess
import sys
import time
import tkinter

import pytest

import apple_to_compatibility as app


def create_root(attempts=5):
    """GitHub 的 Windows 測試機連續建立多個視窗時，偶爾會讀不到 Tcl/Tk 的檔案，僅針對這種錯誤重試"""
    for remaining in reversed(range(attempts)):
        try:
            return app.create_root()
        except tkinter.TclError as error:
            if not remaining or "couldn't read file" not in str(error):
                raise
            time.sleep(0.5)


@pytest.fixture
def window():
    # Tcl 直譯器必須在建立它的執行緒釋放。先回收前一個測試的視窗，
    # 以免由背景執行緒觸發回收而崩潰（實際程式只有一個視窗，不會發生）
    gc.collect()
    root = create_root()
    # 介面回呼中的例外預設只會印出，改為讓測試失敗
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    w = app.BatchConverterUI(root)
    w.preset_combo.current(0)  # ultrafast
    yield w
    w._running = False  # 關閉時不跳出確認視窗
    w.close()
    assert not errors


def output_text(window, index):
    return window.table.set(window._queue[index]["id"], app.COL_OUTPUT)


def make_video(path, size="64x48", seconds=1, extra=()):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", f"testsrc=size={size}:rate=10:duration={seconds}",
         "-f", "lavfi", "-i", f"sine=duration={seconds}",
         "-c:v", "libx264", "-pix_fmt", "yuv444p", "-c:a", "aac", *extra, str(path)],
        check=True)
    return str(path)


def video_stream(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
        check=True, stdout=subprocess.PIPE).stdout
    return next(s for s in json.loads(out)["streams"] if s["codec_type"] == "video")


def wait_until(window, condition, timeout=60):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "等待逾時"
        window.root.update()
        time.sleep(0.01)


def convert(window):
    window._start_all()
    wait_until(window, lambda: not window._running)
    return [item["status"] for item in window._queue]


# ── 純函式 ────────────────────────────────────────────────────

def test_progress_parsing():
    parse = app.parse_ffmpeg_progress_line
    assert parse("frame=1 time=00:00:05.00 bitrate=1", 10) == 50
    assert parse("out_time=00:00:05.000000", 10) == 50
    assert parse("out_time=01:00:00.000000", 10) == 99
    assert parse("out_time=N/A", 10) is None
    assert parse("out_time=-00:00:00.020000", 10) is None
    assert parse("out_time=00:00:05.000000", 0) is None


def test_spatial_audio_falls_back_to_aac():
    info = app.parse_media_info(json.dumps({
        "format": {"duration": "3.5"},
        "streams": [
            {"index": 0, "codec_type": "video", "codec_name": "hevc",
             "color_transfer": "arib-std-b67", "disposition": {"default": 1}},
            {"index": 1, "codec_type": "audio", "disposition": {"default": 1}},
            {"index": 2, "codec_type": "audio", "codec_name": "aac",
             "disposition": {"default": 0}},
        ]}))
    assert (info.video_index, info.audio_index, info.duration) == (0, 2, 3.5)
    assert info.is_hdr and not info.audio_skipped


def test_undecodable_audio_and_cover_art():
    info = app.parse_media_info(json.dumps({"streams": [
        {"index": 0, "codec_type": "video", "disposition": {"attached_pic": 1}},
        {"index": 1, "codec_type": "audio", "codec_name": "apac"},
        {"index": 2, "codec_type": "video", "codec_name": "h264"},
    ]}))
    assert info.video_index == 2
    assert info.audio_index is None and info.audio_skipped


@pytest.mark.parametrize("text", ["", "not json", "{}"])
def test_bad_probe_output(text):
    assert not app.parse_media_info(text).ok


def test_error_summary():
    assert "Permission denied" in app.summarize_ffmpeg_error(
        ["Input #0", "out.mp4: Permission denied", "Conversion failed!"])
    assert app.summarize_ffmpeg_error(["x: No space left on device"]) == "磁碟空間不足"
    assert app.summarize_ffmpeg_error([])


def test_file_patterns_include_uppercase():
    assert {"*.MOV", "*.mov"} <= set(app.video_file_patterns())


def test_collect_video_files(tmp_path):
    (tmp_path / "sub").mkdir()
    for name in ("IMG_1.MOV", "._IMG_1.MOV", "note.txt", "sub/b.mp4"):
        (tmp_path / name).touch()
    assert app.collect_video_files([str(tmp_path), str(tmp_path / "note.txt")]) == [
        str(tmp_path / "IMG_1.MOV"), str(tmp_path / "sub" / "b.mp4")]


@pytest.mark.skipif(sys.platform != "linux", reason="僅 Linux 需要")
def test_frozen_app_restores_library_path(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LD_LIBRARY_PATH", "/bundle")
    monkeypatch.delenv("LD_LIBRARY_PATH_ORIG", raising=False)
    assert "LD_LIBRARY_PATH" not in app.subprocess_options()["env"]
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/original")
    assert app.subprocess_options()["env"]["LD_LIBRARY_PATH"] == "/original"


# ── 實際轉檔 ──────────────────────────────────────────────────

def test_convert_odd_size_and_unicode_name(window, tmp_path):
    source = make_video(tmp_path / "我的 影片.MOV", size="65x49")
    window._add_paths([source, source])
    assert len(window._queue) == 1
    assert convert(window) == [app.S_DONE]
    stream = video_stream(tmp_path / "我的 影片_converted.mp4")
    assert (stream["codec_name"], stream["pix_fmt"]) == ("h264", "yuv420p")
    assert (stream["width"], stream["height"]) == (64, 48)
    assert window._queue[0]["duration"] > 0


def test_long_file_name(window, tmp_path):
    name = "長" * 80
    window.suffix_combo.current(len(app.SUFFIX_CHOICES) - 1)  # 使用原檔名
    window._add_paths([make_video(tmp_path / f"{name}.mov")])
    assert convert(window) == [app.S_DONE]
    assert (tmp_path / f"{name}.mp4").exists()


def test_same_stem_does_not_overwrite(window, tmp_path):
    window._add_paths([make_video(tmp_path / "a.mov"), make_video(tmp_path / "a.mkv")])
    assert convert(window) == [app.S_DONE] * 2
    assert (tmp_path / "a_converted.mp4").exists()
    assert (tmp_path / "a_converted (1).mp4").exists()


def test_original_name_never_overwrites_source(window, tmp_path):
    source = tmp_path / "a.mp4"
    make_video(source)
    before = source.read_bytes()
    window.suffix_combo.current(len(app.SUFFIX_CHOICES) - 1)  # 使用原檔名
    window._add_paths([str(source)])
    assert convert(window) == [app.S_DONE]
    assert source.read_bytes() == before
    assert (tmp_path / "a (1).mp4").exists()


def test_output_directory(window, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    window._set_output_dir(str(out))
    window._add_paths([make_video(tmp_path / "a.mov")])
    assert convert(window) == [app.S_DONE]
    assert [p.name for p in out.iterdir()] == ["a_converted.mp4"]


@pytest.mark.parametrize("size, tags", [
    ("64x48", ":color_primaries=bt2020:colorspace=bt2020nc"),
    ("64x48", ""),  # 只有曲線標籤
    ("65x49", ":color_primaries=bt2020:colorspace=bt2020nc"),
])
def test_hdr_is_converted_to_bt709(window, tmp_path, size, tags):
    if not app.supports_tonemap():
        pytest.skip("此 ffmpeg 沒有 zscale")
    source = make_video(tmp_path / "hdr.mkv", size=size, extra=(
        "-c:v", "ffv1", "-pix_fmt", "yuv420p10le", "-color_trc", "arib-std-b67",
        # 6.1 看編碼器參數，較新的 ffmpeg 看影格標籤，兩邊都要標
        "-vf", f"format=yuv420p10le,setparams=color_trc=arib-std-b67{tags}"))
    assert app.probe_media(source).is_hdr
    window._add_paths([source])
    assert convert(window) == [app.S_DONE]
    stream = video_stream(tmp_path / "hdr_converted.mp4")
    assert stream["pix_fmt"] == "yuv420p"
    assert stream["color_transfer"] == stream["color_primaries"] == "bt709"


def test_failure_continues_and_can_retry(window, tmp_path):
    bad = tmp_path / "bad.mov"
    bad.write_bytes(b"not a video")
    window._add_paths([str(bad), make_video(tmp_path / "good.mov")])
    assert convert(window) == [app.S_ERROR, app.S_DONE]
    assert output_text(window, 0)
    assert not list(tmp_path.glob("bad_*"))
    make_video(bad)
    window._retry_unfinished()
    assert convert(window) == [app.S_DONE] * 2


def test_audio_only_file_reports_reason(window, tmp_path):
    source = tmp_path / "audio.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1",
                    str(source)], check=True)
    window._add_paths([str(source)])
    assert convert(window) == [app.S_ERROR]
    assert "沒有影像軌" in output_text(window, 0)


def start_long_job(window, tmp_path):
    source = make_video(tmp_path / "long.mov", size="1280x720", seconds=60,
                        extra=("-preset", "ultrafast"))
    window.preset_combo.current(2)  # veryslow，確保來得及中途停止
    window._add_paths([source])
    window._start_all()
    wait_until(window, lambda: list(tmp_path.glob("*.part")))


def test_stop_keeps_existing_files_and_removes_partial(window, tmp_path):
    existing = tmp_path / "long_converted.mp4"
    existing.write_bytes(b"keep me")
    start_long_job(window, tmp_path)
    window._add_paths([make_video(tmp_path / "next.mov")])
    window._stop_all_jobs()
    wait_until(window, lambda: not window._running)
    assert [i["status"] for i in window._queue] == [app.S_CANCELLED] * 2
    assert existing.read_bytes() == b"keep me"
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "long.mov", "long_converted.mp4", "next.mov"]


def test_close_while_converting(window, tmp_path, monkeypatch):
    start_long_job(window, tmp_path)
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: False)
    assert not window.close()
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    assert window.close()
    assert [p.name for p in tmp_path.iterdir()] == ["long.mov"]


def test_missing_ffmpeg_is_reported_once(window, tmp_path, monkeypatch):
    warnings = []
    monkeypatch.setattr(app, "missing_tools", lambda: ["ffmpeg"])
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: warnings.append(a))
    window._add_paths([make_video(tmp_path / "a.mov")])
    window._start_all()
    assert len(warnings) == 1 and not window._running
    assert window._queue[0]["status"] == app.S_PENDING


def test_many_files_load_durations(window, tmp_path):
    source = make_video(tmp_path / "0.mov")
    data = open(source, "rb").read()
    for i in range(1, 15):
        (tmp_path / f"{i}.mov").write_bytes(data)
    window._add_paths(app.collect_video_files([str(tmp_path)]))
    wait_until(window, lambda: not window._duration_loaders)
    assert all(item["duration"] > 0 for item in window._queue)


def test_drop_files_and_folders(window, tmp_path):
    assert window.root.tk.call("package", "present", "tkdnd")  # 拖放元件確實有載入
    folder = tmp_path / "有 空格"
    folder.mkdir()
    dropped = [folder, tmp_path / "b {1}.MP4", tmp_path / "c.txt"]
    for path in (folder / "a.mov", *dropped[1:]):
        path.touch()

    class Event:
        action = "copy"
        data = tkinter._join([str(p) for p in dropped])  # tkdnd 傳來的是 Tcl 清單字串

    window._on_drop(Event)
    assert [item["path"] for item in window._queue] == [
        str(folder / "a.mov"), str(tmp_path / "b {1}.MP4")]


def test_remove_and_clear(window, tmp_path):
    paths = [tmp_path / f"{i}.mov" for i in range(3)]
    for path in paths:
        path.touch()
    window._add_paths(paths)
    window.table.selection_set(window._queue[1]["id"])
    window._remove_selected()
    assert [item["path"] for item in window._queue] == [str(paths[0]), str(paths[2])]
    assert [str(window.table.set(i["id"], app.COL_NUM)) for i in window._queue] == ["1", "2"]
    window._clear_queue()
    assert not window._queue and not window.table.get_children()
