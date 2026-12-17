"""Phase 4: static checks of the Chrome extension (manifest, privacy rules).
DOM behaviour is tested in a real browser page: tests/extension/detect_test.html."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "src" / "extension"
MANIFEST = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))
JS = {p.name: p.read_text(encoding="utf-8") for p in EXT.glob("*.js")}


def test_manifest_v3_and_files_exist():
    assert MANIFEST["manifest_version"] == 3
    files = [MANIFEST["background"]["service_worker"], MANIFEST["options_page"],
             MANIFEST["action"]["default_popup"], "popup.js", "logo.svg"]
    for cs in MANIFEST["content_scripts"]:
        files += cs["js"]
    for f in files:
        assert (EXT / f).is_file(), f


def test_minimal_permissions():
    # activeTab + scripting: the popup may add the content script to the one tab the
    # user clicked the toolbar icon on (tabs that were open before install), nothing more.
    assert set(MANIFEST["permissions"]) == {"activeTab", "contextMenus", "scripting", "storage"}
    for bad in ("tabs", "history", "cookies", "webRequest", "<all_urls>", "clipboardRead",
                "downloads", "identity", "debugger"):
        assert bad not in MANIFEST["permissions"]
    assert MANIFEST["host_permissions"] == ["http://127.0.0.1:5000/*", "http://localhost:5000/*"]


def test_script_injected_only_from_popup_click():
    for name, src in JS.items():
        if "executeScript" in src:
            assert name == "popup.js", name
    pop = JS["popup.js"]
    assert pop.index('btn.addEventListener("click"') < pop.index("executeScript")
    assert "target: { tabId: tab.id }" in pop and "allFrames" not in pop
    assert 'files: FILES' in pop and 'const FILES = ["i18n.js", "detect.js", "content.js"]' in pop


def test_top_frame_only_and_scripts_order():
    cs = MANIFEST["content_scripts"][0]
    assert cs["all_frames"] is False
    assert cs["js"] == ["i18n.js", "detect.js", "content.js"]


def test_no_key_or_model_in_extension():
    blob = "\n".join(JS.values()) + (EXT / "options.html").read_text(encoding="utf-8")
    for bad in ("TRUERATE_API_KEY", "Authorization", "Bearer", "/v1/embeddings", "bharatgen.com", "api_key"):
        assert bad not in blob, bad


def test_page_text_never_stored_or_logged():
    for name, src in JS.items():
        assert "console." not in src, name
        assert "localStorage" not in src and "sessionStorage" not in src and "indexedDB" not in src, name
        # chrome.storage.sync.set only in the options page, with the two settings
        if "storage.sync.set" in src:
            assert name == "options.js"
            assert re.search(r"storage\.sync\.set\(\{\s*backendUrl: origin, lang:", src)
    assert "storage.local" not in "".join(JS.values())


def test_no_innerhtml_in_content_scripts():
    for name in ("content.js", "detect.js"):
        assert "innerHTML" not in JS[name] and "insertAdjacentHTML" not in JS[name]


def test_only_check_endpoint_called():
    calls = re.findall(r"fetch\(([^,]+)", JS["background.js"])
    assert calls == ["url + path"]
    assert set(re.findall(r'post\("(/api/[a-z]+)"', JS["background.js"])) == {"/api/check", "/api/page"}
    assert re.findall(r'request\("(/api/[a-z]+)", null', JS["background.js"]) == ["/api/health"]
    assert all("fetch(" not in JS[f] for f in ("content.js", "detect.js", "popup.js"))


def test_nothing_sent_before_click():
    src = JS["content.js"]
    # the only places that send text: the Check button handler and the context-menu fallback
    assert src.count('send({ type: "aslirate-check"') == 1
    assert 'check.addEventListener("click", () => runPageCheck(' in src
    # the whole-page check starts only from the toolbar popup's button
    assert src.count('send({ type: "aslirate-page"') == 1
    assert 'msg.type !== "aslirate-scan"' in src and "aslirate-scan" in JS["popup.js"]
    assert 'addEventListener("click"' in JS["popup.js"]


def test_context_menu_label_and_limits_documented():
    assert '"Check with AsliRate"' in JS["background.js"]
    readme = (EXT / "README.md").read_text(encoding="utf-8")
    for word in ("images", "canvas", "iframes", "password", "never stored"):
        assert word in readme.lower() or word in readme


def test_prompt_strings_all_languages():
    src = JS["i18n.js"]
    for lang in ("en:", "hi:", "mr:"):
        assert lang in src
    assert "Check the real cost of this offer?" in src
