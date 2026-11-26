"""
One-off data fix: some historical Lesson.content_blocks have formula blocks
saved as {"type": "formula", "content": "..."} instead of the correct
{"type": "formula", "latex": "..."} -- LessonRenderer/FormulaPreview read
`block.latex`, so every one of these crashed the whole page with no error
boundary above it (a blank screen for the student, for every lesson that
had one). The admin lesson editor and the docx bulk-importer both already
write `latex` correctly, so this is purely legacy data, not a recurring
bug -- this script normalizes it once.

Safe to re-run: a block that already has `latex` set is left untouched.

Usage (from backend/, venv active):
    venv\\Scripts\\python.exe fix_formula_blocks.py
"""
from app.database import SessionLocal
from app.models import Lesson, ProblemSubmission


def fix_blocks(blocks):
    """Returns a BRAND NEW list/dicts (never mutates the input in place) --
    SQLAlchemy's plain JSON column type doesn't track in-place mutation of
    nested dicts/lists, so reassigning the same (mutated) object back to the
    attribute can silently no-op. A genuinely new object guarantees the
    UPDATE is actually issued."""
    if not blocks:
        return blocks, 0
    changed = 0
    new_blocks = []
    for b in blocks:
        if b.get("type") == "formula" and not b.get("latex") and b.get("content"):
            nb = {k: v for k, v in b.items() if k != "content"}
            nb["latex"] = b["content"]
            new_blocks.append(nb)
            changed += 1
        else:
            new_blocks.append(dict(b))
    return new_blocks, changed


if __name__ == "__main__":
    db = SessionLocal()

    lessons = db.query(Lesson).all()
    lesson_rows_fixed = 0
    lesson_blocks_fixed = 0
    for l in lessons:
        new_blocks, changed = fix_blocks(l.content_blocks)
        if changed:
            l.content_blocks = new_blocks
            lesson_rows_fixed += 1
            lesson_blocks_fixed += changed
    db.commit()
    print(f"Lessons: fixed {lesson_blocks_fixed} formula block(s) across {lesson_rows_fixed} lesson row(s).")

    subs = db.query(ProblemSubmission).all()
    sub_rows_fixed = 0
    sub_blocks_fixed = 0
    for s in subs:
        new_blocks, changed = fix_blocks(s.content_blocks)
        if changed:
            s.content_blocks = new_blocks
            sub_rows_fixed += 1
            sub_blocks_fixed += changed
    db.commit()
    print(f"Problem submissions: fixed {sub_blocks_fixed} formula block(s) across {sub_rows_fixed} row(s).")

    db.close()
