from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse
from .models import ToothTreatment
from django.db.models import Sum
from django.db.models.functions import ExtractMonth
from django.core.paginator import Paginator
from reportlab.pdfgen import canvas
from django.utils import timezone
from .models import Clinic, Patient, Doctor, Appointment, Treatment, Invoice
from reportlab.pdfgen import canvas
import json
from django.http import JsonResponse
from django.db.models import Sum, Count
from django.contrib.auth.models import User
from .models import Notification
import qrcode
from io import BytesIO
from reportlab.lib.utils import ImageReader
from .models import (
    Clinic,
    Patient,
    Doctor,
    Appointment,
    Treatment,
    Invoice,
    Inventory,
    Notification,
    Prescription,
    Tooth,
    Expense,
    TreatmentPlan,
)

# ── Helper: get current clinic ────────────────────────────────
def get_clinic(request):
    return request.user.clinic




# ── Dashboard ─────────────────────────────────────────────────
@login_required
def dashboard(request):
    clinic = get_clinic(request)

    upcoming_appointments = clinic.appointments.filter(
    status='Scheduled'
).order_by('appointment_date')[:5]
    low_stock_count = clinic.inventory.filter(
    quantity__lte=10
).count()

    total_revenue = clinic.invoices.aggregate(
        Sum('amount')
    )['amount__sum'] or 0

    monthly_data = clinic.invoices.annotate(
        month=ExtractMonth('created_at')
    ).values('month').annotate(
        total=Sum('amount')
    ).order_by('month')

    monthly_revenue = [0] * 12

    for item in monthly_data:
        monthly_revenue[item['month'] - 1] = float(item['total'])

    today_appointments = clinic.appointments.filter(
        appointment_date__date=timezone.now().date()
    ).count()

    pending_invoices = clinic.invoices.filter(
        paid=False
    ).count()

    top_patients = clinic.invoices.values(
        'patient__full_name'
    ).annotate(
        total=Sum('amount')
    ).order_by('-total')[:5]
    
    top_doctors = clinic.doctors.annotate(
    total_patients=Count('appointment')
).order_by('-total_patients')[:5]

    context = {
        'clinic': clinic,
        'upcoming_appointments': upcoming_appointments,
        'notifications': clinic.notification_set.order_by('-id')[:10],
        'patients_count': clinic.patients.count(),
        'doctors_count': clinic.doctors.count(),
        'appointments_count': clinic.appointments.count(),
        'treatments_count': clinic.treatments.count(),
        'invoices_count': clinic.invoices.count(),

        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,

        'today_appointments': today_appointments,
        'pending_invoices': pending_invoices,

        'latest_patients': clinic.patients.order_by('-id')[:5],
        'latest_appointments': clinic.appointments.order_by('-id')[:5],
        'latest_invoices': clinic.invoices.order_by('-id')[:5],

        'top_patients': top_patients,
        'low_stock_count': low_stock_count,
        'top_doctors': top_doctors,
        
    }

    return render(request, 'dashboard.html', context)

# ── Patients ──────────────────────────────────────────────────
@login_required
def add_patient(request):
    clinic = get_clinic(request)
    

    if not clinic.can_add_patient:
        messages.error(request, f'Free plan limit reached ({clinic.max_patients} patients). Upgrade to Pro!')
        return redirect('patients_list')

    if request.method == 'POST':
        patient = Patient.objects.create(
    clinic=clinic,
    full_name=request.POST['full_name'],
    phone=request.POST['phone'],
    address=request.POST['address'],
    birth_date=request.POST['birth_date'],
    gender=request.POST['gender']
)
        for i in range(1, 33):
             Tooth.objects.create(
        patient=patient,
        tooth_number=i
    )
        
        Notification.objects.create(
    clinic=clinic,
    title=f"New Patient Added: {request.POST['full_name']}"
)
        messages.success(request, 'Patient added successfully!')
        return redirect('patients_list')

    return render(request, 'add_patient.html')

@login_required
def edit_patient(request, patient_id):
    clinic = get_clinic(request)

    patient = get_object_or_404(
        Patient,
        id=patient_id,
        clinic=clinic
    )

    if request.method == 'POST':

        patient.full_name = request.POST['full_name']
        patient.phone = request.POST['phone']
        patient.address = request.POST['address']
        patient.birth_date = request.POST['birth_date']
        patient.gender = request.POST['gender']

        patient.save()

        messages.success(
            request,
            'Patient updated successfully!'
        )

        return redirect('patients_list')

    return render(
        request,
        'edit_patient.html',
        {
            'patient': patient
        }
    )
    
    
@login_required
def delete_patient(request, patient_id):
    clinic = get_clinic(request)

    patient = get_object_or_404(
        Patient,
        id=patient_id,
        clinic=clinic
    )

    patient.delete()

    messages.success(
        request,
        'Patient deleted successfully!'
    )

    return redirect('patients_list')    

@login_required
def patients_list(request):
    clinic   = get_clinic(request)
    search   = request.GET.get('search', '')
    patients = clinic.patients.all()

    if search:
        patients = patients.filter(full_name__icontains=search)

    paginator  = Paginator(patients, 10)
    page_obj   = paginator.get_page(request.GET.get('page'))

    return render(request, 'patients_list.html', {'page_obj': page_obj})


@login_required
def patient_profile(request, patient_id):
    clinic = get_clinic(request)

    patient = get_object_or_404(
        Patient,
        id=patient_id,
        clinic=clinic
    )

    teeth = patient.teeth.all()
    
         
    context = {
    'patient': patient,
    'appointments': clinic.appointments.filter(patient=patient),
    'treatments': clinic.treatments.filter(patient=patient),
    'invoices': clinic.invoices.filter(patient=patient),
    'teeth': teeth,
    'plans': patient.plans.all(),
}

    return render(
        request,
        'patient_profile.html',
        context
    )
@login_required
def update_tooth(request, tooth_id):

    clinic = get_clinic(request)

    tooth = get_object_or_404(
        Tooth,
        id=tooth_id,
        patient__clinic=clinic
    )

    if request.method == 'POST':

        tooth.status = request.POST['status']
        tooth.notes = request.POST['notes']

        if request.POST['status'] != "Healthy":

            ToothTreatment.objects.create(
                tooth=tooth,
                treatment_type=request.POST['status'],
                notes=request.POST['notes']
            )

        tooth.save()

        messages.success(
            request,
            'Tooth updated successfully'
        )

        return redirect(
            'patient_profile',
            patient_id=tooth.patient.id
        )

    return render(
        request,
        'update_tooth.html',
        {
            'tooth': tooth,
            'status_options': [
                'Healthy', 'Filling', 'Root Canal', 'Extraction',
                'Crown', 'Cleaning', 'Whitening', 'Implant'
            ],
            'upper_teeth_range': range(1, 17),
            'lower_teeth_range': range(17, 33),
        }
    )

# ── Doctors ───────────────────────────────────────────────────
@login_required
def add_doctor(request):
    clinic = get_clinic(request)
    
    

    if request.method == 'POST':
        Doctor.objects.create(
            clinic=clinic,
            full_name=request.POST['full_name'],
            specialization=request.POST['specialization']
        )
        messages.success(request, 'Doctor added successfully!')
        return redirect('doctors_list')

    return render(request, 'add_doctor.html')


@login_required
def doctors_list(request):
    clinic  = get_clinic(request)
    doctors = clinic.doctors.all()
    return render(request, 'doctors_list.html', {'doctors': doctors})


@login_required
def edit_doctor(request, doctor_id):
    clinic = get_clinic(request)
    doctor = get_object_or_404(Doctor, id=doctor_id, clinic=clinic)

    if request.method == 'POST':
        doctor.full_name      = request.POST['full_name']
        doctor.specialization = request.POST['specialization']
        doctor.save()
        messages.success(request, 'Doctor updated!')
        return redirect('doctors_list')

    return render(request, 'edit_doctor.html', {'doctor': doctor})


@login_required
def delete_doctor(request, doctor_id):
    clinic = get_clinic(request)
    doctor = get_object_or_404(Doctor, id=doctor_id, clinic=clinic)
    doctor.delete()
    messages.success(request, 'Doctor deleted!')
    return redirect('doctors_list')


# ── Appointments ──────────────────────────────────────────────
@login_required
def add_appointment(request):
    clinic = get_clinic(request)

    if request.method == 'POST':
        Appointment.objects.create(
            clinic=clinic,
            patient=get_object_or_404(Patient, id=request.POST['patient'], clinic=clinic),
            doctor=get_object_or_404(Doctor,   id=request.POST['doctor'],  clinic=clinic),
            appointment_date=request.POST['appointment_date'],
            status='Scheduled'
        )
        Notification.objects.create(
    clinic=clinic,
    title=f"New Appointment Created"
)
        messages.success(request, 'Appointment scheduled!')
        return redirect('appointments_list')

    return render(request, 'add_appointment.html', {
        'patients': clinic.patients.all(),
        'doctors':  clinic.doctors.all(),
    })


@login_required
def appointments_list(request):

    clinic = get_clinic(request)

    appointments = clinic.appointments.all()

    events = []

    for appointment in appointments:

        events.append({
            'title': appointment.patient.full_name,
            'start': appointment.appointment_date.isoformat(),
        })

    return render(
        request,
        'appointments_list.html',
        {
            'appointments': appointments,
            'events': events
        }
    )


# ── Treatments ────────────────────────────────────────────────
@login_required
def add_treatment(request):
    clinic = get_clinic(request)

    if request.method == 'POST':
        patient = get_object_or_404(Patient, id=request.POST['patient'], clinic=clinic)
        doctor  = get_object_or_404(Doctor,  id=request.POST['doctor'],  clinic=clinic)

        treatment = Treatment.objects.create(
    clinic=clinic,
    patient=patient,
    doctor=doctor,
    diagnosis=request.POST['diagnosis'],
    treatment=request.POST['treatment'],
    cost=request.POST['cost'],
    visit_date=request.POST['visit_date'],
    xray=request.FILES.get('xray')
)
        Notification.objects.create(
    clinic=clinic,
    title=f"Invoice Created For {patient.full_name}"
)

        # Auto-create invoice
        Invoice.objects.create(
            clinic=clinic,
            patient=patient,
            treatment=treatment,
            amount=treatment.cost,
            paid=False
        )

        messages.success(request, 'Treatment added and invoice created!')
        return redirect('treatments_list')

    return render(request, 'add_treatment.html', {
        'patients': clinic.patients.all(),
        'doctors':  clinic.doctors.all(),
    })


@login_required
def treatments_list(request):
    clinic     = get_clinic(request)
    treatments = clinic.treatments.all()
    return render(request, 'treatments_list.html', {'treatments': treatments})


@login_required
def add_treatment_plan(request, patient_id):

    clinic = get_clinic(request)

    patient = get_object_or_404(
        Patient,
        id=patient_id,
        clinic=clinic
    )

    if request.method == 'POST':

        TreatmentPlan.objects.create(
            patient=patient,
            title=request.POST['title']
        )

        messages.success(
            request,
            'Treatment Plan Added'
        )

        return redirect(
            'patient_profile',
            patient_id=patient.id
        )

    return render(
        request,
        'add_treatment_plan.html',
        {
            'patient': patient
        }
    )

# ── Invoices ──────────────────────────────────────────────────
@login_required
def invoices_list(request):
    clinic  = get_clinic(request)
    search  = request.GET.get('search', '')
    invoices = clinic.invoices.all()

    if search:
        invoices = invoices.filter(patient__full_name__icontains=search)

    return render(request, 'invoices_list.html', {'invoices': invoices})


@login_required
def mark_invoice_paid(request, invoice_id):
    clinic  = get_clinic(request)
    invoice = get_object_or_404(Invoice, id=invoice_id, clinic=clinic)
    invoice.paid = True
    invoice.save()
    Notification.objects.create(
    clinic=clinic,
    title=f"Invoice #{invoice.id} Paid"
)
    return redirect('invoices_list')


@login_required

def invoice_pdf(request, invoice_id):
    clinic = get_clinic(request)
    invoice = get_object_or_404(
        Invoice,
        id=invoice_id,
        clinic=clinic
    )

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="invoice_{invoice.id}.pdf"'
    )

    p = canvas.Canvas(response)

    # Invoice Title
    p.setFont("Helvetica-Bold", 20)
    p.drawString(180, 800, f"{clinic.name} - Invoice")

    p.line(100, 790, 500, 790)

    # Invoice Data
    p.setFont("Helvetica", 14)

    p.drawString(100, 740, f'Invoice ID: {invoice.id}')
    p.drawString(100, 710, f'Patient: {invoice.patient.full_name}')
    p.drawString(100, 680, f'Amount: {invoice.amount} EGP')
    p.drawString(
        100,
        650,
        f'Paid: {"Yes" if invoice.paid else "No"}'
    )

    # QR Data
    qr_text = f"""
Invoice ID: {invoice.id}
Patient: {invoice.patient.full_name}
Amount: {invoice.amount} EGP
Paid: {invoice.paid}
"""

    qr = qrcode.make(qr_text)

    buffer = BytesIO()
    qr.save(buffer)
    buffer.seek(0)

    qr_image = ImageReader(buffer)

    # Draw QR on PDF
    p.drawImage(
        qr_image,
        350,
        560,
        width=120,
        height=120
    )

    p.drawString(
        340,
        540,
        "Scan QR Code"
    )

    p.showPage()
    p.save()

    return response

@login_required
def chatbot(request):
    return render(
        request,
        'chatbot.html'
    )

# ── Auth ──────────────────────────────────────────────────────
def login_view(request):
    error = ''
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            # Make sure user has a clinic
            if hasattr(user, 'clinic'):
                login(request, user)
                return redirect('dashboard')
            else:
                error = 'No clinic linked to this account.'
        else:
            error = 'Invalid username or password.'

    return render(request, 'login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def add_inventory(request):

    clinic = get_clinic(request)

    if request.method == 'POST':

        Inventory.objects.create(
            clinic=clinic,
            name=request.POST['name'],
            quantity=request.POST['quantity'],
            minimum_quantity=request.POST['minimum_quantity']
        )

        messages.success(
            request,
            'Item added successfully'
        )

        return redirect('inventory_list')

    return render(
        request,
        'add_inventory.html'
    )


@login_required
def inventory_list(request):

    clinic = get_clinic(request)

    items = clinic.inventory.all()

    low_stock = items.filter(
        quantity__lte=10
    )

    return render(
        request,
        'inventory_list.html',
        {
            'items': items,
            'low_stock': low_stock
        }
    )

@login_required
def chat_api(request):

    if request.method == 'POST':

        data = json.loads(request.body)

        message = data.get(
            'message',
            ''
        ).lower()

        clinic = get_clinic(request)

        if "patients" in message:

            reply = (
                f"Total Patients: "
                f"{clinic.patients.count()}"
            )

        elif "doctors" in message:

            reply = (
                f"Total Doctors: "
                f"{clinic.doctors.count()}"
            )

        elif "appointments" in message:

            reply = (
                f"Total Appointments: "
                f"{clinic.appointments.count()}"
            )

        elif "revenue" in message:

            revenue = clinic.invoices.aggregate(
                Sum('amount')
            )['amount__sum'] or 0

            reply = (
                f"Total Revenue: "
                f"{revenue} EGP"
            )

        elif "unpaid" in message:

            unpaid = clinic.invoices.filter(
                paid=False
            ).count()

            reply = (
                f"Unpaid Invoices: "
                f"{unpaid}"
            )

        else:

            reply = (
                "Try asking about:\n"
                "patients\n"
                "doctors\n"
                "appointments\n"
                "revenue\n"
                "unpaid invoices"
            )

        return JsonResponse({
            'reply': reply
        })

    return JsonResponse({
        'reply': 'Please send a POST request.'
    })
def register_view(request):

    if request.method == 'POST':

        clinic_name = request.POST['clinic_name']
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']

        if User.objects.filter(username=username).exists():

            messages.error(
                request,
                "Username already exists"
            )

            return redirect('register')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        Clinic.objects.create(
            owner=user,
            name=clinic_name
        )

        messages.success(
            request,
            "Clinic created successfully"
        )

        return redirect('login')

    return render(request, 'register.html')        


def landing_page(request):
    return render(request, 'landing.html')


@login_required
def upgrade_plan(request):
    clinic = request.user.clinic

    if request.method == 'POST':
        clinic.plan = 'pro'
        clinic.save()

        messages.success(
            request,
            'Your clinic has been upgraded to PRO!'
        )

        return redirect('dashboard')

    return render(request, 'upgrade_plan.html')


@user_passes_test(lambda user: user.is_staff or user.is_superuser, login_url='login')
def admin_dashboard(request):

    clinics_count = Clinic.objects.count()

    patients_count = Patient.objects.count()

    revenue = Invoice.objects.filter(
        paid=True
    ).aggregate(
        Sum('amount')
    )['amount__sum'] or 0

    context = {
        'clinics_count': clinics_count,
        'patients_count': patients_count,
        'revenue': revenue,
    }

    return render(
        request,
        'admin_dashboard.html',
        context
    )
    
@login_required
def add_prescription(request):

    clinic = get_clinic(request)

    if request.method == 'POST':

        patient = get_object_or_404(
            Patient,
            id=request.POST['patient'],
            clinic=clinic
        )
        doctor = get_object_or_404(
            Doctor,
            id=request.POST['doctor'],
            clinic=clinic
        )

        Prescription.objects.create(
            patient=patient,
            doctor=doctor,
            medicines=request.POST['medicines']
        )

        messages.success(
            request,
            'Prescription added successfully'
        )

        return redirect('patients_list')

    return render(
        request,
        'add_prescription.html',
        {
            'patients': clinic.patients.all(),
            'doctors': clinic.doctors.all(),
        }
    )    
    
@login_required
def add_expense(request):

    clinic = get_clinic(request)

    if request.method == 'POST':

        Expense.objects.create(
            clinic=clinic,
            title=request.POST['title'],
            amount=request.POST['amount'],
            expense_date=request.POST['expense_date']
        )

        Notification.objects.create(
            clinic=clinic,
            title=f"New Expense Added: {request.POST['title']}"
        )

        return redirect('expenses_list')

    return render(
        request,
        'add_expense.html'
    )    
    
@login_required
def expenses_list(request):

    clinic = get_clinic(request)

    expenses = clinic.expenses.all()

    return render(
        request,
        'expenses_list.html',
        {
            'expenses': expenses
        }
    )    
    
@login_required
def prescriptions_list(request, patient_id):

    clinic = get_clinic(request)

    patient = get_object_or_404(
        Patient,
        id=patient_id,
        clinic=clinic
    )

    prescriptions = Prescription.objects.filter(
        patient=patient
    ).order_by('-id')

    return render(
        request,
        'prescriptions_list.html',
        {
            'patient': patient,
            'prescriptions': prescriptions
        }
    )    
    
@login_required
def complete_plan(request, plan_id):

    clinic = get_clinic(request)

    plan = get_object_or_404(
        TreatmentPlan,
        id=plan_id,
        patient__clinic=clinic
    )

    plan.completed = True
    plan.save()

    messages.success(
        request,
        'Plan Completed Successfully'
    )

    return redirect(
        'patient_profile',
        patient_id=plan.patient.id
    )