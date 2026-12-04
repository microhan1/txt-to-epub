"""v0.3.1 "Did this help?": one line under the status after a run that saved an EPUB.

Hub instruction 2026-12-04 (tool-ask): count the runs that saved at least one EPUB in
settings.json (a number and an off flag, nothing else). From the third on, the status
area shows the question with [Feedback & suggestions] and [Don't show again]. No new
window, no focus taken. Either button turns it off for good.

No test opens a browser (webbrowser.open is a fake), touches the network (conftest.py
blocks urlopen; sockets are refused and counted here) or writes the user's settings.json
(SETTINGS_PATH points into tmp_path and save_settings is captured).
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.parse
import webbrowser

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import conftest  # noqa: E402
import i18n  # noqa: E402
import prefs as prefs_mod  # noqa: E402
import update_check as uc  # noqa: E402
import version  # noqa: E402

SLUG = "txttoepub"
ASK_KO = "https://chaekgalpi.co.kr/tools/txttoepub?utm_source=app&utm_medium=ask&v={v}#feedback"
ASK_EN = "https://chaekgalpi.co.kr/en/tools/txttoepub?utm_source=app&utm_medium=ask&v={v}#feedback"
TEXTS = {  # hub instruction section 2, the same as the web version
    "ko": ("도움이 됐나요? 써 보신 소감이나 바라는 점을 들려주세요.", "의견·제안 보내기", "다시 보지 않기"),
    "en": ("Did this help? Tell us how it went or what you would like.", "Feedback & suggestions", "Don't show again"),
    "ja": ("お役に立ちましたか？使ってみたご感想やご要望をお聞かせください。", "ご意見・ご提案を送る", "今後表示しない"),
    "zh-CN": ("有帮助吗？欢迎告诉我们使用感受或建议。", "发送意见和建议", "不再显示"),
}


# ---------------------------------------------------------------- no network at all
_sockets: list[str] = []


@pytest.fixture(autouse=True)
def no_sockets(monkeypatch):
    _sockets.clear()

    def refuse(name):
        def fake(*a, **k):
            _sockets.append(name)
            raise OSError(f"network blocked in tests: {name}")
        return fake

    monkeypatch.setattr(socket.socket, "connect", refuse("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", refuse("connect"))
    monkeypatch.setattr(socket, "create_connection", refuse("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", refuse("getaddrinfo"))
    yield
    assert _sockets == [], f"socket calls: {_sockets}"
    assert conftest._attempts == [], f"urlopen calls: {conftest._attempts}"


# ---------------------------------------------------------------- a. counting (no window)
def test_first_and_second_success_show_nothing_the_third_does():
    p = prefs_mod.Prefs()
    assert [prefs_mod.count_success(p) for _ in range(5)] == [False, False, True, True, True]
    assert p.ask_count == 5


def test_once_off_it_never_shows_and_stops_counting():
    p = prefs_mod.Prefs(ask_count=7, ask_off=True)
    assert prefs_mod.count_success(p) is False and p.ask_count == 7


def test_count_is_capped_and_a_negative_count_starts_over():
    p = prefs_mod.Prefs(ask_count=prefs_mod.ASK_COUNT_MAX)
    assert prefs_mod.count_success(p) and p.ask_count == prefs_mod.ASK_COUNT_MAX
    p = prefs_mod.Prefs(ask_count=-5)
    assert not prefs_mod.count_success(p) and p.ask_count == 1


@pytest.mark.parametrize("raw, count, off", [
    ({}, 0, False),
    ({"ask_count": 4, "ask_off": True}, 4, True),
    ({"ask_count": "4", "ask_off": "yes"}, 0, False),   # wrong types fall back
    ({"ask_count": True, "ask_off": 1}, 0, False),      # a bool is not a count, 1 is not a flag
    ({"ask_count": -3}, 0, False),
    ({"ask_count": 10 ** 12}, prefs_mod.ASK_COUNT_MAX, False),
    ({"ask_count": 2.5}, 0, False),
])
def test_settings_file_values_are_checked(tmp_path, monkeypatch, raw, count, off):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setattr(i18n, "SETTINGS_PATH", str(path))
    p = prefs_mod.load()
    assert (p.ask_count, p.ask_off) == (count, off)


def test_only_a_number_and_a_flag_are_stored(tmp_path, monkeypatch):
    monkeypatch.setattr(i18n, "SETTINGS_PATH", str(tmp_path / "settings.json"))
    p = prefs_mod.Prefs()
    prefs_mod.count_success(p)
    prefs_mod.save(p)
    data = json.load(open(i18n.SETTINGS_PATH, encoding="utf-8"))
    assert data["ask_count"] == 1 and data["ask_off"] is False
    assert {k for k in data if k.startswith("ask")} == {"ask_count", "ask_off"}


# ---------------------------------------------------------------- b. the address
@pytest.mark.parametrize("lang, expected", [("ko", ASK_KO), ("en", ASK_EN), ("ja", ASK_EN), ("zh-CN", ASK_EN)])
def test_ask_address_per_ui_language(lang, expected):
    assert uc.feedback_url(SLUG, version.APP_VERSION, lang, "ask") == expected.format(v=version.APP_VERSION)


def test_four_languages_give_one_korean_and_three_english_pages():
    urls = [uc.feedback_url(SLUG, version.APP_VERSION, lang, "ask") for lang in i18n.LANGS]
    paths = [urllib.parse.urlsplit(u).path for u in urls]
    assert sorted(paths) == ["/en/tools/txttoepub"] * 3 + ["/tools/txttoepub"]
    for u in urls:
        s = urllib.parse.urlsplit(u)
        q = urllib.parse.parse_qs(s.query)
        assert u.startswith("https://chaekgalpi.co.kr/") and u.endswith("#feedback")
        assert q == {"utm_source": ["app"], "utm_medium": ["ask"], "v": [version.APP_VERSION]}


def test_the_header_link_keeps_utm_medium_feedback():
    assert "utm_medium=feedback&" in uc.feedback_url(SLUG, "0.3.0", "ko")
    assert uc.feedback_url(SLUG, "0.3.0", "ko", "feedback") == uc.feedback_url(SLUG, "0.3.0", "ko")


@pytest.mark.parametrize("medium", ["", "web", "ask&utm_source=web", None, "ASK", 5])
def test_an_unknown_medium_counts_as_feedback(medium):
    assert uc.feedback_url(SLUG, "0.3.0", "en", medium) == uc.feedback_url(SLUG, "0.3.0", "en")


# ---------------------------------------------------------------- c. the window
@pytest.fixture
def app(tmp_path, monkeypatch):
    """A real window, withdrawn; a fake browser; nothing written to the user's settings.json."""
    import gui

    monkeypatch.setattr(i18n, "SETTINGS_PATH", str(tmp_path / "settings.json"))
    saved: dict = {}
    monkeypatch.setattr(i18n, "save_settings", lambda data: saved.update(json.loads(json.dumps(data))))
    infos: list[str] = []
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda title, msg, **k: infos.append(msg))
    warnings: list[str] = []
    monkeypatch.setattr(gui.messagebox, "showwarning", lambda title, msg, **k: warnings.append(msg))
    monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: pytest.fail("unexpected error box"))
    monkeypatch.setattr(gui.update_check, "check_async", lambda *a, **k: None)
    opened: list[str] = []
    browser = {"result": True}

    def fake_open(url, *a, **k):
        opened.append(url)
        return browser["result"]

    monkeypatch.setattr(webbrowser, "open", fake_open)
    before = i18n.current_lang()
    i18n.set_lang("en", persist=False)
    a = gui.App()
    a.root.withdraw()
    a.saved, a.infos, a.warnings, a.opened, a.browser = saved, infos, warnings, opened, browser
    try:
        yield a
    finally:
        a._closing = True
        a.cancel_event.set()
        a.root.destroy()
        i18n.set_lang(before, persist=False)


def shown(a) -> bool:
    a.root.update_idletasks()
    return a.frm_ask.winfo_manager() == "grid"


def succeed(a, count: int = 1) -> None:
    """What the worker hands to the Tk thread at the end of a run."""
    a._set_controls(running=True)
    a.outputs = [f"book{i}.epub" for i in range(count)]
    a._finished(False, count, 0)


def test_window_shows_the_line_from_the_third_success(app):
    assert not shown(app)
    succeed(app)
    assert not shown(app) and app.saved["ask_count"] == 1
    succeed(app, count=4)  # several files in one run count once
    assert not shown(app) and app.saved["ask_count"] == 2
    succeed(app)
    assert shown(app) and app.saved["ask_count"] == 3
    assert len(app.infos) == 3  # the usual "done" box is still there
    assert app.opened == [] and app.warnings == []


def test_failed_cancelled_and_closing_runs_are_not_counted(app):
    for _ in range(5):
        app._set_controls(running=True)
        app.outputs = []
        app._finished(False, 0, 0)          # nothing could be converted
        app._set_controls(running=True)
        app.outputs = ["half.epub"]
        app._finished(True, 1, 0)           # cancelled half way
    assert app.prefs.ask_count == 0 and not shown(app)
    app._closing = True
    succeed(app)
    assert app.prefs.ask_count == 0


def test_the_line_sits_under_the_status_in_the_status_area(app):
    app.prefs.ask_count = 2
    succeed(app)
    info, status = app.frm_ask.grid_info(), app.lbl_status.grid_info()
    assert info["in"] is status["in"]
    assert int(info["row"]) == int(status["row"]) + 1 and int(info["column"]) == 0
    assert app.frm_ask.winfo_toplevel() is app.root      # no window of its own
    assert app.lbl_status.cget("text") == i18n.t("status_done")


def test_the_line_takes_no_focus_and_does_not_block_the_next_run(app):
    app.btn_run.focus_set()
    app.root.update()
    focus = app.root.focus_get()
    app.prefs.ask_count = 2
    succeed(app)
    app.root.update()
    assert shown(app) and app.root.focus_get() is focus
    assert app.btn_run.instate(["!disabled"])
    app._set_controls(running=True)      # the next run starts: the line steps aside
    assert not shown(app)
    app._finished(False, 1, 0)          # and comes back with the next success
    assert shown(app) and app.prefs.ask_count == 4


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_send_opens_the_ask_address_once_and_turns_it_off(app, lang):
    app.cmb_lang.current(i18n.LANGS.index(lang))
    app._on_lang()
    app.prefs.ask_count = 2
    succeed(app)
    assert shown(app)
    app.saved.clear()
    app.btn_ask_send.invoke()
    expected = (ASK_KO if lang == "ko" else ASK_EN).format(v=version.APP_VERSION)
    assert app.opened == [expected]
    assert app.saved["ask_off"] is True and app.prefs.ask_off is True
    assert not shown(app) and app.warnings == []
    for _ in range(3):
        succeed(app)
    assert not shown(app) and app.opened == [expected]


def test_dont_show_again_hides_it_for_good_and_opens_nothing(app):
    app.prefs.ask_count = 2
    succeed(app)
    app.btn_ask_close.invoke()
    assert not shown(app) and app.opened == []
    assert app.saved["ask_off"] is True
    count = app.saved["ask_count"]
    succeed(app)
    assert not shown(app) and app.saved["ask_count"] == count  # off: not even counted


def test_ignoring_it_shows_it_again_next_time(app):
    app.prefs.ask_count = 2
    succeed(app)
    succeed(app)
    assert shown(app) and app.prefs.ask_off is False and app.opened == []


def test_off_in_the_settings_file_means_never(tmp_path, monkeypatch):
    import gui

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"ask_count": 9, "ask_off": True}), encoding="utf-8")
    monkeypatch.setattr(i18n, "SETTINGS_PATH", str(path))
    monkeypatch.setattr(i18n, "save_settings", lambda data: None)
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(gui.update_check, "check_async", lambda *a, **k: None)
    a = gui.App()
    a.root.withdraw()
    try:
        succeed(a)
        assert not shown(a)
    finally:
        a._closing = True
        a.root.destroy()


def test_no_browser_gives_the_address_to_copy_and_stays_off(app):
    app.browser["result"] = False
    app.prefs.ask_count = 2
    succeed(app)
    app.btn_ask_send.invoke()
    url = ASK_EN.format(v=version.APP_VERSION)
    assert app.opened == [url] and len(app.warnings) == 1 and url in app.warnings[0]
    assert app.prefs.ask_off is True and not shown(app)


def test_the_header_link_does_not_touch_the_count(app):
    app.saved.clear()
    app.send_feedback()
    assert app.opened == [uc.feedback_url(SLUG, version.APP_VERSION, "en")]
    assert app.saved == {} and app.prefs.ask_count == 0 and app.prefs.ask_off is False


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_texts_follow_the_language(app, lang):
    app.cmb_lang.current(i18n.LANGS.index(lang))
    app._on_lang()
    q, send, close = TEXTS[lang]
    assert (app.lbl_ask.cget("text"), app.btn_ask_send.cget("text"), app.btn_ask_close.cget("text")) == (q, send, close)
    assert app.lnk_feedback.cget("text") == send  # the header link has the same new name


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_strings_have_no_promise_or_reward(lang):
    strings = json.load(open(os.path.join(ROOT, "lang", f"{lang}.json"), encoding="utf-8"))
    assert (strings["ask_question"], strings["ask_send"], strings["ask_close"]) == TEXTS[lang]
    assert strings["btn_feedback"] == TEXTS[lang][1]
    for key in ("ask_question", "ask_send", "ask_close"):
        assert "http" not in strings[key]


def test_minimum_height_grows_with_the_line_and_shrinks_back(app):
    base = app.root.minsize()[1]
    app.prefs.ask_count = 2
    succeed(app)
    assert app.root.minsize()[1] > base
    app.btn_ask_close.invoke()
    assert app.root.minsize()[1] == base


# ---------------------------------------------------------------- d. a real run
def run_until(a, cond, timeout: float = 30) -> None:
    deadline = time.time() + timeout

    def poll() -> None:
        if cond() or time.time() > deadline:
            a.root.quit()
        else:
            a.root.after(20, poll)

    a.root.after(20, poll)
    a.root.mainloop()


def test_three_real_conversions_bring_the_line(app, tmp_path):
    src = tmp_path / "책.txt"
    src.write_text("제1장 시작\n\n본문입니다.\n\n제2장 끝\n\n또 본문.\n", encoding="utf-8")
    app.add_paths([str(src)])
    run_until(app, lambda: bool(app.files) and not any(f.loading for f in app.files), 15)
    for n in (1, 2, 3):
        app.run()
        run_until(app, lambda: not (app.worker and app.worker.is_alive()), 30)
        app.root.update()
        assert app.prefs.ask_count == n and os.path.isfile(app.outputs[0])
        assert shown(app) is (n >= 3)
    assert app.opened == [] and len(app.infos) == 3
