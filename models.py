from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# ── Clinic (Tenant) ──────────────────────────────────────────
class Clinic(models.Model):

    owner = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='clinic'
    )

    name        = models.CharField(max_length=150)
    phone       = models.CharField(max_length=20, blank=True)
    address     = models.TextField(blank=True)
    logo        = models.ImageField(upload_to='logos/', blank=True, null=True)

    PLAN_FREE = 'free'
    PLAN_PRO  = 'pro'
    PLAN_CHOICES = [
        (PLAN_FREE, 'Free'),
        (PLAN_PRO,  'Pro'),
    ]

    plan = models.CharField(
        max_length=10,
        choices=PLAN_CHOICES,
        default=PLAN_FREE
    )

    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    # ── Plan limits ──
    @property
    def max_patients(self):
        return 50 if self.plan == self.PLAN_FREE else 99999

    @property
    def patients_count(self):
        return self.patients.count()

    @property
    def can_add_patient(self):
        return self.patients_count < self.max_patients


# ── Patient ──────────────────────────────────────────────────
class Patient(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='patients'
    )

    full_name  = models.CharField(max_length=100)
    phone      = models.CharField(max_length=20)
    address    = models.TextField()
    birth_date = models.DateField()
    gender     = models.CharField(max_length=10)

    def __str__(self):
        return self.full_name
    
    email = models.EmailField(blank=True)


# ── Doctor ───────────────────────────────────────────────────
class Doctor(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='doctors'
    )

    full_name      = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)

    def __str__(self):
        return self.full_name


# ── Appointment ──────────────────────────────────────────────
class Appointment(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='appointments'
    )

    patient  = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor   = models.ForeignKey(Doctor,  on_delete=models.CASCADE)

    appointment_date = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=[
            ('Scheduled', 'Scheduled'),
            ('Completed', 'Completed'),
            ('Cancelled', 'Cancelled'),
        ],
        default='Scheduled'
    )
    reminder_sent = models.BooleanField(
    default=False
)

    def __str__(self):
        return f"{self.patient} - {self.appointment_date}"


# ── Treatment ─────────────────────────────────────────────────
class Treatment(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='treatments'
    )

    patient    = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor     = models.ForeignKey(Doctor,  on_delete=models.CASCADE)
    diagnosis  = models.TextField()
    treatment  = models.TextField()
    cost       = models.DecimalField(max_digits=10, decimal_places=2)
    visit_date = models.DateField()
    
    xray = models.ImageField(
    upload_to='xrays/',
    blank=True,
    null=True
)

    def __str__(self):
        return f"{self.patient} - {self.visit_date}"


# ── Invoice ───────────────────────────────────────────────────
class Invoice(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='invoices'
    )

    patient   = models.ForeignKey(Patient,   on_delete=models.CASCADE)
    treatment = models.ForeignKey(Treatment, on_delete=models.CASCADE)

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid   = models.BooleanField(default=False)

    created_at = models.DateTimeField(default=timezone.now)


    def __str__(self):
        return f"Invoice #{self.id}"
    

class Inventory(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='inventory'
    )

    name = models.CharField(max_length=100)

    quantity = models.IntegerField(
        default=0
    )

    minimum_quantity = models.IntegerField(
        default=10
    )

    created_at = models.DateTimeField(
        default=timezone.now
    )

    def __str__(self):
        return self.name    
    
    
class Subscription(models.Model):

    clinic = models.OneToOneField(
        Clinic,
        on_delete=models.CASCADE,
        related_name='subscription'
    )

    plan = models.CharField(
        max_length=20,
        default='free'
    )

    start_date = models.DateField(auto_now_add=True)

    end_date = models.DateField(
        null=True,
        blank=True
    )

    active = models.BooleanField(
        default=True
    )

    def __str__(self):
        return self.clinic.name  
    
    
class Prescription(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)

    medicines = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Prescription - {self.patient.full_name}" 
    
    
    
class Notification(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE
    )

    title = models.CharField(max_length=200)

    created_at = models.DateTimeField(auto_now_add=True)

    is_read = models.BooleanField(default=False)

    def __str__(self):
        return self.title         
    
class Tooth(models.Model):

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='teeth'
    )

    tooth_number = models.IntegerField()

    status = models.CharField(
        max_length=20,
        default='Healthy'
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    def __str__(self):
        return f"Tooth {self.tooth_number}"
    
    
class ToothTreatment(models.Model):

    tooth = models.ForeignKey(
        Tooth,
        on_delete=models.CASCADE,
        related_name='history'
    )

    treatment_type = models.CharField(
        max_length=100
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.treatment_type    
    
    
class Expense(models.Model):

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='expenses'
    )

    title = models.CharField(
        max_length=100
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    expense_date = models.DateField()

    def __str__(self):
        return self.title    
    
class TreatmentPlan(models.Model):

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='plans'
    )

    title = models.CharField(
        max_length=200
    )

    completed = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title