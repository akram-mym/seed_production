from django.db import models

# Create your models here.
from django.db import models

class Seedbed(models.Model):
    cc_name = models.CharField(max_length=255)              # Assuming text
    hybrid_variety = models.CharField(max_length=255)       # Assuming text
    land = models.CharField(max_length=255, blank=True, null=True)
    parent = models.CharField(max_length=255, blank=True, null=True)
    soaking_date = models.DateField(blank=True, null=True)
    incubation_date = models.DateField(blank=True, null=True)
    setting_date = models.DateField(blank=True, null=True)
    dry_seed_kg = models.FloatField(blank=True, null=True)
    wet_seed_kg = models.FloatField(blank=True, null=True)
    per_dimal_seed_kg = models.FloatField(blank=True, null=True)
    seed_area = models.FloatField(blank=True, null=True)
    dy = models.CharField(max_length=255, blank=True, null=True)
    com_id = models.CharField(max_length=20)  # Assuming Charfield

    class Meta:
        db_table = 'seedbedcg'
        verbose_name = 'Seedbed'
        verbose_name_plural = 'Seedbeds'

    def __str__(self):
        return f"{self.cc_name} - {self.hybrid_variety}"
