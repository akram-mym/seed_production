# seed_growers/signals.py
from django.db import transaction
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import CgBill
from .services import snapshot, build_diff, send_mail_async


@receiver(pre_save, sender=CgBill)
def cache_old_cgbill(sender, instance, **kwargs):
    instance._old_values = None
    if not instance.bill_no:
        return
    try:
        instance._old_values = snapshot(sender.objects.get(pk=instance.bill_no))
    except sender.DoesNotExist:
        pass


@receiver(post_save, sender=CgBill)
def notify_cgbill_change(sender, instance, created, raw=False, **kwargs):
    if raw or getattr(instance, "_skip_notification", False):
        return

    action  = "CREATED" if created else "UPDATED"
    subject = f"[CgBill] {action} – {instance.bill_no}"

    # ✅ সব লাইন CgBill-এর আসল field — কোনো .name নেই
    lines = [
        f"Action     : {action}",
        f"Bill No    : {instance.bill_no}",
        f"Sf Date    : {instance.sfdate}",
        f"Company    : {instance.com_id_id}",
        f"Landlord   : {instance.cc_ID_id}",
        f"Debt       : {instance.debt_bill}",
        f"Credit     : {instance.credit_bill}",
        f"Balance    : {instance.balance}",
        f"Descr      : {(instance.Descr or '')[:80] or '(খালি)'}",
        f"SMS status : {instance.sms_status}",
        f"Saved at   : {timezone.now():%Y-%m-%d %H:%M:%S}",
        "",
    ]

    if created:
        lines.append("🆕 নতুন CG Bill insert হয়েছে।")
    else:
        diff = build_diff(instance._old_values or {}, snapshot(instance))
        lines.append("✏️ CG Bill এডিট হয়েছে।")
        lines.append("")
        lines.extend(diff or ["(কোনো tracked field বদলায়নি)"])

    body = "\n".join(lines)
    transaction.on_commit(lambda: send_mail_async(subject, body))


# ═══════════════════════════════════════════════════════════════════
# আরও model যোগ করতে চাইলে নিচে একই প্যাটার্ন কপি করুন
# ═══════════════════════════════════════════════════════════════════
# @receiver(pre_save, sender=SeedGrowerPayment)
# def cache_old_payment(sender, instance, **kwargs):
#     ...
#
# @receiver(post_save, sender=SeedGrowerPayment)
# def notify_payment_change(sender, instance, created, raw=False, **kwargs):
#     ...