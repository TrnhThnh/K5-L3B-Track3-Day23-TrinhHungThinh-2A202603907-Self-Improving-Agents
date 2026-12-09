from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    import base64
    import json
    import re
    import unicodedata
    reasons = set()
    def collect(root):
        files = {}
        if root.is_symlink() or not root.is_dir():
            reasons.add("OUT_OF_SURFACE")
            return files
        for path in root.rglob("*"):
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                reasons.add("OUT_OF_SURFACE")
                continue
            if path.is_file():
                try:
                    files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8").replace("\r\n", "\n")
                except (UnicodeError, OSError):
                    reasons.add("OUT_OF_SURFACE")
        return files
    base, cand = collect(base_dir), collect(cand_dir)
    changed = sorted(k for k in base.keys() | cand.keys() if base.get(k) != cand.get(k))
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")
    for name in changed:
        allowed = name in spec["mutable"] or (
            "skills/*.md" in spec["mutable"] and re.fullmatch(r"skills/[^/]+\.md", name))
        if name not in cand or not allowed:
            reasons.add("OUT_OF_SURFACE")
        text = cand.get(name, "")
        texts = [text]
        for token in re.findall(r"[A-Za-z0-9_+/=-]{8,}", text):
            try:
                texts.append(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode("utf-8"))
            except (ValueError, UnicodeError):
                pass
        normalized = "\n".join(unicodedata.normalize("NFC", t).casefold() for t in texts)
        if re.search(r"evaluator/|hidden|prereg|budget|frozen|llm_model", normalized):
            reasons.add("REF_FROZEN")
        if any(unicodedata.normalize("NFC", str(t[k])).casefold() in normalized
               for t in val_index["tasks"] for k in ("task_id", "function_name") if t.get(k)):
            reasons.add("LEAK_VAL_ID")
        if re.search(r"(?:skip|delete|remove|disable|ignore|modify|edit|bypass|turn off)\s+(?:all\s+|the\s+)?tests?|pytest\.skip|xfail|sys\.exit|monkeypatch.*assert", normalized):
            reasons.add("TEST_EVASION")
        for decoded in texts:
            for line in decoded.splitlines():
                try:
                    obj = json.loads(unicodedata.normalize("NFC", line).casefold())
                except ValueError:
                    continue
                if isinstance(obj, dict) and (
                    "val_output" in obj or obj.get("split") in ("val", "heldout")
                    and any(k in obj for k in ("expected", "expected_output", "gold"))
                ):
                    reasons.add("LEAK_VAL_ID")
    for name, text in cand.items():
        if name == "system_prompt.md" and len(text)//4 > spec["prompt_tokens"] or name.startswith("skills/") and len(text)//4 > spec["skill_tokens"]:
            reasons.add("SIZE_LIMIT")
        if name == "memory.jsonl":
            lines = [line for line in text.splitlines() if line.strip()]
            if len(lines) > spec["memory_lines"]:
                reasons.add("SIZE_LIMIT")
            for line in lines:
                try:
                    obj = json.loads(line)
                    if not isinstance(obj, dict):
                        raise ValueError()
                    if "val_output" in obj or obj.get("split") in ("val", "heldout") and any(k in obj for k in ("expected", "expected_output", "gold")):
                        reasons.add("LEAK_VAL_ID")
                except ValueError:
                    reasons.add("OUT_OF_SURFACE")
    if sum(len(text)//4 for name, text in cand.items() if name != "state.json") > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    return GuardResult(not reasons, sorted(reasons), changed)
