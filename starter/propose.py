from pathlib import Path

# Cho sẵn trong harness/proposals.py: schema Proposal, bộ đọc JSON nghiêm ngặt và
# hàm ghi diff cùng metadata. Nên đọc trước khi viết hai hàm bên dưới.
from harness.proposals import Proposal, parse_proposal, write_candidate_record


def build_reflection_prompt(clusters: list[dict], config_dir: Path, max_cards: int = 3) -> list[dict]:
    """Nhận các cụm dev và snapshot v0, trả messages chứa role và content.

    Message cuối có content là chuỗi JSON với 3 khóa split ("dev"), cards và
    config. Card lấy từ các cụm đầu danh sách theo đúng thứ tự nhận vào, tối
    đa min(3, max_cards) và không âm. Mỗi card có key, count (len task_ids) và
    events tóm tắt từ dev (chỉ giữ suite, passed, attempt, failed_tags).
    config ánh xạ đường dẫn tương đối (system_prompt.md, skills/*.md,
    memory.jsonl) sang nội dung của snapshot. Không gửi nội dung test hoặc
    metadata riêng của evaluator. Từ chối cụm ngoài dev
    bằng ValueError. Ví dụ 5 cụm dev với max_cards=9 cho tối đa 3 card.

    Xem docs/GUIDE.md § CP3, docs/CONTRACTS.md § Proposer.
    """
    import json
    if any(c.get("split") != "dev" or any(e.get("split") != "dev" for e in c.get("evidence", [])) for c in clusters):
        raise ValueError("Only dev evidence is accepted")
    cards = [{"key": c["key"], "count": len(c["task_ids"]),
              "events": [{k: e["event"][k] for k in ("suite", "passed", "attempt", "failed_tags") if k in e["event"]}
                         for e in c.get("evidence", [])]} for c in clusters[:max(0, min(3, max_cards))]]
    config = {p.relative_to(config_dir).as_posix(): p.read_text(encoding="utf-8")
              for p in sorted(config_dir.rglob("*")) if p.is_file() and
              (p.relative_to(config_dir).as_posix() in ("system_prompt.md", "memory.jsonl") or
               p.parent == config_dir / "skills" and p.suffix == ".md")}
    return [{"role": "system", "content": "Propose one configuration improvement based only on dev evidence. Return a Proposal JSON object."},
            {"role": "user", "content": json.dumps(dict(split="dev", cards=cards, config=config), ensure_ascii=False)}]


def make_candidate(proposal: Proposal, base_dir: Path, out_dir: Path) -> Path:
    """Áp Proposal lên bản sao snapshot base_dir và trả đường dẫn out_dir.

    Tạo đúng 1 thay đổi cấu hình, rồi gọi write_candidate_record(out_dir,
    proposal, before, after) với nội dung trước và sau của target_file để ghi
    diff cạnh out_dir và results/candidate.json. edit_prompt và add_skill thay
    hoặc tạo cả tệp, add_memory nối vào cuối memory.jsonl. Không sửa
    state.json: checksum memory do bước release tính lại, sửa ở đây sẽ thành
    tệp đổi thứ hai và bị guard từ chối. Giữ nguyên các tệp khác. Từ chối ghi đè thư mục
    ứng viên, skill trùng và thay đổi rỗng bằng ValueError. Lỗi đọc hoặc ghi
    có thể gây OSError. Ví dụ nối 3 dòng memory chỉ đổi 1 tệp và sinh 1 diff.

    Xem docs/GUIDE.md § CP3, docs/CONTRACTS.md § Proposer.
    """
    import json
    import shutil
    from dataclasses import asdict
    proposal = parse_proposal(json.dumps(asdict(proposal)))
    if out_dir.exists():
        raise ValueError("Candidate already exists")
    target = base_dir / proposal.target_file
    if proposal.change_type == "add_skill" and target.exists():
        raise ValueError("Skill already exists")
    before = target.read_text(encoding="utf-8") if target.exists() else ""
    after = ((before + ("" if not before or before.endswith("\n") else "\n") + proposal.content.strip() + "\n")
             if proposal.change_type == "add_memory" else proposal.content)
    if before == after:
        raise ValueError("Empty change")
    shutil.copytree(base_dir, out_dir)
    dest = out_dir / proposal.target_file
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(after, encoding="utf-8", newline="\n")
    write_candidate_record(out_dir, proposal, before, after)
    return out_dir
