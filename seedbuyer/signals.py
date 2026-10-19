# seedbuyer/signals.py
from django.db import transaction
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import SBCBill
from .services import snapshot, build_diff, send_mail_async


@receiver(pre_save, sender=SBCBill)
def cache_old_sbcbill(sender, instance, **kwargs):
    instance._old_values = None
    if not instance.bill_no:
        return
    try:
        instance._old_values = snapshot(sender.objects.get(pk=instance.bill_no))
    except sender.DoesNotExist:
        pass


@receiver(post_save, sender=SBCBill)
def notify_sbcbill_change(sender, instance, created, raw=False, **kwargs):
    if raw or getattr(instance, "_skip_notification", False):
        return

    action = "CREATED" if created else "UPDATED"
    subject = f"[SBCBill] {action} – {instance.bill_no}"

    lines = [
        f"Action    : {action}",
        f"Bill No   : {instance.bill_no}",
        f"Bill Date : {instance.bill_date}",
        f"Landlord  : {instance.cc_ID_id}",
        f"Debt      : {instance.debt_bill}",
        f"Credit    : {instance.credit_bill}",
        f"Saved at  : {timezone.now():%Y-%m-%d %H:%M:%S}",
        "",
    ]

    if created:
        lines.append("🆕 নতুন row insert হয়েছে।")
    else:
        diff = build_diff(instance._old_values or {}, snapshot(instance))
        lines.append("✏️ এডিট হয়েছে।")
        lines.append("")
        lines.extend(diff or ["(কোনো tracked field বদলায়নি)"])

    body = "\n".join(lines)

    transaction.on_commit(lambda: send_mail_async(subject, body))