# seedbuyer/services.py
import logging
import threading
from decimal import Decimal
from datetime import date, datetime

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import ForeignKey, DecimalField, DateField

logger = logging.getLogger(__name__)

IGNORED_FIELDS = {"rtime"}


def pretty_value(field, value):
    if value is None:
        return "(খালি)"

    if isinstance(field, ForeignKey):
        try:
            related = field.related_model
            obj = related.objects.filter(pk=value).first()
            return f"{obj} (id={value})" if obj else f"(id={value})"
        except Exception:
            return str(value)

    if isinstance(field, DecimalField):
        return f"{Decimal(value):.2f}"

    if isinstance(field, (date, datetime)):
        return value.strftime("%Y-%m-%d") if isinstance(field, DateField) \
               else value.strftime("%Y-%m-%d %H:%M:%S")

    return str(value)


def snapshot(instance):
    data = {}
    for f in instance._meta.concrete_fields:
        if f.name in IGNORED_FIELDS:
            continue
        raw = getattr(instance, f.attname, None)
        data[f.name] = (raw, pretty_value(f, raw))
    return data


def build_diff(old_snapshot, new_snapshot, clip_len=60):
    def clip(s):
        return s if len(s) <= clip_len else s[:clip_len] + "…"

    lines = []
    for name in old_snapshot:
        old_raw, old_pretty = old_snapshot[name]
        new_raw, new_pretty = new_snapshot.get(name, (None, None))
        if old_raw != new_raw:
            lines.append(f"  • {name}: {clip(old_pretty)!r}  →  {clip(new_pretty)!r}")
    return lines


def send_mail_async(subject, body):
    """Background thread-এ মেইল পাঠায়।"""
    def _send():
        recipient = getattr(settings, "NOTIFICATION_EMAIL", None)
        if not recipient:
            logger.warning("NOTIFICATION_EMAIL সেট নেই")
            return
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False,
            )
        except Exception:
            logger.exception("SBCBill email fail")

    threading.Thread(target=_send, daemon=True).start()