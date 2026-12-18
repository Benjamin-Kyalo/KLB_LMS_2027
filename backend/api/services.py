"""Shared backend helpers for auditing, notifications, tables and exports."""

import csv
import hashlib
import io
from datetime import date, datetime, time
from decimal import Decimal

from django.db.models.fields.files import FieldFile
from django.http import HttpResponse
from django.utils import timezone

from learning.models import AuditLog, Notification

SENSITIVE_FIELDS = {
    "password",
    "last_login",
    "is_superuser",
    "token",
    "key",
    "token_hash",
}


def client_ip(request):
    if request is None:
        return ""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return (request.META.get("REMOTE_ADDR") or "")[:64]


def user_agent(request):
    if request is None:
        return ""
    return (request.META.get("HTTP_USER_AGENT") or "")[:255]


def identifier_hash(value):
    return hashlib.sha256(str(value).strip().lower().encode("utf-8")).hexdigest()


def _json_safe(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return timezone.localtime(value).isoformat() if timezone.is_aware(value) else value.isoformat()
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, FieldFile):
        return value.name or ""
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    return str(value)


def snapshot(instance):
    """Return a JSON-safe snapshot of concrete model fields for audit diffs."""
    if instance is None:
        return {}
    data = {}
    for field in instance._meta.concrete_fields:
        if field.name in SENSITIVE_FIELDS:
            continue
        value = getattr(instance, field.attname, None)
        data[field.name] = _json_safe(value)
    return data


def changed_fields(before, after):
    before = before or {}
    after = after or {}
    keys = set(before) | set(after)
    return {key: {"before": before.get(key), "after": after.get(key)} for key in sorted(keys) if before.get(key) != after.get(key)}


def log_event(
    request,
    actor,
    action,
    entity_type="",
    entity_id="",
    before=None,
    after=None,
    details=None,
):
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=str(action)[:120],
        entity_type=str(entity_type or "")[:60],
        entity_id=str(entity_id or "")[:64],
        before=before or {},
        after=after or {},
        details=details or {},
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )


def log_action(request, actor, verb, entity_type, instance_or_id, before=None, after=None, details=None):
    entity_id = getattr(instance_or_id, "pk", instance_or_id)
    before = before or {}
    after = after or {}
    extra = dict(details or {})
    if before and after:
        changes = changed_fields(before, after)
        if changes:
            extra["changes"] = changes
    return log_event(
        request,
        actor,
        f"{verb} {entity_type.replace('_', ' ')}",
        entity_type,
        entity_id,
        before=before,
        after=after,
        details=extra,
    )


def notify(recipient, title, message="", link="", category=Notification.Category.ACTION, actor=None):
    """Create an in-app notification for an active recipient."""
    if recipient is None or not getattr(recipient, "pk", None) or not recipient.is_active:
        return None
    if actor is not None and getattr(actor, "pk", None) == recipient.pk:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor if getattr(actor, "pk", None) else None,
        title=str(title)[:180],
        message=message or "",
        link=(link or "")[:255],
        category=category,
    )


def format_cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, datetime):
        return timezone.localtime(value).isoformat() if timezone.is_aware(value) else value.isoformat()
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, (dict, list)):
        import json

        return json.dumps(value, ensure_ascii=False)
    return value


def csv_response(filename, columns, rows):
    """columns: [(header, accessor_or_attr)], rows: iterable of dicts/objects."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow([header for header, _ in columns])
    for row in rows:
        values = []
        for _, accessor in columns:
            if callable(accessor):
                value = accessor(row)
            elif isinstance(row, dict):
                value = row.get(accessor)
            else:
                value = row
                for part in str(accessor).split("."):
                    value = getattr(value, part, None) if value is not None else None
            values.append(format_cell(value))
        writer.writerow(values)
    return response
