# seed_growers/models.py

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import time

from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.utils import timezone

from account.models import Byear, Company, Employee_Info, Landlord


# ============================================================
# CONSTANTS
# ============================================================

ZERO = Decimal("0.00")
ONE_HUNDRED = Decimal("100")
LANDLORD_CATEGORY = 4

SEED_CATE = (
    ("SAF1", "SAF1"),
    ("SAF2", "SAF2"),
    ("SAF3", "SAF3"),
    ("SAF4", "SAF4"),
    ("SAF5", "SAF5"),
    ("SAF6", "SAF6"),
    ("SAF7", "SAF7"),
    ("SAF8", "SAF8"),
    ("SAF9", "SAF9"),
    ("Slender", "Slender"),
    ("Others", "Others"),
)


# ============================================================
# HELPERS
# ============================================================

def cg_bill_image_upload_to(instance, filename):
    """
    Store CG bill image using bill number as filename.
    Falls back to timestamp if bill_no not yet set.
    """
    extension = Path(filename).suffix.lower()
    
    # Handle case where bill_no doesn't exist yet (during upload before save)
    bill_no = getattr(instance, 'bill_no', None)
    if not bill_no:
        bill_no = f"temp_{int(time.time())}"
    
    return f"images/cg_payment_bill/{bill_no}{extension}"


def decimal_or_zero(value):
    """Convert None/empty values to Decimal('0.00')."""
    return value if value is not None else ZERO


def quantize_2(value):
    """Round Decimal values to 2 decimal places."""
    if value is None:
        return ZERO
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_not_zero(value):
    """Validate that value is greater than zero."""
    if value and value <= ZERO:
        raise ValueError("Value must be greater than zero.")


# ============================================================
# CG BILL
# ============================================================

class CgBill(models.Model):
    """
    CG payment/bill information.
    """

    bill_no = models.CharField(max_length=50, primary_key=True)
    sfdate = models.DateField()

    cc_ID = models.ForeignKey(
        Landlord,
        limit_choices_to={"catagory": LANDLORD_CATEGORY},
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE - prevents accidental data loss
        verbose_name="Landlord (Category 4)",
        related_name="cg_bills",
    )

    debt_bill = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )

    credit_bill = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )

    Descr = models.TextField(blank=True, default="")
    rtime = models.DateTimeField(default=timezone.now)

    entryperson = models.ForeignKey(
        Employee_Info,
        on_delete=models.SET_NULL,  # ✅ Changed - keep record even if employee deleted
        null=True,
        blank=True,
        related_name="entered_cg_bills",
    )

    byear = models.ForeignKey(
        Byear,
        on_delete=models.PROTECT,  # ✅ Changed - prevent deleting year with records
        null=True,
        blank=True,
        related_name="cg_bills",
    )

    image = models.ImageField(upload_to=cg_bill_image_upload_to, blank=True, null=True)
    sms_status = models.CharField(max_length=20, default="No", blank=True)

    com_id = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,  # ✅ Changed - prevent deleting company with records
        related_name="cg_bills",
    )

    class Meta:
        db_table = "cgbill"
        ordering = ("-rtime",)
        indexes = [
            models.Index(fields=["com_id", "byear"], name="cgbill_company_year_idx"),
            models.Index(fields=["cc_ID", "byear"], name="cgbill_landlord_year_idx"),
            models.Index(fields=["sfdate"], name="cgbill_date_idx"),
        ]

    def __str__(self):
        return self.bill_no

    def generate_bill_no(self):
        """Generate the next bill number for the same company/year."""
        timestamp = self.rtime.strftime("%Y%m%d%H%M%S")

        last_bill = (
            CgBill.objects
            .filter(com_id=self.com_id, byear=self.byear)
            .exclude(bill_no="")
            .order_by("-bill_no")
            .first()
        )

        last_count = 0
        if last_bill:
            try:
                last_count = int(last_bill.bill_no.rsplit("-", 1)[-1])
            except (ValueError, AttributeError, IndexError):
                last_count = 0

        return f"{self.com_id}-{self.byear}-{timestamp}-{last_count + 1:04d}"

    def save(self, *args, **kwargs):
        """Generate bill number automatically for new bills."""
        if not self.bill_no:
            self.bill_no = self.generate_bill_no()
        super().save(*args, **kwargs)

    @property
    def balance(self):
        """Calculate balance (debt - credit)."""
        return (self.debt_bill or ZERO) - (self.credit_bill or ZERO)


# ============================================================
# CG BANK
# ============================================================

class CGBank(models.Model):
    """Bank account information for CG landlords."""

    LLid = models.ForeignKey(
        Landlord,
        limit_choices_to={"catagory": LANDLORD_CATEGORY},
        on_delete=models.CASCADE,
        verbose_name="Landlord (Category 4)",
        related_name="cg_bank_accounts",  # ✅ Added missing related_name
    )

    BankName = models.CharField(max_length=100)
    Branch = models.CharField(max_length=100, blank=True, default="")
    RouterNo = models.CharField(max_length=50, blank=True, default="")
    AcTitle = models.CharField(max_length=100)
    AcNo = models.CharField(max_length=50)

    class Meta:
        db_table = "CGBank"
        verbose_name = "CG Bank"
        verbose_name_plural = "CG Banks"
        ordering = ("BankName", "AcTitle")
        unique_together = [["LLid", "AcNo"]]  # ✅ Added - prevent duplicate accounts

    def __str__(self):
        return f"{self.LLid} - {self.BankName} ({self.AcNo})"


# ============================================================
# SEED PRODUCTION INFO
# ============================================================

class SeedProductionInfo(models.Model):
    """
    Seed production information.
    quantity, non_seed and total_price are calculated automatically.
    """

    person = models.ForeignKey(
        Landlord,
        limit_choices_to={"catagory": LANDLORD_CATEGORY},
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        verbose_name="Landlord (Category 4)",
        related_name="seed_productions",
    )

    land_acreage = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO)],
        verbose_name="Land Area (Acre)",
    )

    seed_type = models.CharField(
        max_length=100,
        choices=SEED_CATE,
        null=True,
        blank=True,
        verbose_name="Seed Category",
    )

    row_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO)],
        verbose_name="Gross Seed (KG)",
    )

    grad_loss = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO), MaxValueValidator(ONE_HUNDRED)],
        verbose_name="Germination Loss (%)",
        help_text="Enter percentage from 0 to 100.",
    )

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        editable=False,
        verbose_name="Usable Seed (KG)",
    )

    non_seed = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        editable=False,
        verbose_name="Non-Seed (KG)",
    )

    seed_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO)],
        verbose_name="Seed Rate (Tk/KG)",
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        editable=False,
        verbose_name="Total Price (Tk)",
    )

    byear = models.ForeignKey(
        Byear,
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        null=True,
        blank=True,
        verbose_name="Business Year",
        related_name="seed_productions",
    )

    com_id = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        null=True,
        blank=True,
        verbose_name="Company",
        related_name="seed_productions",
    )

    created_by = models.ForeignKey(
        Employee_Info,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_seed_productions",
    )

    remarks = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "seed_production"
        verbose_name = "Seed Production"
        verbose_name_plural = "Seed Productions"
        ordering = ("-created_at",)

        indexes = [
            models.Index(fields=["person", "byear"], name="seedprod_person_year_idx"),
            models.Index(fields=["com_id", "byear"], name="seedprod_company_year_idx"),
            models.Index(fields=["seed_type"], name="seedprod_seed_type_idx"),
            models.Index(fields=["-created_at"], name="seedprod_created_idx"),
        ]

    def __str__(self):
        person_name = getattr(self.person, "LName", None) or str(self.person)
        return f"{person_name} - {self.seed_type or 'No Type'}"

    def calculate_totals(self):
        """Calculate usable seed, non-seed and total price."""
        row_quantity = decimal_or_zero(self.row_quantity)
        grad_loss = decimal_or_zero(self.grad_loss)
        seed_rate = decimal_or_zero(self.seed_rate)

        # Keep values within valid business limits
        row_quantity = max(row_quantity, ZERO)
        grad_loss = min(max(grad_loss, ZERO), ONE_HUNDRED)
        seed_rate = max(seed_rate, ZERO)

        usable_percentage = ONE_HUNDRED - grad_loss
        quantity = (row_quantity * usable_percentage) / ONE_HUNDRED
        non_seed = row_quantity - quantity
        total_price = quantity * seed_rate

        self.quantity = quantize_2(quantity)
        self.non_seed = quantize_2(non_seed)
        self.total_price = quantize_2(total_price)

    def save(self, *args, **kwargs):
        """Calculate derived values before saving."""
        self.calculate_totals()
        super().save(*args, **kwargs)

    @property
    def germination_rate(self):
        """Return usable seed percentage."""
        row_quantity = decimal_or_zero(self.row_quantity)
        if row_quantity <= ZERO:
            return ZERO
        quantity = decimal_or_zero(self.quantity)
        return quantize_2((quantity / row_quantity) * ONE_HUNDRED)

    @property
    def loss_percentage(self):
        """Return non-seed/loss percentage."""
        row_quantity = decimal_or_zero(self.row_quantity)
        if row_quantity <= ZERO:
            return ZERO
        non_seed = decimal_or_zero(self.non_seed)
        return quantize_2((non_seed / row_quantity) * ONE_HUNDRED)


# ============================================================
# SEED SEND TO SPPC
# ============================================================

class SeedSendToSPPC(models.Model):
    """Record of seed sent to SPPC."""

    cg_id = models.ForeignKey(
        Landlord,
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        null=True,
        blank=True,
        related_name="seed_sppc_shipments",
    )

    block = models.CharField(max_length=255, blank=True, default="")
    voucher_no = models.CharField(max_length=255, blank=True, default="")
    picture_file = models.ImageField(upload_to="seed_send_to_sppc/", blank=True, null=True)
    send_date = models.DateField(null=True, blank=True)

    variety_name = models.CharField(max_length=255, blank=True, default="")

    seed_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO)],
    )

    seed_moisture = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        default=ZERO,  # ✅ Added default
        validators=[MinValueValidator(ZERO), MaxValueValidator(ONE_HUNDRED)],
    )

    truck_no = models.CharField(max_length=100, blank=True, default="")
    driver_mobile = models.CharField(max_length=20, blank=True, default="")
    receiver_company = models.CharField(max_length=255, blank=True, default="")
    destination = models.CharField(max_length=255, blank=True, default="")
    note = models.TextField(blank=True, default="")

    com_id = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        null=True,
        blank=True,
        related_name="seed_sppc_shipments",
    )

    byear = models.ForeignKey(
        Byear,
        on_delete=models.PROTECT,  # ✅ Changed from CASCADE
        null=True,
        blank=True,
        related_name="seed_sppc_shipments",
    )

    entryperson = models.ForeignKey(
        Employee_Info,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="seed_sppc_entries",
    )

    combined_code = models.CharField(
        max_length=50,
        blank=True,
        default="",
        db_index=True,
    )

    class Meta:
        db_table = "seed_send_to_sppc"
        verbose_name = "Seed Send to SPPC"
        verbose_name_plural = "Seeds Sent to SPPC"
        ordering = ("-send_date", "-id")

        indexes = [
            models.Index(fields=["com_id", "byear"], name="sppc_company_year_idx"),
            models.Index(fields=["send_date"], name="sppc_send_date_idx"),
            models.Index(fields=["voucher_no"], name="sppc_voucher_idx"),
            models.Index(fields=["cg_id"], name="sppc_cg_idx"),  # ✅ Added
        ]

    def __str__(self):
        return f"{self.voucher_no or 'No Voucher'} - {self.variety_name or 'No Variety'}"

    def build_combined_code(self):
        """Build company + voucher identifier."""
        if not self.com_id or not self.voucher_no:
            return ""
        company_code = getattr(self.com_id, "com_id", self.com_id)
        return f"{company_code}_{self.voucher_no}"

    def save(self, *args, **kwargs):
        """Generate combined_code automatically."""
        self.combined_code = self.build_combined_code()
        super().save(*args, **kwargs)