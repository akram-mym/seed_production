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