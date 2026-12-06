from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .decorators import custodian_required
from .forms import BorrowRecordForm, EquipmentForm
from .models import BorrowRecord, Equipment


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@require_POST
def logout_view(request):
    """Log the custodian out. Uses POST (with a CSRF token) for safety."""
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@custodian_required
def dashboard(request):
    today = timezone.localdate()
    context = {
        'total_equipment': Equipment.objects.count(),
        'available_equipment': Equipment.objects.filter(status=Equipment.AVAILABLE).count(),
        'borrowed_equipment': Equipment.objects.filter(status=Equipment.BORROWED).count(),
        # Overdue = not returned and the due date has already passed.
        'overdue_equipment': BorrowRecord.objects.filter(returned=False, due_date__lt=today).count(),
        'recent_records': BorrowRecord.objects.select_related('equipment')[:5],
    }
    return render(request, 'dashboard.html', context)


# ---------------------------------------------------------------------------
# Equipment CRUD
# ---------------------------------------------------------------------------

@custodian_required
def equipment_list(request):
    equipment_items = Equipment.objects.all()
    return render(request, 'equipment/equipment_list.html', {'equipment_items': equipment_items})


@custodian_required
def equipment_add(request):
    if request.method == 'POST':
        form = EquipmentForm(request.POST)
        if form.is_valid():
            equipment = form.save()
            messages.success(request, f'Equipment "{equipment.name}" was added successfully.')
            return redirect('equipment_list')
    else:
        form = EquipmentForm()

    context = {'form': form, 'page_title': 'Add Equipment'}
    return render(request, 'equipment/equipment_form.html', context)


@custodian_required
def equipment_edit(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)

    if request.method == 'POST':
        form = EquipmentForm(request.POST, instance=equipment)
        if form.is_valid():
            form.save()
            messages.success(request, f'Equipment "{equipment.name}" was updated successfully.')
            return redirect('equipment_list')
    else:
        form = EquipmentForm(instance=equipment)

    context = {'form': form, 'page_title': 'Edit Equipment', 'equipment': equipment}
    return render(request, 'equipment/equipment_form.html', context)


@custodian_required
def equipment_delete(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)

    # Do not delete an item that a student still has.
    if equipment.has_active_borrow():
        messages.error(
            request,
            f'"{equipment.name}" is currently borrowed. Mark it as returned before deleting it.',
        )
        return redirect('equipment_list')

    if request.method == 'POST':
        name = equipment.name
        equipment.delete()
        messages.success(request, f'Equipment "{name}" was deleted.')
        return redirect('equipment_list')

    context = {
        'equipment': equipment,
        'record_count': equipment.borrow_records.count(),
    }
    return render(request, 'equipment/equipment_confirm_delete.html', context)


# ---------------------------------------------------------------------------
# Borrowing Records CRUD
# ---------------------------------------------------------------------------

@custodian_required
def borrow_list(request):
    records = BorrowRecord.objects.select_related('equipment')
    return render(request, 'borrowing/borrow_list.html', {'records': records})


@custodian_required
def borrow_add(request):
    if request.method == 'POST':
        form = BorrowRecordForm(request.POST)
        if form.is_valid():
            record = form.save()
            # Rule: borrowing an item automatically marks it as Borrowed.
            record.equipment.status = Equipment.BORROWED
            record.equipment.save()
            messages.success(
                request,
                f'"{record.equipment.name}" was lent to {record.borrower_name}.',
            )
            return redirect('borrow_list')
    else:
        form = BorrowRecordForm()

    context = {'form': form, 'page_title': 'Add Borrowing Record'}
    return render(request, 'borrowing/borrow_form.html', context)


@custodian_required
def borrow_edit(request, pk):
    record = get_object_or_404(BorrowRecord, pk=pk)
    old_equipment = record.equipment

    if request.method == 'POST':
        form = BorrowRecordForm(request.POST, instance=record)
        if form.is_valid():
            record = form.save()

            # If an active record was switched to a different item,
            # the old item becomes Available and the new item becomes Borrowed.
            if not record.returned and record.equipment != old_equipment:
                old_equipment.status = Equipment.AVAILABLE
                old_equipment.save()
                record.equipment.status = Equipment.BORROWED
                record.equipment.save()

            messages.success(request, 'Borrowing record was updated successfully.')
            return redirect('borrow_list')
    else:
        form = BorrowRecordForm(instance=record)

    context = {'form': form, 'page_title': 'Edit Borrowing Record', 'record': record}
    return render(request, 'borrowing/borrow_form.html', context)


@custodian_required
def borrow_delete(request, pk):
    record = get_object_or_404(BorrowRecord, pk=pk)

    if request.method == 'POST':
        # If the item was still out, deleting its record makes it available again.
        if not record.returned:
            record.equipment.status = Equipment.AVAILABLE
            record.equipment.save()
        record.delete()
        messages.success(request, 'Borrowing record was deleted.')
        return redirect('borrow_list')

    return render(request, 'borrowing/borrow_confirm_delete.html', {'record': record})


@custodian_required
@require_POST
def borrow_return(request, pk):
    record = get_object_or_404(BorrowRecord, pk=pk)

    if record.returned:
        messages.info(request, 'This record is already marked as returned.')
    else:
        # Rule: returning an item updates the record AND makes the equipment Available.
        record.returned = True
        record.save()
        record.equipment.status = Equipment.AVAILABLE
        record.equipment.save()
        messages.success(
            request,
            f'"{record.equipment.name}" was returned by {record.borrower_name}.',
        )

    return redirect('borrow_list')


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------

@require_GET
def api_equipment(request):
    """
    GET /api/equipment/                 -> all equipment
    GET /api/equipment/?status=available -> only equipment with that status
    Allowed status values: available, borrowed, under_repair
    """
    # An API should answer with JSON, so instead of redirecting to the login
    # page we return JSON errors:
    #   401 = not logged in, 403 = logged in but not the custodian (not staff).
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required. Please log in first.'}, status=401)
    if not request.user.is_staff:
        return JsonResponse({'error': 'Access denied. Only the laboratory custodian can use this API.'}, status=403)

    equipment_items = Equipment.objects.all()

    status = request.GET.get('status', '').strip().lower().replace(' ', '_')
    if status:
        valid_statuses = [value for value, label in Equipment.STATUS_CHOICES]
        if status not in valid_statuses:
            return JsonResponse(
                {'error': 'Invalid status. Use one of: ' + ', '.join(valid_statuses) + '.'},
                status=400,
            )
        equipment_items = equipment_items.filter(status=status)

    data = []
    for item in equipment_items:
        data.append({
            'id': item.id,
            'name': item.name,
            'category': item.category,
            'serial_number': item.serial_number,
            'status': item.get_status_display(),
        })

    return JsonResponse({'equipment': data})
