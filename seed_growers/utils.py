import os
from django.conf import settings
from django.db import connection
from datetime import datetime

from requests import request


def backup_table(Model):
    """
    Backup a Django model's database table into a .sql file.
    """

    table_name = Model._meta.db_table
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_dir = os.path.join(settings.BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)

    backup_file = os.path.join(backup_dir, f"{table_name}_{timestamp}.sql")

    with connection.cursor() as cursor:
        # Dump table structure and data
        cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table_name}';")
        create_stmt = cursor.fetchone()[0]

        # Write create table command
        with open(backup_file, "w", encoding="utf-8") as f:
            f.write(f"-- Backup of table: {table_name}\n")
            f.write(f"-- Created: {timestamp}\n\n")
            f.write(create_stmt + ";\n\n")

            # Dump table contents
            cursor.execute(f"SELECT * FROM {table_name}")
            rows = cursor.fetchall()
            columns = [col[0] for col in cursor.description]

            for row in rows:
                values = []
                for value in row:
                    if value is None:
                        values.append("NULL")
                    else:
                        values.append(f"'{value}'")
                values_joined = ", ".join(values)

                f.write(
                    f"INSERT INTO {table_name} ({', '.join(columns)}) "
                    f"VALUES ({values_joined});\n"
                )

    return backup_file


from django.db import connection


def reset_auto_increment(table_name, Model):
    """
    Reset the primary key auto-increment counter for a Django model's table.
    Works for SQLite, MySQL, PostgreSQL.
    """

    vendor = connection.vendor   # 'sqlite', 'mysql', 'postgresql'

    with connection.cursor() as cursor:

        if vendor == "sqlite":
            # SQLITE stores auto-increment in sqlite_sequence
            cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table_name}';")

        elif vendor == "mysql":
            # MySQL auto increment reset
            cursor.execute(f"ALTER TABLE {table_name} AUTO_INCREMENT = 1;")

        elif vendor == "postgresql":
            # PostgreSQL uses sequences
            pk_field = Model._meta.pk.name
            sequence_name = f"{table_name}_{pk_field}_seq"

            cursor.execute(f"SELECT setval('{sequence_name}', 1, false);")

        else:
            raise NotImplementedError(f"Auto-increment reset not implemented for DB: {vendor}")

def get_user_profile(request):
    """ Get the user profile from the request. Assumes a OneToOne relationship with User. """
    return request.user.profile 

def apply_date_filter(queryset, from_date, to_date):
    if from_date:
        queryset = queryset.filter(bill_date__gte=from_date)

    if to_date:
        queryset = queryset.filter(bill_date__lte=to_date)

    return queryset

def apply_date_filter_sppc(queryset, from_date, to_date):
    if from_date:
        queryset = queryset.filter(send_date__gte=from_date)

    if to_date:
        queryset = queryset.filter(send_date__lte=to_date)

    return queryset



# seed_growers/utils.py
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone


def send_cgbill_notification(action, instance, user=None):
    """
    Send email notification when a CgBill is inserted or edited today.

    Args:
        action (str): 'inserted' or 'edited'
        instance (CgBill): The CgBill model instance
        user (str|None): Username who performed the action
    """
    now = timezone.localtime(timezone.now())
    today_str = now.strftime('%d-%b-%Y %I:%M:%S %p')

    subject = f"[CgBill {action.upper()}] Bill No: {instance.bill_no} - {now.strftime('%d-%b-%Y')}"

    landlord_name = str(instance.cc_ID) if instance.cc_ID else "N/A"
    company_name = str(instance.com_id) if instance.com_id else "N/A"
    year = str(instance.byear) if instance.byear else "N/A"
    entry_person = str(instance.entryperson) if instance.entryperson else "N/A"

    message = f"""
    ══════════════════════════════════════════════════
    CG BILL DATA CHANGE NOTIFICATION
    ══════════════════════════════════════════════════

    Action         : {action.upper()}
    Date & Time    : {today_str}

    ─── BILL INFORMATION ──────────────────────────────
    Bill No        : {instance.bill_no}
    Bill Date      : {instance.sfdate}
    Landlord       : {landlord_name}
    Company        : {company_name}
    Business Year  : {year}
    Entry Person   : {entry_person}

    ─── AMOUNTS ──────────────────────────────────────
    Debt Bill      : {instance.debt_bill}
    Credit Bill    : {instance.credit_bill}

    ─── OTHER ─────────────────────────────────────────
    SMS Status     : {instance.sms_status}
    Description    : {instance.Descr[:200] if instance.Descr else '(none)'}
    Image Attached : {'Yes' if instance.image else 'No'}

    ─── AUDIT ─────────────────────────────────────────
    Triggered By   : {user if user else 'System / Unknown'}
    Record Time    : {instance.rtime}

    ══════════════════════════════════════════════════
    This is an automated notification. Do not reply.
    ══════════════════════════════════════════════════
    """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[settings.NOTIFICATION_EMAIL],
        fail_silently=False,
    )