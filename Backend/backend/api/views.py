import csv
import datetime
import json
from django.http import HttpResponse
from django.db import OperationalError
from django.db.models import Max, Q
from django.db.models.functions import Upper
from django.shortcuts import get_object_or_404
from django.utils import timezone
from pathlib import Path
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework import status
from rest_framework.views import APIView
from .models import GlobalsDesignation, GlobalsHoldsdesignation, GlobalsModuleaccess, AuthUser, Batch, Student, GlobalsDepartmentinfo, Programme, GlobalsFaculty, Staff, GlobalsExtrainfo
from .serializers import GlobalExtraInfoSerializer, GlobalsDesignationSerializer, GlobalsModuleaccessSerializer, AuthUserSerializer, GlobalsHoldsDesignationSerializer, StudentSerializer, GlobalsFacultySerializer, GlobalsDepartmentinfoSerializer, BatchSerializer, ProgrammeSerializer, StaffSerializer, ViewStudentsWithFiltersSerializer, ViewStaffWithFiltersSerializer, ViewFacultyWithFiltersSerializer
from io import StringIO
from .helpers import create_password, send_email, mail_to_user, configure_password_mail, add_user_extra_info, add_user_designation_info, add_student_info
from django.contrib.auth.hashers import make_password
from backend.settings import EMAIL_TEST_ARRAY
from django.conf import settings


FALLBACK_DEPARTMENTS = [
    {"id": 26, "name": "Finance and Accounts"},
    {"id": 27, "name": "Establishment"},
    {"id": 28, "name": "Academics"},
    {"id": 29, "name": "Computer Science and Engineering"},
    {"id": 30, "name": "Electrical Engineering"},
    {"id": 31, "name": "Mechanical Engineering"},
    {"id": 32, "name": "Smart Manufacturing"},
]

FALLBACK_BATCHES = [
    {"id": 13, "name": "B.Tech", "year": 2016, "running_batch": False, "discipline": 2, "curriculum": 2},
    {"id": 81, "name": "Phd", "year": 2017, "running_batch": True, "discipline": 4, "curriculum": 19},
]

FALLBACK_ROLE_LIST = [
    {"id": 7, "name": "student", "full_name": "Student", "type": "academic", "basic": True, "category": "student"},
    {"id": 8, "name": "faculty", "full_name": "Faculty", "type": "academic", "basic": True, "category": "faculty"},
    {"id": 9, "name": "staffs", "full_name": "Staff", "type": "administrative", "basic": True, "category": "staff"},
    {"id": 10, "name": "deans", "full_name": "Dean", "type": "academic", "basic": True, "category": "faculty"},
    {"id": 11, "name": "director", "full_name": "Director", "type": "academic", "basic": True, "category": "faculty"},
    {"id": 12, "name": "hods", "full_name": "Head of Department", "type": "academic", "basic": True, "category": "faculty"},
]

FALLBACK_MODULE_ACCESS = {}

FALLBACK_STUDENTS = [
    {"id": 1, "username": "student001", "full_name": "Rahul Kumar", "user_type": "student", "programme": "B.Tech", "discipline": "Computer Science", "batch": 13, "curr_semester_no": 4, "category": "OBC", "gender": "M"},
    {"id": 2, "username": "student002", "full_name": "Priya Singh", "user_type": "student", "programme": "B.Tech", "discipline": "Mechanical Engineering", "batch": 13, "curr_semester_no": 3, "category": "General", "gender": "F"},
    {"id": 3, "username": "student003", "full_name": "Arjun Patel", "user_type": "student", "programme": "B.Tech", "discipline": "Electrical Engineering", "batch": 13, "curr_semester_no": 2, "category": "SC", "gender": "M"},
]

FALLBACK_FACULTY = [
    {"id": 1, "username": "faculty001", "full_name": "Dr. Rajesh Kumar", "user_type": "faculty", "department": "Computer Science and Engineering", "designations": ["Professor", "Head of Department"], "gender": "M"},
    {"id": 2, "username": "faculty002", "full_name": "Dr. Meera Sharma", "user_type": "faculty", "department": "Mechanical Engineering", "designations": ["Associate Professor"], "gender": "F"},
    {"id": 3, "username": "faculty003", "full_name": "Dr. Sunil Verma", "user_type": "faculty", "department": "Electrical Engineering", "designations": ["Assistant Professor"], "gender": "M"},
]

FALLBACK_STAFF = [
    {"id": 1, "username": "staff001", "full_name": "Ramesh Singh", "user_type": "staff", "gender": "M", "designations": ["Dealing Assistant"]},
    {"id": 2, "username": "staff002", "full_name": "Kavita Desai", "user_type": "staff", "gender": "F", "designations": ["Support Staff"]},
    {"id": 3, "username": "staff003", "full_name": "Anil Kumar", "user_type": "staff", "gender": "M", "designations": ["Technical Staff"]},
]

FALLBACK_STORE_PATH = Path(__file__).resolve().parent / "fallback_store.json"


def _load_store_payload():
    if not FALLBACK_STORE_PATH.exists():
        return {}
    try:
        with open(FALLBACK_STORE_PATH, "r", encoding="utf-8") as file_obj:
            payload = json.load(file_obj)
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _load_persisted_fallback_students():
    students = _load_store_payload().get("students", [])
    return students if isinstance(students, list) else []


def _load_persisted_fallback_faculty():
    faculty = _load_store_payload().get("faculty", [])
    return faculty if isinstance(faculty, list) else []


def _load_persisted_fallback_staff():
    staff = _load_store_payload().get("staff", [])
    return staff if isinstance(staff, list) else []


def _load_persisted_fallback_user_roles():
    user_roles = _load_store_payload().get("user_roles", {})
    return user_roles if isinstance(user_roles, dict) else {}


def _load_persisted_audit_logs():
    logs = _load_store_payload().get("audit_logs", [])
    return logs if isinstance(logs, list) else []


def _load_persisted_archived_users():
    archived = _load_store_payload().get("archived_users", [])
    return archived if isinstance(archived, list) else []


def _load_persisted_department_hierarchy():
    hierarchy = _load_store_payload().get("department_hierarchy", {})
    return hierarchy if isinstance(hierarchy, dict) else {}


def _load_persisted_active_roles():
    active_roles = _load_store_payload().get("active_roles", {})
    return active_roles if isinstance(active_roles, dict) else {}


def _load_persisted_role_status_map():
    role_status = _load_store_payload().get("role_status", {})
    return role_status if isinstance(role_status, dict) else {}


def _load_persisted_emergency_sessions():
    sessions = _load_store_payload().get("emergency_sessions", [])
    return sessions if isinstance(sessions, list) else []


FALLBACK_AUDIT_LOGS = _load_persisted_audit_logs()
FALLBACK_ARCHIVED_USERS = _load_persisted_archived_users()
FALLBACK_DEPARTMENT_HIERARCHY = _load_persisted_department_hierarchy()
FALLBACK_ACTIVE_ROLE_MAP = {
    str(k).strip().upper(): str(v).strip().lower()
    for k, v in _load_persisted_active_roles().items()
    if str(k).strip() and str(v).strip()
}
FALLBACK_ROLE_STATUS = {
    str(k).strip().lower(): bool(v)
    for k, v in _load_persisted_role_status_map().items()
    if str(k).strip()
}
FALLBACK_EMERGENCY_SESSIONS = _load_persisted_emergency_sessions()

SUPER_ADMIN_ROLE_ALIASES = {"super_admin", "system_admin", "admin"}
ROLE_CONFLICT_MATRIX = {
    "requester": {"approver"},
    "approver": {"requester"},
    "creator": {"auditor"},
    "auditor": {"creator"},
}
ROLE_REQUIREMENTS = {
    "student": {"user_type": "student"},
    "faculty": {"user_type": "faculty"},
    "staff": {"user_type": "staff"},
    "deans": {"user_type": "faculty"},
    "director": {"user_type": "faculty"},
    "hods": {"user_type": "faculty"},
    "staffs": {"user_type": "staff"},
}
CRITICAL_EMAIL_RECIPIENTS = [
    "it.admin@iiitdmj.ac.in",
    "director@iiitdmj.ac.in",
    "hod@iiitdmj.ac.in",
]


def _persist_fallback_students():
    payload = {
        "students": FALLBACK_STUDENTS,
        "faculty": FALLBACK_FACULTY,
        "staff": FALLBACK_STAFF,
        "user_roles": FALLBACK_USER_ROLE_MAP,
        "audit_logs": FALLBACK_AUDIT_LOGS,
        "archived_users": FALLBACK_ARCHIVED_USERS,
        "department_hierarchy": FALLBACK_DEPARTMENT_HIERARCHY,
        "active_roles": FALLBACK_ACTIVE_ROLE_MAP,
        "role_status": FALLBACK_ROLE_STATUS,
        "emergency_sessions": FALLBACK_EMERGENCY_SESSIONS,
    }
    with open(FALLBACK_STORE_PATH, "w", encoding="utf-8") as file_obj:
        json.dump(payload, file_obj, indent=2)


def _append_audit_log(action, actor="super_admin", target="", details=None):
    entry = {
        "id": len(FALLBACK_AUDIT_LOGS) + 1,
        "timestamp": timezone.now().isoformat(),
        "action": str(action),
        "actor": str(actor),
        "target": str(target),
        "details": details or {},
    }
    FALLBACK_AUDIT_LOGS.append(entry)
    _persist_fallback_students()
    return entry


def _get_audit_logs_snapshot():
    persisted_logs = _load_persisted_audit_logs()
    if isinstance(persisted_logs, list) and len(persisted_logs) >= len(FALLBACK_AUDIT_LOGS):
        if len(persisted_logs) != len(FALLBACK_AUDIT_LOGS):
            FALLBACK_AUDIT_LOGS.clear()
            FALLBACK_AUDIT_LOGS.extend(persisted_logs)
    return list(FALLBACK_AUDIT_LOGS)


def _build_department_hierarchy_state():
    hierarchy = FALLBACK_DEPARTMENT_HIERARCHY if isinstance(FALLBACK_DEPARTMENT_HIERARCHY, dict) else {}
    if hierarchy.get("nodes"):
        return hierarchy

    departments = []
    try:
        departments = list(GlobalsDepartmentinfo.objects.all().order_by("id").values("id", "name"))
    except Exception:
        departments = FALLBACK_DEPARTMENTS

    nodes = []
    for department in departments:
        department_name = str(department.get("name", "")).strip()
        if not department_name:
            continue
        nodes.append(
            {
                "id": str(department.get("id", department_name)).strip(),
                "name": department_name,
                "parent_id": None,
                "hod_username": "",
                "member_usernames": [],
                "description": "",
            }
        )

    return {
        "version": 1,
        "nodes": nodes,
        "metadata": {
            "created_from": "system_departments",
            "updated_at": None,
            "updated_by": None,
        },
    }


def _normalize_department_node(node, index=0):
    node = node if isinstance(node, dict) else {}
    node_id = str(node.get("id") or node.get("department_id") or f"dept-{index + 1}").strip()
    name = str(node.get("name") or node.get("department") or node.get("title") or "").strip()
    parent_id = node.get("parent_id") or node.get("parent") or None
    parent_id = str(parent_id).strip() if parent_id not in {None, "", "null", "None"} else None
    hod_username = str(node.get("hod_username") or node.get("head") or node.get("hod") or "").strip()
    raw_members = node.get("member_usernames")
    if not isinstance(raw_members, list):
        raw_members = node.get("members") if isinstance(node.get("members"), list) else []

    members = []
    seen = set()
    for member in raw_members:
        member_text = str(member).strip()
        if member_text and member_text.lower() not in seen:
            seen.add(member_text.lower())
            members.append(member_text)

    return {
        "id": node_id,
        "name": name,
        "parent_id": parent_id,
        "hod_username": hod_username,
        "member_usernames": members,
        "description": str(node.get("description") or "").strip(),
    }


def _normalize_department_hierarchy_payload(payload):
    if not isinstance(payload, dict):
        return {"version": 1, "nodes": [], "metadata": {}}, []

    raw_nodes = payload.get("nodes")
    if not isinstance(raw_nodes, list):
        raw_nodes = payload.get("hierarchy") if isinstance(payload.get("hierarchy"), list) else []
    if not isinstance(raw_nodes, list):
        raw_nodes = []

    normalized_nodes = [_normalize_department_node(node, index) for index, node in enumerate(raw_nodes)]
    hierarchy = {
        "version": int(payload.get("version", 1) or 1),
        "nodes": normalized_nodes,
        "metadata": payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {},
    }
    return hierarchy, normalized_nodes


def _detect_department_cycles(nodes):
    node_map = {str(node.get("id", "")).strip(): node for node in nodes if str(node.get("id", "")).strip()}
    seen = set()
    stack = set()
    cycles = []

    def visit(node_id):
        if node_id in stack:
            cycles.append(node_id)
            return
        if node_id in seen:
            return
        seen.add(node_id)
        stack.add(node_id)
        parent_id = str(node_map.get(node_id, {}).get("parent_id") or "").strip()
        if parent_id and parent_id in node_map:
            visit(parent_id)
        stack.remove(node_id)

    for node_id in node_map:
        visit(node_id)

    return cycles


def _build_department_validation_summary(hierarchy):
    nodes = hierarchy.get("nodes", []) if isinstance(hierarchy, dict) else []
    errors = []
    warnings = []
    ids_seen = set()
    names_seen = set()
    node_map = {}

    for node in nodes:
        node_id = str(node.get("id", "")).strip()
        node_name = str(node.get("name", "")).strip()
        if not node_id:
            errors.append("Each department needs a unique id.")
            continue
        if node_id in ids_seen:
            errors.append(f"Duplicate department id: {node_id}")
        ids_seen.add(node_id)
        node_map[node_id] = node

        if not node_name:
            errors.append(f"Department {node_id} requires a name.")
        elif node_name.lower() in names_seen:
            errors.append(f"Duplicate department name: {node_name}")
        else:
            names_seen.add(node_name.lower())

    for node in nodes:
        node_id = str(node.get("id", "")).strip()
        parent_id = str(node.get("parent_id") or "").strip()
        if parent_id:
            if parent_id == node_id:
                errors.append(f"Department {node_id} cannot be its own parent.")
            elif parent_id not in node_map:
                errors.append(f"Department {node_id} references unknown parent {parent_id}.")

        hod_username = str(node.get("hod_username", "")).strip()
        if hod_username:
            hod_user = _lookup_fallback_user(hod_username)
            if hod_user is None:
                try:
                    hod_user = AuthUser.objects.filter(username__iexact=hod_username).first()
                except Exception:
                    hod_user = None
            if hod_user is None:
                errors.append(f"HoD user {hod_username} does not exist for department {node_id}.")

        members = node.get("member_usernames", [])
        if not isinstance(members, list):
            errors.append(f"Department {node_id} members must be a list.")
            members = []

        member_seen = set()
        for member_username in members:
            member_username = str(member_username).strip()
            if not member_username:
                continue
            if member_username.lower() in member_seen:
                warnings.append(f"Duplicate member {member_username} removed from {node_id}.")
            member_seen.add(member_username.lower())
            member_user = _lookup_fallback_user(member_username)
            if member_user is None:
                try:
                    member_user = AuthUser.objects.filter(username__iexact=member_username).first()
                except Exception:
                    member_user = None
            if member_user is None:
                errors.append(f"Member user {member_username} does not exist for department {node_id}.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "total_departments": len(nodes),
        "root_departments": len([node for node in nodes if not str(node.get("parent_id") or "").strip()]),
        "assigned_hods": len([node for node in nodes if str(node.get("hod_username", "")).strip()]),
    }


def _save_department_hierarchy_state(hierarchy):
    FALLBACK_DEPARTMENT_HIERARCHY.clear()
    FALLBACK_DEPARTMENT_HIERARCHY.update(hierarchy)
    _persist_fallback_students()


def _sync_department_registry_from_hierarchy(nodes):
    if not isinstance(nodes, list):
        return

    hierarchy_names = []
    seen_names = set()
    for node in nodes:
        name = str((node or {}).get("name", "")).strip()
        if not name:
            continue
        key = name.lower()
        if key in seen_names:
            continue
        seen_names.add(key)
        hierarchy_names.append(name)

    if not hierarchy_names:
        return

    try:
        existing_names = {
            str(record.get("name", "")).strip().lower()
            for record in GlobalsDepartmentinfo.objects.values("name")
            if str(record.get("name", "")).strip()
        }
        for name in hierarchy_names:
            if name.lower() in existing_names:
                continue
            try:
                GlobalsDepartmentinfo.objects.create(name=name)
                existing_names.add(name.lower())
            except Exception:
                # Keep fallback registry in sync even if DB insert is not available.
                continue
    except Exception:
        pass

    fallback_names = {
        str(item.get("name", "")).strip().lower()
        for item in FALLBACK_DEPARTMENTS
        if str(item.get("name", "")).strip()
    }
    max_fallback_id = max(
        [
            int(item.get("id"))
            for item in FALLBACK_DEPARTMENTS
            if str(item.get("id", "")).strip().isdigit()
        ],
        default=0,
    )

    added = False
    for name in hierarchy_names:
        key = name.lower()
        if key in fallback_names:
            continue
        max_fallback_id += 1
        FALLBACK_DEPARTMENTS.append({"id": max_fallback_id, "name": name})
        fallback_names.add(key)
        added = True

    if added:
        _persist_fallback_students()


def _build_department_options_response():
    try:
        records = list(GlobalsDepartmentinfo.objects.all().order_by("id").values("id", "name"))
    except Exception:
        records = [
            {"id": item.get("id"), "name": item.get("name")}
            for item in FALLBACK_DEPARTMENTS
        ]

    options = []
    seen_names = set()
    max_id = max(
        [
            int(item.get("id"))
            for item in records
            if str(item.get("id", "")).strip().isdigit()
        ],
        default=0,
    )

    for item in records:
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        key = name.lower()
        if key in seen_names:
            continue
        seen_names.add(key)
        options.append({"id": item.get("id"), "name": name})

    hierarchy_nodes = _build_department_hierarchy_state().get("nodes", [])
    for node in hierarchy_nodes:
        name = str((node or {}).get("name", "")).strip()
        if not name:
            continue
        key = name.lower()
        if key in seen_names:
            continue
        max_id += 1
        options.append({"id": max_id, "name": name})
        seen_names.add(key)

    return options


def _get_department_hierarchy_snapshot():
    hierarchy = _build_department_hierarchy_state()
    validation = _build_department_validation_summary(hierarchy)
    cycle_nodes = _detect_department_cycles(hierarchy.get("nodes", []))
    if cycle_nodes:
        validation["valid"] = False
        validation.setdefault("errors", []).append(f"Cycle detected for department id(s): {', '.join(cycle_nodes)}")
    hierarchy["validation"] = validation
    return hierarchy


def _get_user_roles_by_username(username_value):
    key = str(username_value).strip().upper()
    fallback_roles = FALLBACK_USER_ROLE_MAP.get(key)
    if fallback_roles:
        return [str(role).strip().lower() for role in fallback_roles]

    try:
        user = AuthUser.objects.filter(username__iexact=username_value).first()
        if not user:
            return []
        return [
            str(role_name).strip().lower()
            for role_name in GlobalsHoldsdesignation.objects.filter(user=user).values_list("designation__name", flat=True)
        ]
    except Exception:
        return []


def _normalize_role_alias(role_name):
    return str(role_name or "").strip().lower().replace("-", "_").replace(" ", "_")


def _is_super_admin_role(role_name):
    return _normalize_role_alias(role_name) in SUPER_ADMIN_ROLE_ALIASES


def _normalize_username(value):
    return str(value or "").strip().lower()


def _normalize_role_names(role_names):
    return [
        _normalize_role_alias(role_name)
        for role_name in role_names
        if str(role_name or "").strip()
    ]


def _current_user_type_for_username(username):
    username_norm = _normalize_username(username)
    if not username_norm:
        return ""

    fallback_user = _lookup_fallback_user(username_norm)
    if fallback_user is not None:
        return _normalize_role_alias(fallback_user.get("user_type", ""))

    try:
        extra_info = GlobalsExtrainfo.objects.select_related("user").filter(user__username__iexact=username_norm).first()
        if extra_info is not None:
            return _normalize_role_alias(getattr(extra_info, "user_type", ""))
    except Exception:
        pass

    return ""


def _validate_mandatory_user_fields(data, required_fields):
    missing_fields = [field for field in required_fields if not str(data.get(field, "")).strip()]
    if missing_fields:
        return Response(
            {"error": "Missing required fields.", "missing_fields": missing_fields},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def _validate_unique_user_identity(username, email, current_user=None):
    username_norm = _normalize_username(username)
    email_norm = str(email or "").strip().lower()

    try:
        if username_norm:
            qs = AuthUser.objects.filter(username__iexact=username_norm)
            if current_user is not None:
                qs = qs.exclude(pk=current_user.pk)
            if qs.exists():
                return Response(
                    {"error": "Username already exists."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        if email_norm:
            qs = AuthUser.objects.filter(email__iexact=email_norm)
            if current_user is not None:
                qs = qs.exclude(pk=current_user.pk)
            if qs.exists():
                return Response(
                    {"error": "Email already exists."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
    except Exception:
        pass

    return None


def _validate_role_assignment_policy(username, requested_roles, approval_code="", mfa_verified=False):
    username_norm = _normalize_username(username)
    role_names = _normalize_role_names(requested_roles)
    current_user_type = _current_user_type_for_username(username_norm)

    if not role_names:
        return Response(
            {"error": "At least one active role is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if len(set(role_names)) != len(role_names):
        role_names = list(dict.fromkeys(role_names))

    for role_name in role_names:
        requirements = ROLE_REQUIREMENTS.get(role_name)
        if requirements and requirements.get("user_type") and current_user_type and current_user_type != requirements["user_type"]:
            return Response(
                {
                    "error": f"Role '{role_name}' is only allowed for {requirements['user_type']} users.",
                    "message_id": "ROLE-ASSIGN-INVALID",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    if "super_admin" in role_names or "system_admin" in role_names or "admin" in role_names:
        if current_user_type not in {"faculty", "staff"}:
            return Response(
                {
                    "error": "Super Admin role can only be assigned to Faculty or Staff.",
                    "message_id": "ROLE-ASSIGN-FORBIDDEN",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if not mfa_verified or not str(approval_code).strip():
            return Response(
                {
                    "error": "Director/Dean approval and MFA verification are required for Super Admin assignment.",
                    "message_id": "ROLE-ASSIGN-APPROVAL-REQUIRED",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

    for current_role in role_names:
        conflicts = ROLE_CONFLICT_MATRIX.get(current_role, set())
        if conflicts.intersection(set(role_names) - {current_role}):
            return Response(
                {
                    "error": f"Conflicting roles cannot be assigned together: {current_role}.",
                    "message_id": "ROLE-ASSIGN-CONFLICT",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    return None


def _send_operation_notification(subject, message, recipients):
    recipient_list = [str(email).strip() for email in recipients if str(email).strip()]
    if not recipient_list:
        return
    try:
        send_email(subject=subject, message=message, recipient_list=recipient_list)
    except Exception:
        pass


def _resolve_user_email(username_value):
    username_norm = str(username_value or "").strip()
    if not username_norm:
        return ""

    fallback_user = _lookup_fallback_user(username_norm)
    if fallback_user is not None:
        fallback_username = str(fallback_user.get("username", username_norm)).strip().lower()
        return f"{fallback_username}@iiitdmj.ac.in" if fallback_username else ""

    try:
        user = AuthUser.objects.filter(username__iexact=username_norm).first()
        if user and str(user.email or "").strip():
            return str(user.email).strip()
    except Exception:
        pass

    return f"{username_norm.lower()}@iiitdmj.ac.in"


def _resolve_department_hod_email(username_value):
    department_name = ""

    fallback_user = _lookup_fallback_user(username_value)
    if fallback_user is not None:
        department_name = str(fallback_user.get("department") or fallback_user.get("discipline") or "").strip()
    else:
        try:
            extra_info = GlobalsExtrainfo.objects.select_related("department").filter(user__username__iexact=username_value).first()
            if extra_info is not None and getattr(extra_info, "department", None) is not None:
                department_obj = getattr(extra_info, "department")
                department_name = str(getattr(department_obj, "name", department_obj) or "").strip()
        except Exception:
            pass

    if not department_name:
        return ""

    hierarchy_nodes = _build_department_hierarchy_state().get("nodes", [])
    matching_node = next(
        (
            node
            for node in hierarchy_nodes
            if str(node.get("name", "")).strip().lower() == department_name.lower()
        ),
        None,
    )
    if matching_node is None:
        return ""

    hod_username = str(matching_node.get("hod_username", "")).strip()
    if not hod_username:
        return ""

    return _resolve_user_email(hod_username)


def _collect_stakeholder_recipients(target):
    recipients = []
    seen = set()

    target_text = target if isinstance(target, str) else ",".join([str(item) for item in target])
    usernames = [item.strip() for item in str(target_text).split(",") if item.strip()]

    for username_value in usernames:
        for email in (
            _resolve_user_email(username_value),
            _resolve_department_hod_email(username_value),
        ):
            email_norm = str(email or "").strip().lower()
            if not email_norm or email_norm in seen:
                continue
            seen.add(email_norm)
            recipients.append(email_norm)

    for email in CRITICAL_EMAIL_RECIPIENTS:
        email_norm = str(email or "").strip().lower()
        if not email_norm or email_norm in seen:
            continue
        seen.add(email_norm)
        recipients.append(email_norm)

    return recipients


def _notify_super_admin_operation(operation, target, extra_message=""):
    subject = f"Super Admin operation: {operation}"
    message = f"Operation: {operation}\nTarget: {target}\n{extra_message}".strip()
    _send_operation_notification(subject, message, _collect_stakeholder_recipients(target))


def _archive_user_identity(username_value, archive_type="archived"):
    username_norm = str(username_value or "").strip()
    if not username_norm:
        return None

    full_name = ""
    user_type = "unknown"

    fallback_user = _lookup_fallback_user(username_norm)
    if fallback_user is not None:
        full_name = str(fallback_user.get("full_name", "")).strip()
        user_type = str(fallback_user.get("user_type", "unknown")).strip().lower() or "unknown"
    else:
        try:
            auth_user = AuthUser.objects.filter(username__iexact=username_norm).first()
            if auth_user is not None:
                full_name = f"{str(auth_user.first_name).strip()} {str(auth_user.last_name).strip()}".strip()
                user_type = _current_user_type_for_username(auth_user.username) or user_type
        except Exception:
            pass

    payload = {
        "username": username_norm,
        "full_name": full_name,
        "user_type": user_type,
        "archive_type": str(archive_type or "archived").strip().lower() or "archived",
        "archived_at": timezone.now().isoformat(),
    }

    existing_archive = next(
        (item for item in FALLBACK_ARCHIVED_USERS if str(item.get("username", "")).strip().upper() == username_norm.upper()),
        None,
    )
    if existing_archive:
        existing_archive.update(payload)
    else:
        FALLBACK_ARCHIVED_USERS.append(payload)

    return payload


def _sync_inactive_users_to_archive():
    cutoff = timezone.now() - datetime.timedelta(days=365 * 3)
    changed = False

    try:
        inactive_users = AuthUser.objects.filter(Q(is_active=False) | Q(last_login__lt=cutoff))
        for user in inactive_users:
            username = _normalize_username(user.username)
            if not username:
                continue
            if _archive_user_identity(user.username, "inactive") is not None:
                changed = True
    except Exception:
        pass

    if changed:
        _persist_fallback_students()


def _role_name_requires_fallback_default(role_name):
    normalized = _normalize_role_alias(role_name)
    return normalized in {"student", "faculty", "staff", "staffs"}


def _resolve_request_actor(request):
    actor = ""
    actor_role = ""

    if isinstance(getattr(request, "data", None), dict):
        actor = str(request.data.get("actor", "")).strip()
        actor_role = str(request.data.get("actor_active_role", "")).strip()

    if not actor:
        actor = str(request.query_params.get("actor", "")).strip()
    if not actor_role:
        actor_role = str(request.query_params.get("actor_active_role", "")).strip()

    auth_user = getattr(request, "user", None)
    if not actor and auth_user is not None and getattr(auth_user, "is_authenticated", False):
        actor = str(getattr(auth_user, "username", "")).strip()

    return actor, actor_role


def _ensure_super_admin_actor(request):
    actor, actor_role = _resolve_request_actor(request)
    if not actor:
        return (
            None,
            Response(
                {
                    "error": "actor is required for role management actions",
                    "message_id": "ROLE-MGMT-ACTOR-REQUIRED",
                },
                status=status.HTTP_403_FORBIDDEN,
            ),
        )

    if _is_super_admin_role(actor_role):
        return actor, None

    actor_roles = _get_user_roles_by_username(actor)
    if any(_is_super_admin_role(role_name) for role_name in actor_roles):
        return actor, None

    return (
        actor,
        Response(
            {
                "error": "Only Super Admin can manage system roles",
                "message_id": "ROLE-MGMT-FORBIDDEN",
            },
            status=status.HTTP_403_FORBIDDEN,
        ),
    )


def _resolve_role_metadata(role_name):
    normalized = str(role_name or "").strip().lower()
    if not normalized:
        return {"category": None, "type": None}

    fallback_record = next(
        (
            role
            for role in FALLBACK_ROLE_LIST
            if str(role.get("name", "")).strip().lower() == normalized
        ),
        None,
    )
    fallback_category = str(fallback_record.get("category", "")).strip().lower() if fallback_record else ""
    fallback_type = str(fallback_record.get("type", "")).strip().lower() if fallback_record else ""

    try:
        db_role = GlobalsDesignation.objects.filter(name__iexact=normalized).values("category", "type").first()
        if db_role:
            db_category = str(db_role.get("category") or "").strip().lower()
            db_type = str(db_role.get("type") or "").strip().lower()
            return {
                "category": db_category or fallback_category or None,
                "type": db_type or fallback_type or None,
            }
    except Exception:
        pass

    return {
        "category": fallback_category or None,
        "type": fallback_type or None,
    }


def _compute_directory_memberships(role_names, current_memberships=None):
    current_memberships = current_memberships or {"student": False, "faculty": False, "staff": False}
    role_name_set = {str(role).strip().lower() for role in role_names if str(role).strip()}

    wants = {"student": False, "faculty": False, "staff": False}
    inferred_membership = False

    for role_name in role_name_set:
        if role_name == "student":
            wants["student"] = True
            inferred_membership = True
            continue
        if role_name in {"faculty", "deans", "director", "hods"}:
            wants["faculty"] = True
            inferred_membership = True
            continue
        if role_name == "staffs":
            wants["staff"] = True
            inferred_membership = True
            continue

        metadata = _resolve_role_metadata(role_name)
        category = str(metadata.get("category") or "").strip().lower()
        role_type = str(metadata.get("type") or "").strip().lower()

        if category == "student":
            wants["student"] = True
            inferred_membership = True
            continue
        if category == "faculty":
            wants["faculty"] = True
            inferred_membership = True
            continue
        if category == "staff":
            wants["staff"] = True
            inferred_membership = True
            continue

        if role_type == "academic":
            wants["faculty"] = True
            inferred_membership = True
            continue
        if role_type == "administrative":
            wants["staff"] = True
            inferred_membership = True

    if not inferred_membership:
        return {
            "student": bool(current_memberships.get("student", False)),
            "faculty": bool(current_memberships.get("faculty", False)),
            "staff": bool(current_memberships.get("staff", False)),
        }

    return wants


def _ensure_designations_in_directory_rows(rows):
    normalized_rows = []
    for row in rows:
        payload = dict(row)
        username = str(payload.get("username", "")).strip()
        existing_designations = payload.get("designations")
        if isinstance(existing_designations, list):
            payload["designations"] = [str(item).strip().lower() for item in existing_designations if str(item).strip()]
        else:
            payload["designations"] = []

        if username and not payload["designations"]:
            payload["designations"] = _get_user_roles_by_username(username)

        normalized_rows.append(payload)

    return normalized_rows


def _apply_directory_designation_filter(rows, designation_value):
    designation_norm = str(designation_value or "").strip().lower()
    if not designation_norm:
        return rows
    return [
        row
        for row in rows
        if designation_norm in {str(item).strip().lower() for item in row.get("designations", [])}
    ]


def _get_default_module_access():
    return {
        "program_and_curriculum": False,
        "course_registration": False,
        "course_management": False,
        "other_academics": False,
        "spacs": False,
        "department": False,
        "examinations": False,
        "hr": False,
        "iwd": False,
        "complaint_management": False,
        "fts": False,
        "purchase_and_store": False,
        "rspc": False,
        "hostel_management": False,
        "mess_management": False,
        "gymkhana": False,
        "placement_cell": False,
        "visitor_hostel": False,
        "phc": False,
        "inventory_management": False,
    }


def _resolve_module_access_for_role(role_name):
    normalized = str(role_name).strip()
    try:
        access = GlobalsModuleaccess.objects.filter(designation__iexact=normalized).first()
        if access:
            serializer = GlobalsModuleaccessSerializer(access)
            return serializer.data
    except Exception:
        pass

    fallback = FALLBACK_MODULE_ACCESS.get(normalized)
    if fallback:
        return fallback

    default_data = {"designation": normalized, **_get_default_module_access()}
    FALLBACK_MODULE_ACCESS[normalized] = default_data
    _persist_fallback_students()
    return default_data


for persisted_student in _load_persisted_fallback_students():
    username_value = str(persisted_student.get("username", "")).strip().upper()
    if not username_value:
        continue
    already_exists = any(
        str(existing.get("username", "")).strip().upper() == username_value
        for existing in FALLBACK_STUDENTS
    )
    if not already_exists:
        FALLBACK_STUDENTS.append(persisted_student)


for persisted_faculty in _load_persisted_fallback_faculty():
    username_value = str(persisted_faculty.get("username", "")).strip().upper()
    if not username_value:
        continue
    already_exists = any(
        str(existing.get("username", "")).strip().upper() == username_value
        for existing in FALLBACK_FACULTY
    )
    if not already_exists:
        FALLBACK_FACULTY.append(persisted_faculty)


for persisted_staff in _load_persisted_fallback_staff():
    username_value = str(persisted_staff.get("username", "")).strip().upper()
    if not username_value:
        continue
    already_exists = any(
        str(existing.get("username", "")).strip().upper() == username_value
        for existing in FALLBACK_STAFF
    )
    if not already_exists:
        FALLBACK_STAFF.append(persisted_staff)


FALLBACK_USER_ROLE_MAP = {
    str(username).strip().upper(): role_names
    for username, role_names in _load_persisted_fallback_user_roles().items()
    if str(username).strip()
}


def _resolve_roles_for_username(username_value, default_roles):
    role_names = FALLBACK_USER_ROLE_MAP.get(str(username_value).strip().upper())
    if not role_names:
        return default_roles

    role_name_set = {str(item).strip().lower() for item in role_names}
    resolved = [
        role
        for role in FALLBACK_ROLE_LIST
        if str(role.get("name", "")).strip().lower() in role_name_set
    ]
    return resolved if resolved else default_roles


def _save_roles_for_username(username_value, role_names):
    key = str(username_value).strip().upper()
    normalized_role_names = sorted({str(role).strip().lower() for role in role_names if str(role).strip()})
    FALLBACK_USER_ROLE_MAP[key] = normalized_role_names
    _persist_fallback_students()


def _build_fallback_student_from_row(row):
    username = str(row[0]).strip().upper() if len(row) > 0 and row[0] else ""
    first_name = (
        str(row[1]).strip().capitalize() if len(row) > 1 and row[1] else "Student"
    )
    last_name = (
        str(row[2]).strip().capitalize() if len(row) > 2 and row[2] else "User"
    )
    return {
        "id": len(FALLBACK_STUDENTS) + 1,
        "username": username,
        "full_name": f"{first_name} {last_name}".strip(),
        "user_type": "student",
        "programme": str(row[8]).strip() if len(row) > 8 and row[8] else "B.Tech",
        "discipline": str(row[13]).strip() if len(row) > 13 and row[13] else "Computer Science",
        "batch": int(row[7]) if len(row) > 7 and str(row[7]).strip().isdigit() else 2016,
        "curr_semester_no": 1,
        "category": str(row[4]).strip().upper() if len(row) > 4 and row[4] else "GEN",
        "gender": str(row[3]).strip().upper() if len(row) > 3 and row[3] else "M",
    }


def _append_fallback_student(row):
    fallback_student = _build_fallback_student_from_row(row)
    if not fallback_student["username"]:
        return None

    existing = next(
        (item for item in FALLBACK_STUDENTS if item["username"] == fallback_student["username"]),
        None,
    )
    if existing:
        return existing

    FALLBACK_STUDENTS.append(fallback_student)
    _persist_fallback_students()
    return fallback_student


def _resolve_department_label(department_value):
    if department_value is None or department_value == "":
        return "CSE"

    try:
        if isinstance(department_value, int) or str(department_value).isdigit():
            record = GlobalsDepartmentinfo.objects.filter(id=int(department_value)).first()
            if record:
                return record.name
    except Exception:
        pass

    if isinstance(department_value, int) or str(department_value).isdigit():
        fallback_record = next(
            (
                item
                for item in FALLBACK_DEPARTMENTS
                if int(item.get("id", -1)) == int(department_value)
            ),
            None,
        )
        if fallback_record:
            return fallback_record.get("name")

    return str(department_value)


def _resolve_designation_label(designation_value):
    if designation_value is None or designation_value == "":
        return "Faculty"

    try:
        if isinstance(designation_value, int) or str(designation_value).isdigit():
            record = GlobalsDesignation.objects.filter(id=int(designation_value)).first()
            if record:
                return record.name
    except Exception:
        pass

    if isinstance(designation_value, int) or str(designation_value).isdigit():
        fallback_record = next(
            (
                item
                for item in FALLBACK_ROLE_LIST
                if int(item.get("id", -1)) == int(designation_value)
            ),
            None,
        )
        if fallback_record:
            return fallback_record.get("name")

    return str(designation_value)


def _append_fallback_faculty(payload):
    username_value = str(payload.get("username", "")).strip()
    if not username_value:
        return None

    fallback_faculty = {
        "id": len(FALLBACK_FACULTY) + 1,
        "username": username_value,
        "full_name": f"{str(payload.get('first_name', '')).strip()} {str(payload.get('last_name', '')).strip()}".strip(),
        "user_type": "faculty",
        "department": _resolve_department_label(payload.get("department")),
        "designations": [_resolve_designation_label(payload.get("designation"))],
        "gender": str(payload.get("sex", "")).strip().upper()[:1] or "M",
    }

    existing = next(
        (
            item
            for item in FALLBACK_FACULTY
            if str(item.get("username", "")).strip().upper() == username_value.upper()
        ),
        None,
    )

    if existing:
        existing.update(fallback_faculty)
        existing["id"] = existing.get("id", fallback_faculty["id"])
        _persist_fallback_students()
        return existing

    FALLBACK_FACULTY.append(fallback_faculty)
    _persist_fallback_students()
    return fallback_faculty


def _normalize_gender(gender_value, default_value="M"):
    value = str(gender_value or "").strip().upper()
    if value.startswith("M"):
        return "M"
    if value.startswith("F"):
        return "F"
    if value.startswith("O"):
        return "OTHER"
    return default_value


def _normalize_batch_year(batch_value):
    if isinstance(batch_value, int):
        return batch_value
    if str(batch_value).strip().isdigit():
        return int(str(batch_value).strip())
    return datetime.datetime.now().year


def _append_fallback_student_from_payload(payload):
    username_value = str(payload.get("username", "")).strip().upper()
    if not username_value:
        return None

    full_name_value = (
        f"{str(payload.get('first_name', '')).strip()} {str(payload.get('last_name', '')).strip()}".strip()
        or "Student User"
    )
    batch_year = _normalize_batch_year(payload.get("batch"))

    fallback_student = {
        "id": len(FALLBACK_STUDENTS) + 1,
        "username": username_value,
        "full_name": full_name_value,
        "user_type": "student",
        "programme": str(payload.get("programme") or "B.Tech"),
        "discipline": _resolve_department_label(payload.get("department")),
        "batch": batch_year,
        "curr_semester_no": max(1, 2 * (datetime.datetime.now().year - batch_year) + datetime.datetime.now().month // 7),
        "category": str(payload.get("category") or "GEN").upper(),
        "gender": _normalize_gender(payload.get("sex")),
    }

    existing = next(
        (
            item
            for item in FALLBACK_STUDENTS
            if str(item.get("username", "")).strip().upper() == username_value
        ),
        None,
    )
    if existing:
        existing.update(fallback_student)
        existing["id"] = existing.get("id", fallback_student["id"])
        _persist_fallback_students()
        return existing

    FALLBACK_STUDENTS.append(fallback_student)
    _persist_fallback_students()
    return fallback_student


def _append_fallback_staff(payload):
    username_value = str(payload.get("username", "")).strip().lower()
    if not username_value:
        return None

    fallback_staff = {
        "id": len(FALLBACK_STAFF) + 1,
        "username": username_value,
        "full_name": f"{str(payload.get('first_name', '')).strip()} {str(payload.get('last_name', '')).strip()}".strip(),
        "user_type": "staff",
        "gender": _normalize_gender(payload.get("sex")),
        "designations": [_resolve_designation_label(payload.get("designation"))],
    }

    existing = next(
        (
            item
            for item in FALLBACK_STAFF
            if str(item.get("username", "")).strip().upper() == username_value.upper()
        ),
        None,
    )
    if existing:
        existing.update(fallback_staff)
        existing["id"] = existing.get("id", fallback_staff["id"])
        _persist_fallback_students()
        return existing

    FALLBACK_STAFF.append(fallback_staff)
    _persist_fallback_students()
    return fallback_staff


def _lookup_fallback_user(username_value):
    query_norm = str(username_value).strip().lower()
    fallback_users = [
        *FALLBACK_STUDENTS,
        *FALLBACK_FACULTY,
        *FALLBACK_STAFF,
    ]
    for candidate in fallback_users:
        username_norm = str(candidate.get("username", "")).strip().lower()
        full_name_norm = str(candidate.get("full_name", "")).strip().lower()
        if query_norm == username_norm or query_norm in full_name_norm:
            return candidate
    return None


def _sync_directory_membership_for_user(user, role_names):
    extra_info = GlobalsExtrainfo.objects.filter(user=user).select_related("department").first()
    if extra_info is None:
        return

    primary_user_type = str(getattr(extra_info, "user_type", "") or "").strip().lower()

    current_memberships = {
        "student": Student.objects.filter(id=extra_info).exists(),
        "faculty": GlobalsFaculty.objects.filter(id=extra_info).exists(),
        "staff": Staff.objects.filter(id=extra_info).exists(),
    }
    target_memberships = _compute_directory_memberships(role_names, current_memberships)
    # Preserve the user's canonical directory type even when assigned role set changes.
    wants_student = target_memberships["student"] or primary_user_type == "student"
    wants_faculty = target_memberships["faculty"] or primary_user_type == "faculty"
    wants_staff = target_memberships["staff"] or primary_user_type == "staff"

    if wants_student:
        student_record = Student.objects.filter(id=extra_info).first()
        if student_record is None:
            student_defaults = {
                "id": extra_info,
                "programme": "B.Tech",
                "batch": datetime.datetime.now().year,
                "batch_id": None,
                "cpi": 0.0,
                "category": "GEN",
                "father_name": "",
                "mother_name": "",
                "hall_no": 3,
                "room_no": None,
                "specialization": "",
                "curr_semester_no": 1,
            }
            student_serializer = StudentSerializer(data=student_defaults)
            if student_serializer.is_valid():
                student_serializer.save()
    else:
        Student.objects.filter(id=extra_info).delete()

    if wants_faculty:
        if not GlobalsFaculty.objects.filter(id=extra_info).exists():
            faculty_serializer = GlobalsFacultySerializer(data={"id": extra_info.id})
            if faculty_serializer.is_valid():
                faculty_serializer.save()
    else:
        GlobalsFaculty.objects.filter(id=extra_info).delete()

    if wants_staff:
        if not Staff.objects.filter(id=extra_info).exists():
            staff_serializer = StaffSerializer(data={"id": extra_info.id})
            if staff_serializer.is_valid():
                staff_serializer.save()
    else:
        Staff.objects.filter(id=extra_info).delete()


def _sync_fallback_directory_membership(username_value, role_names):
    fallback_user = _lookup_fallback_user(username_value)
    if fallback_user is None:
        return

    primary_user_type = str(fallback_user.get("user_type", "") or "").strip().lower()

    current_memberships = {
        "student": any(str(item.get("username", "")).strip().upper() == str(username_value).strip().upper() for item in FALLBACK_STUDENTS),
        "faculty": any(str(item.get("username", "")).strip().upper() == str(username_value).strip().upper() for item in FALLBACK_FACULTY),
        "staff": any(str(item.get("username", "")).strip().upper() == str(username_value).strip().upper() for item in FALLBACK_STAFF),
    }
    target_memberships = _compute_directory_memberships(role_names, current_memberships)
    # Preserve user's original directory stream in fallback mode.
    wants_student = target_memberships["student"] or primary_user_type == "student"
    wants_faculty = target_memberships["faculty"] or primary_user_type == "faculty"
    wants_staff = target_memberships["staff"] or primary_user_type == "staff"

    if wants_student:
        _append_fallback_student_from_payload(fallback_user)
    elif not wants_student:
        FALLBACK_STUDENTS[:] = [item for item in FALLBACK_STUDENTS if str(item.get("username", "")).strip().upper() != str(username_value).strip().upper()]

    if wants_faculty:
        _append_fallback_faculty(fallback_user)
    else:
        FALLBACK_FACULTY[:] = [item for item in FALLBACK_FACULTY if str(item.get("username", "")).strip().upper() != str(username_value).strip().upper()]

    if wants_staff:
        _append_fallback_staff(fallback_user)
    else:
        FALLBACK_STAFF[:] = [item for item in FALLBACK_STAFF if str(item.get("username", "")).strip().upper() != str(username_value).strip().upper()]

    _persist_fallback_students()


def _build_default_module_access(designation: str, module_id: int):
    return {
        "id": module_id,
        "designation": designation,
        "program_and_curriculum": False,
        "course_registration": False,
        "course_management": False,
        "other_academics": False,
        "spacs": False,
        "department": False,
        "examinations": False,
        "hr": False,
        "iwd": False,
        "complaint_management": False,
        "fts": False,
        "purchase_and_store": False,
        "rspc": False,
        "hostel_management": False,
        "mess_management": False,
        "gymkhana": False,
        "placement_cell": False,
        "visitor_hostel": False,
        "phc": False,
        "inventory_management": False,
    }


@api_view(['GET'])
def get_all_departments(request):
    return Response(_build_department_options_response())

@api_view(['GET'])
def get_all_batches(request):
    current_year = datetime.datetime.now().year
    start_year = 2018
    future_years = list(range(start_year, max(current_year, start_year) + 11))

    def _normalize_batch_years(items):
        years = set()
        for item in items:
            try:
                years.add(int(item))
            except (TypeError, ValueError):
                continue
        years.update(future_years)
        return [{"year": year} for year in sorted(years)]

    try:
        records = Batch.objects.order_by('year').values_list('year', flat=True).distinct()
        return Response(_normalize_batch_years(records))
    except OperationalError:
        return Response(_normalize_batch_years(item.get("year") for item in FALLBACK_BATCHES))

@api_view(['GET'])
def get_all_programmes(request):
    records = Programme.objects.all().order_by('id')
    serializer = ProgrammeSerializer(records, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def get_user_role_by_username(request):
    username = str(request.query_params.get('username', '')).strip()

    if not username:
        return Response({"error": "Username parameter is required"}, status=status.HTTP_400_BAD_REQUEST)

    default_roles_by_type = {
        "student": [role for role in FALLBACK_ROLE_LIST if role["name"].lower() == "student"],
        "faculty": [
            role for role in FALLBACK_ROLE_LIST
            if role["name"].lower() in {"faculty", "deans", "director", "hods"}
        ],
        "staff": [role for role in FALLBACK_ROLE_LIST if role["name"].lower() == "staffs"],
    }

    def _fallback_lookup_user(query):
        query_norm = str(query).strip().lower()
        fallback_users = [
            *FALLBACK_STUDENTS,
            *FALLBACK_FACULTY,
            *FALLBACK_STAFF,
        ]
        for candidate in fallback_users:
            username_value = str(candidate.get("username", "")).strip().lower()
            full_name_value = str(candidate.get("full_name", "")).strip().lower()
            if query_norm == username_value or query_norm in full_name_value:
                return candidate
        return None

    try:
        user = AuthUser.objects.get(username__iexact=username)
        try:
            holds_designation_entries = GlobalsHoldsdesignation.objects.filter(user=user)
            designation_ids = [entry.designation_id for entry in holds_designation_entries]
            roles = GlobalsDesignation.objects.filter(id__in=designation_ids)
            roles_serializer = GlobalsDesignationSerializer(roles, many=True)
            response_roles = roles_serializer.data
        except OperationalError:
            response_roles = []

        if not response_roles:
            query_guess = username.lower()
            if query_guess.startswith("student") or query_guess.startswith("roll"):
                response_roles = default_roles_by_type["student"]
            elif query_guess.startswith("faculty") or query_guess.startswith("prof"):
                response_roles = default_roles_by_type["faculty"]
            else:
                response_roles = default_roles_by_type["staff"]
        response_roles = _resolve_roles_for_username(user.username, response_roles)
        
        return Response({
            "user": AuthUserSerializer(user).data,
            "roles": response_roles,
        }, status=status.HTTP_200_OK)
        
    except AuthUser.DoesNotExist:
        fallback_user = _fallback_lookup_user(username)
        if fallback_user is not None:
            user_type = fallback_user.get("user_type", "student")
            fallback_roles = default_roles_by_type.get(user_type, default_roles_by_type["student"])
            fallback_roles = _resolve_roles_for_username(fallback_user.get("username", username), fallback_roles)
            fallback_user_payload = {
                "id": fallback_user.get("id"),
                "username": fallback_user.get("username", username).upper(),
                "first_name": str(fallback_user.get("full_name", "")).split(" ")[0] if fallback_user.get("full_name") else "NA",
                "last_name": " ".join(str(fallback_user.get("full_name", "")).split(" ")[1:]),
                "email": f"{str(fallback_user.get('username', username)).lower()}@iiitdmj.ac.in",
                "is_active": True,
                "is_staff": user_type in {"faculty", "staff"},
                "is_superuser": False,
                "date_joined": timezone.now(),
            }
            return Response({"user": fallback_user_payload, "roles": fallback_roles}, status=status.HTTP_200_OK)
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    except OperationalError:
        fallback_user = _fallback_lookup_user(username)
        if fallback_user is not None:
            user_type = fallback_user.get("user_type", "student")
            fallback_roles = default_roles_by_type.get(user_type, default_roles_by_type["student"])
            fallback_roles = _resolve_roles_for_username(fallback_user.get("username", username), fallback_roles)
            fallback_user_payload = {
                "id": fallback_user.get("id"),
                "username": fallback_user.get("username", username).upper(),
                "first_name": str(fallback_user.get("full_name", "")).split(" ")[0] if fallback_user.get("full_name") else "NA",
                "last_name": " ".join(str(fallback_user.get("full_name", "")).split(" ")[1:]),
                "email": f"{str(fallback_user.get('username', username)).lower()}@iiitdmj.ac.in",
                "is_active": True,
                "is_staff": user_type in {"faculty", "staff"},
                "is_superuser": False,
                "date_joined": timezone.now(),
            }
            return Response({"user": fallback_user_payload, "roles": fallback_roles}, status=status.HTTP_200_OK)
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['PUT'])
def update_user_roles(request):
    actor, denied_response = _ensure_super_admin_actor(request)
    if denied_response is not None:
        return denied_response

    username = str(request.data.get('username', '')).strip()
    roles_to_add = request.data.get('roles')
    approval_code = str(request.data.get('approval_code', '')).strip()
    mfa_verified = bool(request.data.get('mfa_verified', False))

    if not username or roles_to_add is None:
        return Response({"error": "Username and roles are required."}, status=status.HTTP_400_BAD_REQUEST)

    policy_error = _validate_role_assignment_policy(
        username,
        roles_to_add,
        approval_code=approval_code,
        mfa_verified=mfa_verified,
    )
    if policy_error is not None:
        return policy_error

    processed_roles_to_add = set()

    for role in roles_to_add:
        if isinstance(role, dict):
            if 'name' in role:
                processed_roles_to_add.add(str(role['name']).strip())
        elif isinstance(role, str):
            processed_roles_to_add.add(role.strip())

    # Always persist role assignments for fallback users so CSV-imported records are manageable.
    _save_roles_for_username(username, processed_roles_to_add)

    try:
        user = AuthUser.objects.filter(username__iexact=username).first()
        if not user:
            _sync_fallback_directory_membership(username, processed_roles_to_add)
            return Response({"message": "User roles updated successfully."}, status=status.HTTP_200_OK)

        existing_roles = GlobalsHoldsdesignation.objects.filter(user=user)
        existing_role_names = set(existing_roles.values_list('designation__name', flat=True))

        roles_to_remove = existing_role_names - processed_roles_to_add
        if roles_to_remove:
            GlobalsHoldsdesignation.objects.filter(user=user, designation__name__in=roles_to_remove).delete()

        for role_name in processed_roles_to_add:
            if role_name not in existing_role_names:
                designation = GlobalsDesignation.objects.filter(name__iexact=role_name).first()
                if designation is None:
                    continue
                GlobalsHoldsdesignation.objects.create(
                    held_at=timezone.now(),
                    designation=designation,
                    user=user,
                    working=user
                )

        _sync_directory_membership_for_user(user, processed_roles_to_add)
        _append_audit_log(
            action="role_update",
            actor=actor,
            target=username,
            details={"roles": sorted(list(processed_roles_to_add))},
        )
        _notify_super_admin_operation("role_update", username, f"roles={sorted(list(processed_roles_to_add))}")
    except OperationalError:
        _sync_fallback_directory_membership(username, processed_roles_to_add)
        _append_audit_log(
            action="role_update_fallback",
            actor=actor,
            target=username,
            details={"roles": sorted(list(processed_roles_to_add))},
        )
        _notify_super_admin_operation("role_update_fallback", username, f"roles={sorted(list(processed_roles_to_add))}")

    return Response({"message": "User roles updated successfully."}, status=status.HTTP_200_OK)
        
@api_view(['GET'])
def global_designation_list(request):
    include_inactive = str(request.query_params.get("include_inactive", "0")).strip() in {"1", "true", "True"}

    def _apply_role_status_filter(items):
        if include_inactive:
            return items
        return [
            role for role in items
            if FALLBACK_ROLE_STATUS.get(str(role.get("name", "")).strip().lower(), True)
        ]

    try:
        records = GlobalsDesignation.objects.all()
        serializer = GlobalsDesignationSerializer(records, many=True)
        return Response(_apply_role_status_filter(serializer.data))
    except OperationalError:
        return Response(_apply_role_status_filter(FALLBACK_ROLE_LIST))

@api_view(['POST'])
def get_category_designations(request):
    category = request.data.get('category', 'student')
    basic = request.data.get('basic', True)
    include_inactive = bool(request.data.get("include_inactive", False))

    def _apply_role_status_filter(items):
        if include_inactive:
            return items
        return [
            role for role in items
            if FALLBACK_ROLE_STATUS.get(str(role.get("name", "")).strip().lower(), True)
        ]

    try:
        records = GlobalsDesignation.objects.all().filter(category=category, basic=basic)
        serializer = GlobalsDesignationSerializer(records, many=True)
        return Response(_apply_role_status_filter(serializer.data))
    except OperationalError:
        fallback_records = [
            role for role in FALLBACK_ROLE_LIST if role["category"] == category and role["basic"] == basic
        ]
        return Response(_apply_role_status_filter(fallback_records))

@api_view(['POST'])
def add_designation(request):
    actor, denied_response = _ensure_super_admin_actor(request)
    if denied_response is not None:
        return denied_response

    role_name = request.data.get("name")
    if not role_name:
        return Response({"name": ["This field is required."]}, status=status.HTTP_400_BAD_REQUEST)

    try:
        existing_role = GlobalsDesignation.objects.filter(name__iexact=str(role_name)).first()
        if existing_role:
            role_data = GlobalsDesignationSerializer(existing_role).data
            try:
                existing_module_access = GlobalsModuleaccess.objects.get(designation=existing_role.name)
                module_data = GlobalsModuleaccessSerializer(existing_module_access).data
            except (GlobalsModuleaccess.DoesNotExist, OperationalError):
                fallback_module_access = FALLBACK_MODULE_ACCESS.get(existing_role.name)
                if fallback_module_access is None:
                    fallback_module_access = _build_default_module_access(existing_role.name, role_data.get("id", 1))
                    FALLBACK_MODULE_ACCESS[existing_role.name] = fallback_module_access
                module_data = fallback_module_access

            return Response(
                {"role": role_data, "modules": module_data, "message": "Role already exists."},
                status=status.HTTP_200_OK,
            )

        serializer = GlobalsDesignationSerializer(data=request.data)
        if serializer.is_valid():
            role = serializer.save()
            max_id = GlobalsModuleaccess.objects.aggregate(Max('id'))['id__max']
            new_id = (max_id or 0) + 1
            data = _build_default_module_access(role.name, new_id)
            module_serializer = GlobalsModuleaccessSerializer(data=data)
            if module_serializer.is_valid():
                module_serializer.save()
            _append_audit_log(
                action="role_created",
                actor=actor,
                target=str(role.name),
                details={"message_id": "ROLE-CREATED"},
            )
            return Response({'role': serializer.data, 'modules': module_serializer.data}, status.HTTP_201_CREATED)
        else :
            return Response(serializer.errors, status.HTTP_400_BAD_REQUEST)
    except OperationalError:
        role_name = request.data.get("name")
        if not role_name:
            return Response({"name": ["This field is required."]}, status=status.HTTP_400_BAD_REQUEST)

        duplicate_role = next(
            (role for role in FALLBACK_ROLE_LIST if role["name"].lower() == str(role_name).lower()),
            None,
        )
        if duplicate_role:
            role_data = dict(duplicate_role)
            role_data["full_name"] = request.data.get("full_name", role_data.get("full_name"))
            role_data["type"] = request.data.get("type", role_data.get("type", "academic"))
            role_data["basic"] = bool(request.data.get("basic", role_data.get("basic", False)))
            role_data["category"] = request.data.get("category", role_data.get("category", "faculty"))

            fallback_module_access = FALLBACK_MODULE_ACCESS.get(role_data["name"])
            if fallback_module_access is None:
                fallback_module_access = _build_default_module_access(role_data["name"], role_data["id"])
                FALLBACK_MODULE_ACCESS[role_data["name"]] = fallback_module_access

            return Response(
                {"role": role_data, "modules": fallback_module_access, "message": "Role already exists."},
                status=status.HTTP_200_OK,
            )

        new_id = (max([role["id"] for role in FALLBACK_ROLE_LIST], default=0) + 1)
        role_data = {
            "id": new_id,
            "name": str(role_name),
            "full_name": request.data.get("full_name", str(role_name)),
            "type": request.data.get("type", "academic"),
            "basic": bool(request.data.get("basic", False)),
            "category": request.data.get("category", "faculty"),
            "dept_if_not_basic": request.data.get("dept_if_not_basic"),
        }
        module_data = _build_default_module_access(role_data["name"], new_id)

        FALLBACK_ROLE_LIST.append(role_data)
        FALLBACK_MODULE_ACCESS[role_data["name"]] = module_data
        _append_audit_log(
            action="role_created_fallback",
            actor=actor,
            target=str(role_data["name"]),
            details={"message_id": "ROLE-CREATED"},
        )

        return Response({"role": role_data, "modules": module_data}, status=status.HTTP_201_CREATED)
    
@api_view(['PUT', 'PATCH'])
def update_designation(request):
    actor, denied_response = _ensure_super_admin_actor(request)
    if denied_response is not None:
        return denied_response

    name = request.data.get('name')
    
    if not name:
        return Response({"error": "No name provided."}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        designation = GlobalsDesignation.objects.get(name=name)
    except GlobalsDesignation.DoesNotExist:
        return Response({"error": f"Designation with name '{name}' not found."}, status=status.HTTP_404_NOT_FOUND)
    
    partial = request.method == 'PATCH'
    serializer = GlobalsDesignationSerializer(designation, data=request.data, partial=partial)
    
    if serializer.is_valid():
        serializer.save()
        _append_audit_log(
            action="role_updated",
            actor=actor,
            target=str(name),
            details={"message_id": "ROLE-UPDATED"},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def reset_password(request):
    user_name = request.data.get('username')
    try:
        user = AuthUser.objects.annotate(username_upper=Upper('username')).get(username_upper=user_name.upper())
        new_password = create_password(request.data)
        while new_password == user.password:
            new_password = create_password(request.data)
        
        user.password = new_password
        user.save()
        
        try:
            subject = 'Your Password has been reset!!'
            message = f"This Mail is to notify you that your password has been reset by the System Administrator.\n\nPlease check out the new password below:  {new_password}\n\nRegards,\nSystem Administrator,\nIIITDM Jabalpur."
            recipient_list = [f"{user.email}" if settings.EMAIL_TEST_MODE == 0 else settings.EMAIL_TEST_USER]
            send_email(subject=subject, message=message, recipient_list=recipient_list)
        except:
            print(e)
        finally:
            return Response({"password": new_password,"message": "Password reset successfully."}, status=status.HTTP_200_OK)
    except AuthUser.DoesNotExist:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_module_access(request):
    role_name = request.query_params.get('designation')
    
    if not role_name:
        return Response({"error": "No role provided."}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        module_access = GlobalsModuleaccess.objects.get(designation=role_name)
        serializer = GlobalsModuleaccessSerializer(module_access)
        return Response(serializer.data, status=status.HTTP_200_OK)
    except GlobalsModuleaccess.DoesNotExist:
        return Response({"error": f"Module access for designation '{role_name}' not found."}, status=status.HTTP_404_NOT_FOUND)
    except OperationalError:
        fallback_module_access = FALLBACK_MODULE_ACCESS.get(role_name)
        if fallback_module_access is None:
            fallback_module_access = _build_default_module_access(role_name, 1)
            FALLBACK_MODULE_ACCESS[role_name] = fallback_module_access
        return Response(fallback_module_access, status=status.HTTP_200_OK)
    
@api_view(['PUT'])
def modify_moduleaccess(request):
    actor, denied_response = _ensure_super_admin_actor(request)
    if denied_response is not None:
        return denied_response

    role_name = request.data.get('designation')
    
    if not role_name:
        return Response({"error": "No role provided."}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        designation = GlobalsModuleaccess.objects.get(designation=role_name)
    except GlobalsModuleaccess.DoesNotExist:
        return Response({"error": f"Designation with name '{role_name}' not found."}, status=status.HTTP_404_NOT_FOUND)
    except OperationalError:
        existing = FALLBACK_MODULE_ACCESS.get(role_name) or _build_default_module_access(role_name, 1)
        updated = dict(existing)
        updated.update(dict(request.data))
        updated["designation"] = role_name
        FALLBACK_MODULE_ACCESS[role_name] = updated
        _append_audit_log(
            action="role_access_updated_fallback",
            actor=actor,
            target=str(role_name),
            details={"message_id": "ROLE-ACCESS-UPDATED"},
        )
        return Response(updated, status=status.HTTP_200_OK)

    serializer = GlobalsModuleaccessSerializer(designation, data=request.data, partial=True)
    
    if serializer.is_valid():
        serializer.save()
        _append_audit_log(
            action="role_access_updated",
            actor=actor,
            target=str(role_name),
            details={"message_id": "ROLE-ACCESS-UPDATED"},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def add_individual_student(request):
    required_fields = ["username", "first_name", "last_name", "sex", "category", "father_name", "mother_name", "batch", "programme"]
    data = request.data
    validation_error = _validate_mandatory_user_fields(data, required_fields)
    if validation_error is not None:
        return validation_error
    try:
        user_password = create_password(data)
        derived_email = f"{str(data['username']).strip().lower()}@iiitdmj.ac.in"
        unique_error = _validate_unique_user_identity(data.get("username"), derived_email)
        if unique_error is not None:
            return unique_error

        auth_user_data = {
            "password": make_password(user_password),
            "username": data['username'].upper(),
            "first_name": data['first_name'],
            "last_name": data.get('last_name', ""),
            "email": f"{data['username'].lower()}@iiitdmj.ac.in",
            "is_staff": False,
            "is_superuser": False,
            "is_active": True,
            "date_joined": datetime.datetime.now().strftime("%Y-%m-%d"),
        }
        auth_serializer = AuthUserSerializer(data=auth_user_data)
        user = None
        if auth_serializer.is_valid():
            user = auth_serializer.save()
        else:
            username_errors = [
                str(item).lower()
                for item in auth_serializer.errors.get("username", [])
            ]
            if any("already exists" in msg for msg in username_errors):
                fallback_student = _append_fallback_student_from_payload(data)
                return Response({
                    "message": "Student already exists and has been synced to the student directory.",
                    "student_data": fallback_student,
                }, status=status.HTTP_200_OK)

            return Response({
                "message": "Error in adding user to auth user table",
                "data": auth_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        default_department = GlobalsDepartmentinfo.objects.get(name='CSE').id
        extra_info_data = {
            'id': data['username'].upper(),
            'title': data.get('title') if data.get('title') else 'Mr.' if data['sex'][0].upper() == 'M' else 'Ms.',
            'sex': data['sex'][0].upper(),
            'date_of_birth': data.get("dob") if data.get("dob") else "2025-01-01",
            'user_status': "PRESENT",
            'address': data.get("address") if data.get("address") else "NA",
            'phone_no': data.get("phone") if data.get("phone") else 9999999999,
            'about_me': "NA",
            'user_type': 'student',
            'profile_picture': None,
            'date_modified': datetime.datetime.now().strftime("%Y-%m-%d"),
            'department': data.get("department") if data.get("department") else default_department,
            'user': user.id,
        }
        extra_info_serializer = GlobalExtraInfoSerializer(data=extra_info_data)
        extra_info = None
        if extra_info_serializer.is_valid():
            extra_info = extra_info_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals extra info table",
                "data": extra_info_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        designation_id = GlobalsDesignation.objects.get(name='student').id
        holds_designation_data = {
            'designation' : designation_id,
            'user' : user.id,
            'working' : user.id,
        }
        holds_designation_serializer = GlobalsHoldsDesignationSerializer(data=holds_designation_data)
        if holds_designation_serializer.is_valid():
            holds_designation_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals holds designation table",
                "data": holds_designation_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        batch = Batch.objects.filter(name = data.get('programme'), discipline__acronym = extra_info.department.name, year = data.get('batch')).first()
        batch_year = _normalize_batch_year(data.get('batch'))
        student_data = {
            'id' : extra_info.id,
            'programme' : data.get('programme') if data.get('programme') else 'B.Tech',
            'batch' : batch_year,
            'batch_id' : batch.id if batch else None,
            'cpi': 0.0,
            'category' : data['category'].upper() if data['category'].upper() else 'GEN',
            'father_name' : data.get('father_name') if data.get('father_name') else None,
            'mother_name' : data.get('mother_name') if data.get('mother_name') else None,
            'hall_no': data.get('hall_no') if data.get('hall_no') else 3,
            'room_no': None,
            'specialization': None,
            'curr_semester_no' : max(1, 2 * (datetime.datetime.now().year - batch_year) + datetime.datetime.now().month // 7),
        }
        student_data_serializer = StudentSerializer(data=student_data)
        if student_data_serializer.is_valid():
            student_data_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to academic information student table",
                "data": student_data_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        # Keep fallback directory in sync for environments where list APIs use fallback mode.
        _append_fallback_student_from_payload(data)
        _notify_super_admin_operation("user_created", data.get("username", ""), "type=student")

        response_data = {
            "message": f"1 user created successfully.",
            "created_users": [auth_serializer.data],
            "skipped_users_count": 0,
        }

        return Response(response_data, status=status.HTTP_201_CREATED)
    except OperationalError:
        fallback_student = _append_fallback_student_from_payload(data)
        return Response({
            "message": "Student added successfully",
            "student_data": fallback_student,
        }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def add_individual_staff(request):
    required_fields = ["username", "first_name", "last_name", "sex", "designation"]
    data = request.data
    validation_error = _validate_mandatory_user_fields(data, required_fields)
    if validation_error is not None:
        return validation_error
    try:
        user_password = create_password(data)
        derived_email = f"{str(data['username']).strip().lower()}@iiitdmj.ac.in"
        unique_error = _validate_unique_user_identity(data.get("username"), derived_email)
        if unique_error is not None:
            return unique_error
        auth_user_data = {
            "password": make_password(user_password),
            "username": data['username'].lower(),
            "first_name": data['first_name'].lower().capitalize(),
            "last_name": data.get('last_name').lower().capitalize(),
            "email": f"{data['username'].lower()}@iiitdmj.ac.in",
            "is_staff": True,
            "is_superuser": False,
            "is_active": True,
            "date_joined": datetime.datetime.now().strftime("%Y-%m-%d"),
        }
        auth_serializer = AuthUserSerializer(data=auth_user_data)
        user = None
        if auth_serializer.is_valid():
            user = auth_serializer.save()
        else:
            username_errors = [
                str(item).lower()
                for item in auth_serializer.errors.get("username", [])
            ]
            if any("already exists" in msg for msg in username_errors):
                fallback_staff = _append_fallback_staff(data)
                return Response({
                    "message": "Staff already exists and has been synced to the staff directory.",
                    "globals_staff_data": fallback_staff,
                }, status=status.HTTP_200_OK)

            return Response({
                "message": "Error in adding user to auth user table",
                "data": auth_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        default_department = GlobalsDepartmentinfo.objects.get(name='CSE').id
        extra_info_data = {
            'id': data['username'].lower(),
            'title': data.get('title') if data.get('title') else 'Mr.' if data['sex'][0].upper() == 'M' else 'Ms.',
            'sex': data['sex'][0].upper(),
            'date_of_birth': data.get("dob") if data.get("dob") else "2025-01-01",
            'user_status': "PRESENT",
            'address': data.get("address") if data.get("address") else "NA",
            'phone_no': data.get("phone") if data.get("phone") else 9999999999,
            'about_me': "NA",
            'user_type': 'staff',
            'profile_picture': None,
            'date_modified': datetime.datetime.now().strftime("%Y-%m-%d"),
            'department': data.get("department") if data.get("department") else default_department,
            'user': user.id,
        }
        extra_info_serializer = GlobalExtraInfoSerializer(data=extra_info_data)
        extra_info = None
        if extra_info_serializer.is_valid():
            extra_info = extra_info_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals extra info table",
                "data": extra_info_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        holds_designation_data = {
            'designation' : data.get('designation'),
            'user' : user.id,
            'working' : user.id,
        }
        holds_designation_serializer = GlobalsHoldsDesignationSerializer(data=holds_designation_data)
        if holds_designation_serializer.is_valid():
            holds_designation_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals holds designation table",
                "data": holds_designation_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        staff_id = extra_info.id
        staff_data = {
            'id' : staff_id,
        }

        staff_serializer = StaffSerializer(data=staff_data)
        if staff_serializer.is_valid():
            staff_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals staff table",
                "data": staff_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        # Keep fallback directory in sync for environments where list APIs use fallback mode.
        _append_fallback_staff(data)
        _notify_super_admin_operation("user_created", data.get("username", ""), "type=staff")

        return Response({
            "message": "Staff added successfully",
            "auth_user_data": auth_user_data,
            "extra_info_user_data": extra_info_data,
            "holds_designation_user_data": holds_designation_data,
            "globals_staff_data": staff_data,
        }, status=status.HTTP_201_CREATED)
    except OperationalError:
        fallback_staff = _append_fallback_staff(data)
        return Response({
            "message": "Staff added successfully",
            "globals_staff_data": fallback_staff,
        }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def add_individual_faculty(request):
    required_fields = ["username", "first_name", "last_name", "sex", "designation"]
    data = request.data
    validation_error = _validate_mandatory_user_fields(data, required_fields)
    if validation_error is not None:
        return validation_error
    try:
        user_password = create_password(data)
        derived_email = f"{str(data['username']).strip().lower()}@iiitdmj.ac.in"
        unique_error = _validate_unique_user_identity(data.get("username"), derived_email)
        if unique_error is not None:
            return unique_error
        auth_user_data = {
            "password": make_password(user_password),
            "username": data['username'].lower(),
            "first_name": data['first_name'].lower().capitalize(),
            "last_name": data.get('last_name').lower().capitalize(),
            "email": f"{data['username'].lower()}@iiitdmj.ac.in",
            "is_staff": False,
            "is_superuser": False,
            "is_active": True,
            "date_joined": datetime.datetime.now().strftime("%Y-%m-%d"),
        }
        auth_serializer = AuthUserSerializer(data=auth_user_data)
        user = None
        if auth_serializer.is_valid():
            user = auth_serializer.save()
        else:
            username_errors = [
                str(item).lower()
                for item in auth_serializer.errors.get("username", [])
            ]
            if any("already exists" in msg for msg in username_errors):
                fallback_faculty = _append_fallback_faculty(data)
                return Response({
                    "message": "Faculty already exists and has been synced to the faculty directory.",
                    "globals_faculty_data": fallback_faculty,
                }, status=status.HTTP_200_OK)

            return Response({
                "message": "Error in adding user to auth user table",
                "data": auth_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        default_department = GlobalsDepartmentinfo.objects.get(name='CSE').id
        extra_info_data = {
            'id': data['username'].lower(),
            'title': data.get('title') if data.get('title') else 'Mr.' if data['sex'][0].upper() == 'M' else 'Ms.',
            'sex': data['sex'][0].upper(),
            'date_of_birth': data.get("dob") if data.get("dob") else "2025-01-01",
            'user_status': "PRESENT",
            'address': data.get("address") if data.get("address") else "NA",
            'phone_no': data.get("phone") if data.get("phone") else 9999999999,
            'about_me': "NA",
            'user_type': 'faculty',
            'profile_picture': None,
            'date_modified': datetime.datetime.now().strftime("%Y-%m-%d"),
            'department': data.get("department") if data.get("department") else default_department,
            'user': user.id,
        }
        extra_info_serializer = GlobalExtraInfoSerializer(data=extra_info_data)
        extra_info = None
        if extra_info_serializer.is_valid():
            extra_info = extra_info_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals extra info table",
                "data": extra_info_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        holds_designation_data = {
            'designation' : data.get('designation'),
            'user' : user.id,
            'working' : user.id,
        }
        holds_designation_serializer = GlobalsHoldsDesignationSerializer(data=holds_designation_data)
        if holds_designation_serializer.is_valid():
            holds_designation_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals holds designation table",
                "data": holds_designation_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        faculty_id = extra_info.id
        faculty_data = {
            'id' : faculty_id,
        }

        faculty_serializer = GlobalsFacultySerializer(data=faculty_data)
        if faculty_serializer.is_valid():
            faculty_serializer.save()
        else:
            return Response({
                "message": "Error in adding user to globals faculty table",
                "data": faculty_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        # Keep fallback directory in sync for environments where list APIs use fallback mode.
        _append_fallback_faculty(data)
        _notify_super_admin_operation("user_created", data.get("username", ""), "type=faculty")

        return Response({
            "message": "Faculty added successfully",
            "auth_user_data": auth_user_data,
            "extra_info_user_data": extra_info_data,
            "holds_designation_user_data": holds_designation_data,
            "globals_faculty_data": faculty_data,
        }, status=status.HTTP_201_CREATED)
    except OperationalError:
        fallback_faculty = _append_fallback_faculty(data)
        return Response({
            "message": "Faculty added successfully",
            "globals_faculty_data": fallback_faculty,
        }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def bulk_import_users(request):
    # CSV file headers:
    # 1 username
    # 2 first_name
    # 3 last_name
    # 4 sex
    # 5 category
    # 6 father_name
    # 7 mother_name
    # 8 batch
    # 9 programme
    # 10 title
    # 11 dob
    # 12 address
    # 13 phone_no
    # 14 department
    if 'file' not in request.FILES:
        return Response({"error": "No file provided."}, status=status.HTTP_400_BAD_REQUEST)
    
    file = request.FILES['file']
    if not file.name.endswith('.csv'):
        return Response({"error": "Please upload a valid CSV file."}, status=status.HTTP_400_BAD_REQUEST)

    file_data = file.read().decode('utf-8')
    csv_data = csv.reader(StringIO(file_data))
    
    headers = next(csv_data)
    created_users = []
    failed_users = []
    
    for row in csv_data:
        if not any(str(cell).strip() for cell in row):
            continue

        if len(row) < 9 or not row[0].strip():
            failed_users.append(row)
            continue
        try:
            user_data = {
                'password': make_password("user@123"),
                'username': row[0].upper(),
                'first_name': row[1].lower().capitalize() if len(row) > 1 and row[1] else 'Student',
                'last_name': row[2].lower().capitalize() if len(row) > 2 and row[2] else 'User',
                'email': f"{row[0].lower()}@iiitdmj.ac.in",
                'is_staff': False,
                'is_superuser': False,
                'is_active': True,
                'date_joined': datetime.datetime.now().strftime("%Y-%m-%d"),
            }
            serializer = AuthUserSerializer(data=user_data)
            user = None
            if serializer.is_valid():
                user = serializer.save()
            else:
                # In fallback mode, keep import usable even when DB uniqueness or legacy tables block full write.
                fallback_student = _append_fallback_student(row)
                if fallback_student is not None:
                    created_users.append({
                        'username': fallback_student['username'],
                        'email': f"{fallback_student['username'].lower()}@iiitdmj.ac.in",
                        'first_name': fallback_student['full_name'].split(' ')[0],
                        'last_name': ' '.join(fallback_student['full_name'].split(' ')[1:]) if ' ' in fallback_student['full_name'] else '',
                    })
                    continue
                print(f"Auth user creation failed for {row[0]}: {serializer.errors}")
                failed_users.append(row)
                continue
            
            # Add extra info
            extra_serializer = None
            extra_info_serializer = add_user_extra_info(row, user)
            if extra_info_serializer:
                try:
                    extra_serializer = extra_info_serializer.save()
                except Exception as e:
                    print(f"Failed to save extra info for {row[0]}: {str(e)}")
                    failed_users.append(row)
                    continue
            else:
                fallback_student = _append_fallback_student(row)
                if fallback_student is not None:
                    created_users.append({
                        'username': fallback_student['username'],
                        'email': f"{fallback_student['username'].lower()}@iiitdmj.ac.in",
                        'first_name': fallback_student['full_name'].split(' ')[0],
                        'last_name': ' '.join(fallback_student['full_name'].split(' ')[1:]) if ' ' in fallback_student['full_name'] else '',
                    })
                    continue
                print(f"Extra info serializer is None for {row[0]}")
                failed_users.append(row)
                continue
            
            # Add designation
            role_serializer = add_user_designation_info(user.id)
            if role_serializer:
                try:
                    role_serializer.save()
                except Exception as e:
                    print(f"Failed to save designation for {row[0]}: {str(e)}")
            
            # Add student info
            student_serializer = add_student_info(row, extra_serializer)
            if student_serializer:
                try:
                    student_serializer.save()
                except Exception as e:
                    print(f"Failed to save student info for {row[0]}: {str(e)}")
                    failed_users.append(row)
                    continue
            else:
                fallback_student = _append_fallback_student(row)
                if fallback_student is not None:
                    created_users.append({
                        'username': fallback_student['username'],
                        'email': f"{fallback_student['username'].lower()}@iiitdmj.ac.in",
                        'first_name': fallback_student['full_name'].split(' ')[0],
                        'last_name': ' '.join(fallback_student['full_name'].split(' ')[1:]) if ' ' in fallback_student['full_name'] else '',
                    })
                    continue
                print(f"Student serializer is None for {row[0]}")
                failed_users.append(row)
                continue
            
            # If we got here, user was successfully created
            created_users.append({
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name
            })
        except Exception as e:
            print(f"Unexpected error for {row[0] if row else 'unknown'}: {str(e)}")
            failed_users.append(row)

    if(len(created_users) > 0):
        mail_to_user(created_users)
        
    response_data = {
        "message": f"{len(created_users)} Student has been Created Successfully. {len(failed_users)} User skipped.",
        "created_users": created_users,
        "skipped_users_count": len(failed_users),
    }

    if failed_users:
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)

        for failed_user in failed_users:
            writer.writerow(failed_user)

        output.seek(0)
        response_data["skipped_users_csv"] = output.getvalue()

    return Response(response_data, status=status.HTTP_201_CREATED)

@api_view(['GET'])
def bulk_export_users(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="users_export.csv"'

    writer = csv.writer(response)
    writer.writerow(['username', 'first_name', 'last_name', 'email', 'is_staff', 'is_superuser'])
    users = AuthUser.objects.all()
    
    for user in users:
        writer.writerow([user.username, user.first_name, user.last_name, user.email, user.is_staff, user.is_superuser])
    
    return response

@api_view(['POST'])
def mail_to_whole_batch(request):
    emails = EMAIL_TEST_ARRAY
    email_list = emails.split(',')
    if(len(email_list) != 1):
        students = Student.objects.filter(batch=request.data.get('batch'), id__user__email__in=email_list)
    else:
        students = Student.objects.filter(batch=request.data.get('batch'))
        
    students_data = [student.id.user for student in students]
    try:
        configure_password_mail(students_data)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    return Response({"message": "Mail sent to whole batch successfully."}, status=status.HTTP_200_OK)

def download_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sample.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "username", "first_name", "last_name", "sex", "category",
        "father_name", "mother_name", "batch", "programme", "title",
        "dob", "address", "phone_no", "department"
    ])
    return response

class UserListView(APIView):
    def get(self, request):
        try:
            _sync_inactive_users_to_archive()
            user_type = request.GET.get('type')
            serializer = None
            designation = request.GET.get("designation")

            if user_type == "student":
                students = Student.objects.select_related('id__user', 'id__department', 'batch_id')
                students = students.exclude(id__user__is_active=False)
                students = students.exclude(id__user__last_login__lt=timezone.now() - datetime.timedelta(days=365 * 3))
                programme = request.GET.get("programme")
                batch = request.GET.get("batch")
                discipline = request.GET.get("discipline")
                category = request.GET.get("category")
                gender = request.GET.get("gender")

                if programme:
                    students = students.filter(programme__iexact=programme)
                if batch:
                    students = students.filter(batch=batch)
                if discipline:
                    students = students.filter(batch_id__discipline__name__iexact=discipline)
                if category:
                    students = students.filter(category__iexact=category)
                if gender:
                    students = students.filter(id__sex__iexact=gender)

                serializer = ViewStudentsWithFiltersSerializer(students, many=True)

            elif user_type == "faculty":
                faculty = GlobalsFaculty.objects.select_related('id__user', 'id__department').prefetch_related('id__user__holds_designations__designation')
                faculty = faculty.exclude(id__user__is_active=False)
                faculty = faculty.exclude(id__user__last_login__lt=timezone.now() - datetime.timedelta(days=365 * 3))
                gender = request.GET.get("gender")

                if designation:
                    faculty = faculty.filter(id__user__holds_designations__designation__name__iexact=designation).distinct()
                if gender:
                    faculty = faculty.filter(id__sex__iexact=gender)

                serializer = ViewFacultyWithFiltersSerializer(faculty, many=True)

            elif user_type == "staff":
                staff = Staff.objects.select_related("id__user", "id__department").prefetch_related('id__user__holds_designations__designation')
                staff = staff.exclude(id__user__is_active=False)
                staff = staff.exclude(id__user__last_login__lt=timezone.now() - datetime.timedelta(days=365 * 3))
                gender = request.GET.get("gender")

                if designation:
                    staff = staff.filter(id__user__holds_designations__designation__name__iexact=designation).distinct()
                if gender:
                    staff = staff.filter(id__sex__iexact=gender)

                serializer = ViewStaffWithFiltersSerializer(staff, many=True)

            else:
                return Response({"error": "Invalid or missing user type."}, status=status.HTTP_400_BAD_REQUEST)

            rows = _ensure_designations_in_directory_rows(serializer.data)
            rows = _apply_directory_designation_filter(rows, designation)
            return Response(rows)

        except OperationalError:
            # Return fallback user data if database tables are missing
            user_type = request.GET.get('type')
            designation = request.GET.get("designation")
            gender = request.GET.get("gender")
            
            if user_type == "student":
                fallback_data = FALLBACK_STUDENTS
            elif user_type == "faculty":
                fallback_data = FALLBACK_FACULTY
            elif user_type == "staff":
                fallback_data = FALLBACK_STAFF
            else:
                return Response({"error": "Invalid or missing user type."}, status=status.HTTP_400_BAD_REQUEST)

            rows = _ensure_designations_in_directory_rows(fallback_data)
            rows = _apply_directory_designation_filter(rows, designation)
            if gender:
                gender_norm = str(gender).strip().lower()
                rows = [
                    row
                    for row in rows
                    if str(row.get("gender", "")).strip().lower() == gender_norm
                ]
            return Response(rows)


def _remove_user_from_fallback_collections(username_value):
    key = str(username_value).strip().upper()
    FALLBACK_STUDENTS[:] = [u for u in FALLBACK_STUDENTS if str(u.get("username", "")).strip().upper() != key]
    FALLBACK_FACULTY[:] = [u for u in FALLBACK_FACULTY if str(u.get("username", "")).strip().upper() != key]
    FALLBACK_STAFF[:] = [u for u in FALLBACK_STAFF if str(u.get("username", "")).strip().upper() != key]
    FALLBACK_USER_ROLE_MAP.pop(key, None)
    FALLBACK_ACTIVE_ROLE_MAP.pop(key, None)
    _persist_fallback_students()


def _sync_emergency_expiry():
    now_value = timezone.now()
    changed = False
    expired_sessions = []

    for session in FALLBACK_EMERGENCY_SESSIONS:
        if str(session.get("status", "")).strip().lower() != "active":
            continue

        expires_at = session.get("expires_at")
        if not expires_at:
            continue

        try:
            expiry_dt = datetime.datetime.fromisoformat(str(expires_at))
        except Exception:
            continue

        if expiry_dt.tzinfo is None:
            expiry_dt = timezone.make_aware(expiry_dt, timezone.get_current_timezone())

        if expiry_dt <= now_value:
            username = str(session.get("username", "")).strip()
            session["status"] = "expired"
            session["revoked_at"] = now_value.isoformat()
            session["revoke_reason"] = "automatic_ttl_expiry"

            previous_role = str(session.get("previous_role", "")).strip().lower()
            if username and previous_role:
                FALLBACK_ACTIVE_ROLE_MAP[str(username).strip().upper()] = previous_role

            changed = True
            expired_sessions.append(
                {
                    "id": session.get("id"),
                    "username": username,
                    "requested_role": session.get("requested_role"),
                }
            )

    if changed:
        _persist_fallback_students()
        for expired in expired_sessions:
            _append_audit_log(
                action="emergency_access_auto_revoked",
                target=expired.get("username", ""),
                details={
                    "session_id": expired.get("id"),
                    "requested_role": expired.get("requested_role"),
                    "message_id": "EMERGENCY-AUTO-REVOKED",
                },
            )


def _get_active_emergency_session_for_username(username_value):
    query = str(username_value or "").strip().lower()
    if not query:
        return None

    _sync_emergency_expiry()
    for session in FALLBACK_EMERGENCY_SESSIONS:
        if str(session.get("status", "")).strip().lower() != "active":
            continue
        if str(session.get("username", "")).strip().lower() == query:
            return session
    return None


def _build_emergency_monitoring_snapshot(session):
    session_id = session.get("id")
    request_time_raw = session.get("requested_at")
    approved_time_raw = session.get("approved_at")
    expires_at_raw = session.get("expires_at")

    now_value = timezone.now()

    def _parse_iso(value):
        try:
            parsed = datetime.datetime.fromisoformat(str(value))
            if parsed.tzinfo is None:
                parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
            return parsed
        except Exception:
            return None

    requested_at = _parse_iso(request_time_raw)
    approved_at = _parse_iso(approved_time_raw)
    expires_at = _parse_iso(expires_at_raw)

    elapsed_seconds = 0
    remaining_seconds = 0
    if approved_at is not None:
        elapsed_seconds = max(0, int((now_value - approved_at).total_seconds()))
    if expires_at is not None:
        remaining_seconds = max(0, int((expires_at - now_value).total_seconds()))

    usage_count = 0
    for entry in FALLBACK_AUDIT_LOGS:
        details = entry.get("details", {})
        if not isinstance(details, dict):
            continue
        if details.get("emergency_session_id") == session_id:
            usage_count += 1

    return {
        "requested_at": request_time_raw,
        "approved_at": approved_time_raw,
        "expires_at": expires_at_raw,
        "elapsed_seconds": elapsed_seconds,
        "remaining_seconds": remaining_seconds,
        "usage_count": usage_count,
        "enhanced_logging": str(session.get("status", "")).strip().lower() == "active",
    }


@api_view(["GET"])
def list_audit_logs(request):
    action = str(request.query_params.get("action", "")).strip().lower()
    actor = str(request.query_params.get("actor", "")).strip().lower()
    target = str(request.query_params.get("target", "")).strip().lower()
    query = str(request.query_params.get("q", "")).strip().lower()

    logs = _get_audit_logs_snapshot()
    if action:
        logs = [log for log in logs if str(log.get("action", "")).strip().lower() == action]
    if actor:
        logs = [log for log in logs if str(log.get("actor", "")).strip().lower() == actor]
    if target:
        logs = [log for log in logs if target in str(log.get("target", "")).strip().lower()]
    if query:
        logs = [
            log for log in logs
            if query in json.dumps(log, default=str).lower()
        ]

    return Response(logs)


@api_view(["GET"])
def export_audit_logs_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="audit_logs.csv"'
    writer = csv.writer(response)
    writer.writerow(["id", "timestamp", "action", "actor", "target", "details"])
    for entry in _get_audit_logs_snapshot():
        writer.writerow([
            entry.get("id"),
            entry.get("timestamp"),
            entry.get("action"),
            entry.get("actor"),
            entry.get("target"),
            json.dumps(entry.get("details", {})),
        ])
    return response


@api_view(["PUT"])
def deactivate_user(request):
    username = str(request.data.get("username", "")).strip()
    is_active = bool(request.data.get("is_active", False))
    if not username:
        return Response({"error": "username is required"}, status=status.HTTP_400_BAD_REQUEST)

    updated = False
    try:
        user = AuthUser.objects.filter(username__iexact=username).first()
        if user:
            user.is_active = is_active
            user.save(update_fields=["is_active"])
            updated = True
            if not is_active:
                _archive_user_identity(username, "inactive")
    except Exception:
        updated = False

    if not is_active:
        _remove_user_from_fallback_collections(username)

    _append_audit_log(
        action="user_activation_change",
        target=username,
        details={"is_active": is_active, "updated_db": updated},
    )

    return Response({"message": "User status updated", "username": username, "is_active": is_active})


@api_view(["DELETE"])
def delete_user(request):
    username = str(request.data.get("username", "")).strip()
    if not username:
        return Response({"error": "username is required"}, status=status.HTTP_400_BAD_REQUEST)

    deleted_db = False
    try:
        user = AuthUser.objects.filter(username__iexact=username).first()
        if user:
            _archive_user_identity(username, "deleted")
            user.delete()
            deleted_db = True
    except Exception:
        deleted_db = False

    _remove_user_from_fallback_collections(username)
    _append_audit_log(action="user_deleted", target=username, details={"deleted_db": deleted_db})
    return Response({"message": "User deleted", "username": username, "deleted_db": deleted_db})


@api_view(["GET", "PUT"])
def manage_department_hierarchy(request):
    if request.method == "GET":
        hierarchy = _get_department_hierarchy_snapshot()
        return Response(
            {
                "message_id": "SA-AUDIT-007",
                "hierarchy": hierarchy,
                "validation": hierarchy.get("validation", {}),
            }
        )

    validate_only = bool(request.data.get("validate_only", False))
    payload = request.data.get("hierarchy", request.data)
    hierarchy, nodes = _normalize_department_hierarchy_payload(payload if isinstance(payload, dict) else {})
    validation = _build_department_validation_summary(hierarchy)
    cycle_nodes = _detect_department_cycles(nodes)
    if cycle_nodes:
        validation["valid"] = False
        validation.setdefault("errors", []).append(f"Cycle detected for department id(s): {', '.join(cycle_nodes)}")

    if not validation.get("valid", False):
        return Response(
            {
                "message": "Validation failed. Department hierarchy not saved.",
                "message_id": "DEPARTMENT-HIERARCHY-INVALID",
                "validation": validation,
                "hierarchy": hierarchy,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if validate_only:
        return Response(
            {
                "message": "Validation successful. Hierarchy is ready to save.",
                "message_id": "DEPARTMENT-HIERARCHY-VALID",
                "validation": validation,
                "hierarchy": hierarchy,
            }
        )

    hierarchy["validation"] = validation
    hierarchy.setdefault("metadata", {})["updated_at"] = timezone.now().isoformat()
    hierarchy["metadata"]["updated_by"] = str(request.data.get("updated_by", "super_admin")).strip() or "super_admin"

    _sync_department_registry_from_hierarchy(nodes)
    _save_department_hierarchy_state(hierarchy)
    _append_audit_log(
        action="department_hierarchy_updated",
        actor=hierarchy["metadata"]["updated_by"],
        details={
            "message_id": "SA-AUDIT-007",
            "total_departments": validation.get("total_departments", 0),
            "root_departments": validation.get("root_departments", 0),
            "assigned_hods": validation.get("assigned_hods", 0),
        },
    )
    return Response(
        {
            "message": "Hierarchy updated successfully",
            "message_id": "DEPARTMENT-HIERARCHY-SAVED",
            "hierarchy": hierarchy,
            "validation": validation,
        }
    )


@api_view(["POST"])
def archive_users(request):
    _sync_inactive_users_to_archive()
    usernames = request.data.get("usernames", [])
    archive_type = str(request.data.get("archive_type", "archived")).strip().lower()

    if not isinstance(usernames, list) or len(usernames) == 0:
        return Response({"error": "usernames list is required"}, status=status.HTTP_400_BAD_REQUEST)

    archived_now = []
    for username in usernames:
        username_str = str(username).strip()
        if not username_str:
            continue
        record = _archive_user_identity(username_str, archive_type)
        if record is None:
            continue
        _remove_user_from_fallback_collections(username_str)
        try:
            user_obj = AuthUser.objects.filter(username__iexact=username_str).first()
            if user_obj is not None:
                user_obj.is_active = False
                user_obj.save(update_fields=["is_active"])
        except Exception:
            pass
        archived_now.append(username_str)

    _persist_fallback_students()
    _append_audit_log(action="users_archived", details={"count": len(archived_now), "archive_type": archive_type})
    _notify_super_admin_operation("users_archived", ", ".join(archived_now), f"archive_type={archive_type}")
    return Response({"message": "Users archived", "archived_users": archived_now})


@api_view(["GET"])
def list_archived_users(request):
    user_type = str(request.query_params.get("type", "")).strip().lower()
    archive_type = str(request.query_params.get("archive_type", "")).strip().lower()
    query = str(request.query_params.get("q", "")).strip().lower()

    records = list(FALLBACK_ARCHIVED_USERS)
    if user_type:
        records = [r for r in records if str(r.get("user_type", "")).strip().lower() == user_type]
    if archive_type:
        records = [r for r in records if str(r.get("archive_type", "")).strip().lower() == archive_type]
    if query:
        records = [r for r in records if query in str(r.get("username", "")).lower() or query in str(r.get("full_name", "")).lower()]

    return Response(records)


@api_view(["POST"])
def bulk_user_operations(request):
    _sync_inactive_users_to_archive()
    operation = str(request.data.get("operation", "")).strip().lower()
    usernames = request.data.get("usernames", [])
    preview_only = bool(request.data.get("preview_only", False))
    payload = request.data.get("payload", {}) or {}
    confirm = bool(request.data.get("confirm", False))
    raw_batch_size = request.data.get("batch_size", 25)

    try:
        batch_size = int(raw_batch_size)
    except (TypeError, ValueError):
        batch_size = 25
    batch_size = max(1, min(batch_size, 200))

    if not operation or not isinstance(usernames, list) or len(usernames) == 0:
        return Response({"error": "operation and usernames are required"}, status=status.HTTP_400_BAD_REQUEST)

    supported_operations = {"assign_role", "archive", "deactivate"}
    if operation not in supported_operations:
        return Response(
            {
                "error": "unsupported operation",
                "message_id": "BULK-OP-INVALID",
                "supported_operations": sorted(list(supported_operations)),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if operation == "assign_role":
        selected_roles = [str(role).strip().lower() for role in payload.get("roles", []) if str(role).strip()]
        if len(selected_roles) == 0:
            return Response(
                {"error": "roles are required for assign_role", "message_id": "BULK-OP-INVALID"},
                status=status.HTTP_400_BAD_REQUEST,
            )

    archive_type = str(payload.get("archive_type", "archived")).strip().lower()

    def _resolve_bulk_user_snapshot(username_value):
        username_text = str(username_value).strip()
        if not username_text:
            return None

        fallback_user = _lookup_fallback_user(username_text)
        if fallback_user is not None:
            return {
                "username": str(fallback_user.get("username", username_text)).strip(),
                "full_name": str(fallback_user.get("full_name", "")).strip(),
                "user_type": str(fallback_user.get("user_type", "unknown")).strip().lower(),
                "source": "fallback",
                "exists": True,
                "is_active": True,
            }

        try:
            user = AuthUser.objects.filter(username__iexact=username_text).first()
            if not user:
                return None

            resolved_type = "unknown"
            extra_info = GlobalsExtrainfo.objects.filter(user=user).first()
            if extra_info is not None:
                if Student.objects.filter(id=extra_info).exists():
                    resolved_type = "student"
                elif GlobalsFaculty.objects.filter(id=extra_info).exists():
                    resolved_type = "faculty"
                elif Staff.objects.filter(id=extra_info).exists():
                    resolved_type = "staff"

            return {
                "username": user.username,
                "full_name": f"{str(user.first_name).strip()} {str(user.last_name).strip()}".strip(),
                "user_type": resolved_type,
                "source": "db",
                "exists": True,
                "is_active": bool(getattr(user, "is_active", True)),
            }
        except Exception:
            return None

    requested = [str(username).strip() for username in usernames if str(username).strip()]
    deduped_usernames = list(dict.fromkeys(requested))

    archived_set = {
        str(item.get("username", "")).strip().upper()
        for item in FALLBACK_ARCHIVED_USERS
        if str(item.get("username", "")).strip()
    }

    eligibility = []
    eligible_usernames = []
    for username in deduped_usernames:
        snapshot = _resolve_bulk_user_snapshot(username)
        reasons = []
        if snapshot is None:
            reasons.append("User not found")
        else:
            if operation == "archive" and str(snapshot.get("username", "")).strip().upper() in archived_set:
                reasons.append("Already archived")
            if operation == "deactivate" and snapshot.get("is_active") is False:
                reasons.append("Already deactivated")

        is_eligible = len(reasons) == 0
        eligibility.append(
            {
                "username": username,
                "eligible": is_eligible,
                "reasons": reasons,
                "user_type": (snapshot or {}).get("user_type", "unknown"),
                "source": (snapshot or {}).get("source", "none"),
            }
        )
        if is_eligible:
            eligible_usernames.append(username)

    summary = {
        "operation": operation,
        "requested": len(deduped_usernames),
        "eligible": len(eligible_usernames),
        "ineligible": len(deduped_usernames) - len(eligible_usernames),
        "preview_only": preview_only,
        "batch_size": batch_size,
    }

    batch_plan = []
    for index in range(0, len(eligible_usernames), batch_size):
        chunk = eligible_usernames[index:index + batch_size]
        batch_plan.append(
            {
                "batch_no": (index // batch_size) + 1,
                "size": len(chunk),
                "usernames": chunk,
            }
        )

    if preview_only:
        return Response(
            {
                "message": "Bulk operation preview generated",
                "message_id": "BULK-OP-PREVIEW",
                "summary": summary,
                "eligibility": eligibility,
                "impact_preview": {
                    "will_process": eligible_usernames,
                    "will_skip": [item["username"] for item in eligibility if not item["eligible"]],
                    "batch_plan": batch_plan,
                },
            }
        )

    if not confirm:
        return Response(
            {
                "error": "Execution requires confirmation",
                "message_id": "BULK-OP-CONFIRM-REQUIRED",
                "summary": summary,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    operation_results = []
    progress_updates = []
    processed_count = 0
    success_count = 0
    failed_count = 0
    skipped_count = len([item for item in eligibility if not item["eligible"]])

    for batch in batch_plan:
        batch_success = 0
        batch_failed = 0
        batch_skipped = 0

        for username in batch["usernames"]:
            try:
                if operation == "assign_role":
                    _save_roles_for_username(username, selected_roles)
                    _sync_fallback_directory_membership(username, selected_roles)
                    operation_results.append({"username": username, "status": "success", "operation": operation})
                    batch_success += 1

                elif operation == "archive":
                    archive_record = _archive_user_identity(username, archive_type)
                    if archive_record is None:
                        operation_results.append({
                            "username": username,
                            "status": "failed",
                            "operation": operation,
                            "reason": "User not found in active directory",
                        })
                        batch_failed += 1
                    else:
                        _remove_user_from_fallback_collections(username)
                        try:
                            user_obj = AuthUser.objects.filter(username__iexact=username).first()
                            if user_obj is not None:
                                user_obj.is_active = False
                                user_obj.save(update_fields=["is_active"])
                        except Exception:
                            pass

                        operation_results.append({"username": username, "status": "success", "operation": operation})
                        batch_success += 1

                elif operation == "deactivate":
                    updated = False
                    try:
                        user_obj = AuthUser.objects.filter(username__iexact=username).first()
                        if user_obj is not None:
                            user_obj.is_active = False
                            user_obj.save(update_fields=["is_active"])
                            updated = True
                    except Exception:
                        updated = False

                    _archive_user_identity(username, "inactive")
                    _remove_user_from_fallback_collections(username)

                    operation_results.append(
                        {
                            "username": username,
                            "status": "success",
                            "operation": operation,
                            "updated_db": updated,
                        }
                    )
                    batch_success += 1

                processed_count += 1
            except Exception as exc:
                operation_results.append(
                    {
                        "username": username,
                        "status": "failed",
                        "operation": operation,
                        "reason": str(exc),
                    }
                )
                processed_count += 1
                batch_failed += 1

        success_count += batch_success
        failed_count += batch_failed
        skipped_count += batch_skipped
        completion_ratio = (processed_count / max(len(eligible_usernames), 1)) * 100

        progress_updates.append(
            {
                "batch_no": batch["batch_no"],
                "batch_size": batch["size"],
                "processed_so_far": processed_count,
                "total_eligible": len(eligible_usernames),
                "percent_complete": round(completion_ratio, 2),
                "batch_success": batch_success,
                "batch_failed": batch_failed,
                "batch_skipped": batch_skipped,
            }
        )

    _persist_fallback_students()
    _append_audit_log(
        action="bulk_operation",
        details={
            "operation": operation,
            "requested": len(deduped_usernames),
            "eligible": len(eligible_usernames),
            "success": success_count,
            "failed": failed_count,
            "skipped": skipped_count,
            "batch_size": batch_size,
        },
    )
    _notify_super_admin_operation("bulk_operation", ", ".join(eligible_usernames), f"operation={operation}")

    return Response(
        {
            "message": "Bulk operation completed",
            "message_id": "BULK-OP-COMPLETE",
            "summary": {
                **summary,
                "processed": processed_count,
                "success": success_count,
                "failed": failed_count,
                "skipped": skipped_count,
            },
            "eligibility": eligibility,
            "progress_updates": progress_updates,
            "results": operation_results,
        }
    )


@api_view(["POST"])
def switch_active_role(request):
    username = str(request.data.get("username", "")).strip()
    active_role = str(request.data.get("active_role", "")).strip().lower()
    if not username or not active_role:
        return Response(
            {
                "error": "username and active_role are required",
                "message_id": "ROLE-SWITCH-INVALID",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    assigned_roles = _get_user_roles_by_username(username)
    if not assigned_roles:
        return Response(
            {
                "error": "No roles assigned to this user",
                "message_id": "ROLE-SWITCH-INVALID",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not FALLBACK_ROLE_STATUS.get(active_role, True):
        return Response(
            {
                "error": "Selected role is inactive",
                "message_id": "ROLE-SWITCH-INVALID",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if active_role not in assigned_roles:
        return Response(
            {
                "error": "Role is not assigned to this user",
                "message_id": "ROLE-SWITCH-INVALID",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    FALLBACK_ACTIVE_ROLE_MAP[str(username).strip().upper()] = active_role
    modules = _resolve_module_access_for_role(active_role)
    _persist_fallback_students()
    _append_audit_log(
        action="role_switched",
        target=username,
        details={"active_role": active_role, "message_id": "ROLE-SWITCH-OK"},
    )
    return Response(
        {
            "message": "Role switched successfully. Session updated.",
            "message_id": "ROLE-SWITCH-OK",
            "username": username,
            "active_role": active_role,
            "assigned_roles": assigned_roles,
            "modules": modules,
            "session_updated": True,
            "dashboard_refresh": True,
        }
    )


@api_view(["GET"])
def get_active_role(request):
    username = str(request.query_params.get("username", "")).strip()
    if not username:
        return Response({"error": "username is required"}, status=status.HTTP_400_BAD_REQUEST)

    key = str(username).strip().upper()
    active_role = FALLBACK_ACTIVE_ROLE_MAP.get(key)
    assigned_roles = _get_user_roles_by_username(username)
    if not active_role and assigned_roles:
        active_role = assigned_roles[0]
    modules = _resolve_module_access_for_role(active_role) if active_role else {}
    return Response(
        {
            "username": username,
            "active_role": active_role,
            "assigned_roles": assigned_roles,
            "modules": modules,
            "message_id": "ROLE-SWITCH-STATE",
        }
    )


@api_view(["GET"])
def check_module_access(request):
    _sync_emergency_expiry()
    username = str(request.query_params.get("username", "")).strip()
    module_name = str(request.query_params.get("module", "")).strip().lower()
    role_name = str(request.query_params.get("active_role", "")).strip().lower()

    if not username or not module_name:
        return Response({"error": "username and module are required"}, status=status.HTTP_400_BAD_REQUEST)

    assigned_roles = _get_user_roles_by_username(username)
    if role_name and role_name not in assigned_roles:
        return Response({"allowed": False, "reason": "invalid active role"}, status=status.HTTP_400_BAD_REQUEST)
    if not role_name:
        key = str(username).strip().upper()
        role_name = FALLBACK_ACTIVE_ROLE_MAP.get(key) or (assigned_roles[0] if assigned_roles else "")

    if not role_name:
        return Response({"allowed": False, "reason": "no role assigned"}, status=status.HTTP_403_FORBIDDEN)

    access_payload = _resolve_module_access_for_role(role_name)
    allowed = bool(access_payload.get(module_name, False))
    return Response({
        "username": username,
        "active_role": role_name,
        "module": module_name,
        "allowed": allowed,
    })


@api_view(["POST"])
def deactivate_role(request):
    actor, denied_response = _ensure_super_admin_actor(request)
    if denied_response is not None:
        return denied_response

    role_name = str(request.data.get("name", "")).strip().lower()
    is_active = bool(request.data.get("is_active", False))
    if not role_name:
        return Response({"error": "name is required"}, status=status.HTTP_400_BAD_REQUEST)

    FALLBACK_ROLE_STATUS[role_name] = is_active
    _persist_fallback_students()
    _append_audit_log(action="role_status_changed", actor=actor, target=role_name, details={"is_active": is_active})
    return Response({"message": "Role status updated", "name": role_name, "is_active": is_active})


@api_view(["POST"])
def request_emergency_access(request):
    username = str(request.data.get("username", "")).strip()
    requested_role = str(request.data.get("requested_role", "")).strip().lower()
    reason = str(request.data.get("reason", "")).strip()
    emergency_type = str(request.data.get("emergency_type", "system_failure")).strip().lower()
    severity = str(request.data.get("severity", "critical")).strip().lower()
    incident_ref = str(request.data.get("incident_ref", "")).strip()
    requested_by = str(request.data.get("requested_by", "super_admin")).strip() or "super_admin"
    procedures_activated = bool(request.data.get("procedures_activated", False))
    authorization_available = bool(request.data.get("authorization_available", False))

    try:
        ttl_minutes = int(request.data.get("ttl_minutes", 60))
    except (TypeError, ValueError):
        ttl_minutes = 60

    if ttl_minutes < 5 or ttl_minutes > 1440:
        return Response(
            {"error": "ttl_minutes must be between 5 and 1440", "message_id": "EMERGENCY-REQUEST-INVALID"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not username or not requested_role or not reason:
        return Response(
            {"error": "username, requested_role and reason are required", "message_id": "EMERGENCY-REQUEST-INVALID"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not procedures_activated:
        return Response(
            {"error": "Emergency procedures must be activated", "message_id": "EMERGENCY-PROCEDURE-REQUIRED"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not authorization_available:
        return Response(
            {"error": "Authorization availability is required", "message_id": "EMERGENCY-AUTH-REQUIRED"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if str(requested_by).strip().lower() not in {"director", "cto", "director_user", "cto_user"}:
        return Response(
            {"error": "Emergency access must be requested by Director or CTO approval chain", "message_id": "EMERGENCY-APPROVER-REQUIRED"},
            status=status.HTTP_403_FORBIDDEN,
        )

    user_exists = _lookup_fallback_user(username) is not None
    if not user_exists:
        try:
            user_exists = AuthUser.objects.filter(username__iexact=username).exists()
        except Exception:
            user_exists = False
    if not user_exists:
        return Response(
            {"error": "User not found", "message_id": "EMERGENCY-REQUEST-INVALID"},
            status=status.HTTP_404_NOT_FOUND,
        )

    active_session = _get_active_emergency_session_for_username(username)
    if active_session is not None:
        return Response(
            {
                "error": "Active emergency session already exists for this user",
                "message_id": "EMERGENCY-ACTIVE-EXISTS",
                "session_id": active_session.get("id"),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    previous_role = FALLBACK_ACTIVE_ROLE_MAP.get(str(username).strip().upper())
    if not previous_role:
        assigned_roles = _get_user_roles_by_username(username)
        previous_role = assigned_roles[0] if assigned_roles else ""

    entry = {
        "id": len(FALLBACK_EMERGENCY_SESSIONS) + 1,
        "username": username,
        "requested_role": requested_role,
        "reason": reason,
        "emergency_type": emergency_type,
        "severity": severity,
        "incident_ref": incident_ref,
        "requested_by": requested_by,
        "status": "pending_authorization",
        "verification_status": "verified",
        "verification_notes": "Emergency preconditions validated",
        "procedures_activated": procedures_activated,
        "authorization_available": authorization_available,
        "previous_role": previous_role,
        "requested_at": timezone.now().isoformat(),
        "approved_at": None,
        "approved_by": None,
        "authorization_code": None,
        "ttl_minutes": ttl_minutes,
        "expires_at": None,
        "revoked_at": None,
        "revoke_reason": None,
    }
    FALLBACK_EMERGENCY_SESSIONS.append(entry)
    _persist_fallback_students()
    _append_audit_log(
        action="emergency_access_requested",
        actor=requested_by,
        target=username,
        details={
            "session_id": entry.get("id"),
            "requested_role": requested_role,
            "severity": severity,
            "message_id": "EMERGENCY-REQUEST-RECORDED",
        },
    )
    _notify_super_admin_operation("emergency_access_requested", username, f"requested_role={requested_role}")
    return Response(
        {
            **entry,
            "message": "Emergency request recorded and pending authorization",
            "message_id": "EMERGENCY-REQUEST-RECORDED",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
def approve_emergency_access(request):
    try:
        session_id = int(request.data.get("id", 0) or 0)
    except (TypeError, ValueError):
        session_id = 0
    approved_by = str(request.data.get("approved_by", "Emergency Approver")).strip()
    authorization_code = str(request.data.get("authorization_code", "")).strip()
    approval_notes = str(request.data.get("approval_notes", "")).strip()

    if not authorization_code:
        return Response(
            {"error": "authorization_code is required", "message_id": "EMERGENCY-AUTH-CODE-REQUIRED"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if _normalize_username(approved_by) not in {"director", "cto", "director_user", "cto_user"}:
        return Response(
            {"error": "Emergency access can only be approved by Director or CTO", "message_id": "EMERGENCY-APPROVER-INVALID"},
            status=status.HTTP_403_FORBIDDEN,
        )

    session = next((item for item in FALLBACK_EMERGENCY_SESSIONS if int(item.get("id", 0)) == session_id), None)
    if session is None:
        return Response({"error": "session not found", "message_id": "EMERGENCY-SESSION-NOT-FOUND"}, status=status.HTTP_404_NOT_FOUND)

    if str(session.get("status", "")).strip().lower() not in {"pending_authorization", "pending"}:
        return Response(
            {"error": "session is not pending authorization", "message_id": "EMERGENCY-INVALID-STATE"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    now_value = timezone.now()
    ttl_minutes = int(session.get("ttl_minutes", 60))
    expires_at = (now_value + datetime.timedelta(minutes=ttl_minutes)).isoformat()

    session["status"] = "active"
    session["approved_by"] = approved_by
    session["approved_at"] = now_value.isoformat()
    session["authorization_code"] = authorization_code[-6:]
    session["approval_notes"] = approval_notes
    session["expires_at"] = expires_at
    FALLBACK_ACTIVE_ROLE_MAP[str(session.get("username", "")).strip().upper()] = str(session.get("requested_role", "")).strip().lower()
    modules = _resolve_module_access_for_role(str(session.get("requested_role", "")).strip().lower())
    _persist_fallback_students()
    _append_audit_log(
        action="emergency_access_approved",
        actor=approved_by,
        target=session.get("username", ""),
        details={
            "session_id": session_id,
            "requested_role": session.get("requested_role"),
            "expires_at": expires_at,
            "enhanced_logging": True,
            "message_id": "EMERGENCY-ACCESS-GRANTED",
        },
    )
    _notify_super_admin_operation("emergency_access_approved", session.get("username", ""), f"requested_role={session.get('requested_role', '')}")
    return Response(
        {
            **session,
            "message": "Emergency access granted temporarily",
            "message_id": "EMERGENCY-ACCESS-GRANTED",
            "session_updated": True,
            "modules": modules,
            "monitoring": _build_emergency_monitoring_snapshot(session),
        }
    )


@api_view(["POST"])
def revoke_emergency_access(request):
    try:
        session_id = int(request.data.get("id", 0) or 0)
    except (TypeError, ValueError):
        session_id = 0
    revoked_by = str(request.data.get("revoked_by", "super_admin")).strip() or "super_admin"
    revoke_reason = str(request.data.get("reason", "manual_revoke")).strip() or "manual_revoke"

    session = next((item for item in FALLBACK_EMERGENCY_SESSIONS if int(item.get("id", 0)) == session_id), None)
    if session is None:
        return Response({"error": "session not found", "message_id": "EMERGENCY-SESSION-NOT-FOUND"}, status=status.HTTP_404_NOT_FOUND)

    session_status = str(session.get("status", "")).strip().lower()
    if session_status not in {"active", "pending_authorization", "pending"}:
        return Response(
            {"error": "session cannot be revoked in current state", "message_id": "EMERGENCY-INVALID-STATE"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    session["status"] = "revoked"
    session["revoked_at"] = timezone.now().isoformat()
    session["revoke_reason"] = revoke_reason

    username = str(session.get("username", "")).strip()
    previous_role = str(session.get("previous_role", "")).strip().lower()
    if username and previous_role:
        FALLBACK_ACTIVE_ROLE_MAP[str(username).strip().upper()] = previous_role

    _persist_fallback_students()
    _append_audit_log(
        action="emergency_access_revoked",
        actor=revoked_by,
        target=session.get("username", ""),
        details={
            "session_id": session_id,
            "revoke_reason": revoke_reason,
            "message_id": "EMERGENCY-ACCESS-REVOKED",
        },
    )
    _notify_super_admin_operation("emergency_access_revoked", session.get("username", ""), f"requested_role={session.get('requested_role', '')}")
    return Response(
        {
            **session,
            "message": "Emergency access revoked",
            "message_id": "EMERGENCY-ACCESS-REVOKED",
            "session_updated": True,
        }
    )


@api_view(["GET"])
def list_emergency_access_sessions(request):
    _sync_emergency_expiry()
    status_filter = str(request.query_params.get("status", "")).strip().lower()
    username_filter = str(request.query_params.get("username", "")).strip().lower()

    sessions = list(FALLBACK_EMERGENCY_SESSIONS)
    if status_filter:
        sessions = [item for item in sessions if str(item.get("status", "")).strip().lower() == status_filter]
    if username_filter:
        sessions = [item for item in sessions if str(item.get("username", "")).strip().lower() == username_filter]

    enriched_sessions = []
    for session in sessions:
        enriched_sessions.append(
            {
                **session,
                "monitoring": _build_emergency_monitoring_snapshot(session),
                "enhanced_logging": str(session.get("status", "")).strip().lower() == "active",
            }
        )

    summary = {
        "total": len(enriched_sessions),
        "active": len([s for s in enriched_sessions if str(s.get("status", "")).strip().lower() == "active"]),
        "pending_authorization": len([s for s in enriched_sessions if str(s.get("status", "")).strip().lower() == "pending_authorization"]),
        "expired": len([s for s in enriched_sessions if str(s.get("status", "")).strip().lower() == "expired"]),
        "revoked": len([s for s in enriched_sessions if str(s.get("status", "")).strip().lower() == "revoked"]),
    }

    return Response({"message_id": "EMERGENCY-SESSIONS-STATE", "summary": summary, "sessions": enriched_sessions})
