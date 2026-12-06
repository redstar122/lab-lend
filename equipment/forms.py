from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.utils import timezone

from .models import BorrowRecord, Equipment


class CustodianLoginForm(AuthenticationForm):
    """Django's normal login form, but only custodian (staff) accounts may log in."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)  # keeps Django's "inactive account" check
        if not user.is_staff:
            raise forms.ValidationError(
                'This account is not authorized. Only the laboratory custodian can log in to LabLend.',
                code='not_custodian',
            )


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['name', 'category', 'serial_number', 'status']
        labels = {
            'name': 'Equipment Name',
        }
        help_texts = {
            'status': 'The "Borrowed" status is set automatically when a borrowing record is added.',
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Epson Projector'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Electronics'}),
            'serial_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. PRJ-001'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_status(self):
        status = self.cleaned_data['status']
        currently_borrowed = self.instance.pk is not None and self.instance.has_active_borrow()

        # Keep the equipment status in sync with the borrowing records.
        if currently_borrowed and status != Equipment.BORROWED:
            raise forms.ValidationError(
                'This equipment is currently borrowed. Mark its borrowing record as returned first.'
            )
        if not currently_borrowed and status == Equipment.BORROWED:
            raise forms.ValidationError(
                'You cannot set "Borrowed" manually. Add a borrowing record instead.'
            )
        return status


class BorrowRecordForm(forms.ModelForm):
    class Meta:
        model = BorrowRecord
        fields = ['borrower_name', 'student_id', 'equipment', 'date_borrowed', 'due_date']
        widgets = {
            'borrower_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Juan Dela Cruz'}),
            'student_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2023-00123'}),
            'equipment': forms.Select(attrs={'class': 'form-select'}),
            'date_borrowed': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Only list equipment that can be borrowed right now.
        # When editing, also keep the equipment already saved on this record.
        allowed = Q(status=Equipment.AVAILABLE)
        if self.instance.pk:
            allowed |= Q(pk=self.instance.equipment_id)
        self.fields['equipment'].queryset = Equipment.objects.filter(allowed)
        self.fields['equipment'].empty_label = '-- Select available equipment --'

    def clean(self):
        cleaned_data = super().clean()
        equipment = cleaned_data.get('equipment')
        date_borrowed = cleaned_data.get('date_borrowed')
        due_date = cleaned_data.get('due_date')

        # Date rules
        if date_borrowed and date_borrowed > timezone.localdate():
            self.add_error('date_borrowed', 'The borrowing date cannot be in the future.')
        if date_borrowed and due_date and due_date < date_borrowed:
            self.add_error('due_date', 'The due date cannot be earlier than the borrowing date.')

        # Availability rules only matter for records that are still active (not returned).
        if equipment and not self.instance.returned:
            if equipment.status == Equipment.UNDER_REPAIR:
                self.add_error('equipment', 'This equipment is under repair and cannot be borrowed.')
            else:
                other_active_records = BorrowRecord.objects.filter(
                    equipment=equipment, returned=False
                ).exclude(pk=self.instance.pk)
                if other_active_records.exists():
                    self.add_error('equipment', 'This equipment is already borrowed and has not been returned yet.')

        return cleaned_data
