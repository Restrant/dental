
from django.contrib import admin
from .models import Clinic, Patient, Doctor, Appointment, Treatment, Invoice

@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'plan', 'is_active', 'created_at')
    list_filter = ('plan', 'is_active')


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'gender', 'clinic')
    search_fields = ('full_name', 'phone')


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'specialization', 'clinic')
    search_fields = ('full_name',)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'appointment_date', 'status', 'clinic')
    list_filter = ('status', 'doctor')


@admin.register(Treatment)
class TreatmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'cost', 'visit_date', 'clinic')
    search_fields = ('patient__full_name',)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'amount', 'paid', 'clinic')
    list_filter = ('paid',)