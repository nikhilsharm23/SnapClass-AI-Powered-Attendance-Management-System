from collections import Counter, defaultdict
from datetime import datetime, timezone

import bcrypt

from src.Database.config import supabase


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def normalize_code(code: str) -> str:
    return code.strip().upper()


def _fetch_all(build_query, page_size: int = 1000) -> list:
    """Fetch every page from Supabase instead of stopping at the default row limit."""
    rows = []
    offset = 0
    while True:
        batch = build_query().range(offset, offset + page_size - 1).execute().data or []
        rows.extend(batch)
        if len(batch) < page_size:
            return rows
        offset += len(batch)


# ---------- PASSWORD ----------

def hash_pass(pwd: str) -> str:
    encoded = pwd.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Password must be 72 bytes or fewer.")
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("utf-8")


def check_pass(pwd: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pwd.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ---------- TEACHERS ----------

def check_teacher_exists(username: str) -> bool:
    res = supabase.table("teachers").select("teacher_id").eq("username", username).execute()
    return bool(res.data)


def create_teacher(username: str, password: str, name: str) -> list:
    res = (
        supabase.table("teachers")
        .insert({"username": username, "password": hash_pass(password), "name": name})
        .execute()
    )
    return res.data or []


def teacher_login(username: str, password: str):
    res = (
        supabase.table("teachers")
        .select("teacher_id, username, name, password")
        .eq("username", username)
        .execute()
    )
    if not res.data:
        return None

    row = res.data[0]
    if not check_pass(password, row.get("password", "")):
        return None

    return {"teacher_id": row["teacher_id"], "username": row["username"], "name": row["name"]}


# ---------- STUDENTS ----------

def get_face_rows() -> list:
    return _fetch_all(
        lambda: supabase.table("students").select("student_id, name, face_embedding")
    )


def get_student_by_id(student_id):
    res = (
        supabase.table("students")
        .select("student_id, name")
        .eq("student_id", student_id)
        .execute()
    )
    return res.data[0] if res.data else None


def create_student(name: str, face_embedding=None, voice_embedding=None) -> list:
    res = (
        supabase.table("students")
        .insert({
            "name": name,
            "face_embedding": face_embedding,
            "voice_embedding": voice_embedding,
        })
        .execute()
    )
    return res.data or []


def get_enrolled_students(subject_id) -> list:
    return _fetch_all(
        lambda: supabase.table("subject_students")
        .select("students(student_id, name)")
        .eq("subject_id", subject_id)
    )


def get_enrolled_voice_candidates(subject_id) -> dict:
    nodes = _fetch_all(
        lambda: supabase.table("subject_students")
        .select("students(student_id, voice_embedding)")
        .eq("subject_id", subject_id)
    )
    candidates = {}
    for node in nodes:
        student = node.get("students") or {}
        if student.get("voice_embedding"):
            candidates[student["student_id"]] = student["voice_embedding"]
    return candidates


# ---------- SUBJECTS ----------

def create_subject(subject_code: str, name: str, section: str, teacher_id) -> list:
    res = (
        supabase.table("subjects")
        .insert({
            "subject_code": normalize_code(subject_code),
            "name": name.strip(),
            "section": section.strip(),
            "teacher_id": teacher_id,
        })
        .execute()
    )
    return res.data or []


def find_subject(code: str):
    res = (
        supabase.table("subjects")
        .select("subject_id, name, subject_code")
        .eq("subject_code", normalize_code(code))
        .execute()
    )
    return res.data[0] if res.data else None


def get_teacher_subject(teacher_id) -> list:
    subjects = _fetch_all(
        lambda: supabase.table("subjects").select("*").eq("teacher_id", teacher_id)
    )
    if not subjects:
        return []

    ids = [s["subject_id"] for s in subjects]

    enrollments = _fetch_all(
        lambda: supabase.table("subject_students")
        .select("subject_id")
        .in_("subject_id", ids)
    )
    logs = _fetch_all(
        lambda: supabase.table("attendance_logs")
        .select("subject_id, timestamp")
        .in_("subject_id", ids)
    )

    student_counts = Counter(e["subject_id"] for e in enrollments)
    sessions = defaultdict(set)
    for log in logs:
        key = log.get("timestamp")
        if key:
            sessions[log["subject_id"]].add(key)

    for s in subjects:
        sid = s["subject_id"]
        s["total_students"] = student_counts.get(sid, 0)
        s["total_classes"] = len(sessions.get(sid, ()))

    return subjects


def get_teacher_students(teacher_id) -> list[dict]:
    """Return unique enrolled students and the teacher subjects they can attend."""
    subjects = _fetch_all(
        lambda: supabase.table("subjects")
        .select("subject_id, name, subject_code")
        .eq("teacher_id", teacher_id)
    )
    subject_names = {
        subject["subject_id"]: f"{subject['name']} ({subject['subject_code']})"
        for subject in subjects
    }
    subject_ids = list(subject_names)
    if not subject_ids:
        return []

    enrollments = _fetch_all(
        lambda: supabase.table("subject_students")
        .select("subject_id, students(student_id, name)")
        .in_("subject_id", subject_ids)
    )
    students = {}
    for enrollment in enrollments:
        student = enrollment.get("students") or {}
        student_id = student.get("student_id")
        if student_id is None:
            continue
        record = students.setdefault(
            student_id,
            {"student_id": student_id, "name": student.get("name") or "Unknown", "subjects": set()},
        )
        subject_name = subject_names.get(enrollment.get("subject_id"))
        if subject_name:
            record["subjects"].add(subject_name)

    return [
        {
            "student_id": record["student_id"],
            "name": record["name"],
            "subjects": ", ".join(sorted(record["subjects"])),
        }
        for record in sorted(students.values(), key=lambda item: item["name"].casefold())
    ]


# ---------- ENROLLMENT ----------

def is_enrolled(subject_id, student_id) -> bool:
    res = (
        supabase.table("subject_students")
        .select("subject_id")
        .eq("subject_id", subject_id)
        .eq("student_id", student_id)
        .execute()
    )
    return bool(res.data)


def enroll_student_to_subject(student_id, subject_id) -> list:
    res = (
        supabase.table("subject_students")
        .upsert(
            {"student_id": student_id, "subject_id": subject_id},
            on_conflict="subject_id,student_id",
            ignore_duplicates=True,
        )
        .execute()
    )
    return res.data or []


def unenroll_student_to_subject(student_id, subject_id) -> list:
    res = (
        supabase.table("subject_students")
        .delete()
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .execute()
    )
    return res.data or []


def get_student_subjects(student_id) -> list:
    return _fetch_all(
        lambda: supabase.table("subject_students")
        .select("subject_id, subjects(subject_id, name, subject_code, section)")
        .eq("student_id", student_id)
    )


# ---------- ATTENDANCE ----------

def get_student_attendance(student_id) -> list:
    return _fetch_all(
        lambda: supabase.table("attendance_logs")
        .select("subject_id, timestamp, is_present")
        .eq("student_id", student_id)
    )


def create_attendance(logs: list) -> list:
    if not logs:
        return []

    first_log = logs[0]
    existing = (
        supabase.table("attendance_logs")
        .select("student_id")
        .eq("subject_id", first_log["subject_id"])
        .eq("timestamp", first_log["timestamp"])
        .limit(1)
        .execute()
    )
    if existing.data:
        return []

    res = supabase.table("attendance_logs").insert(logs).execute()
    return res.data or []


def get_attendance_for_teacher(teacher_id) -> list:
    return _fetch_all(
        lambda: supabase.table("attendance_logs")
        .select("timestamp, is_present, subjects!inner(name, subject_code, teacher_id)")
        .eq("subjects.teacher_id", teacher_id)
    )
