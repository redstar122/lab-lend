from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class Equipment(models.Model):
    """A piece of laboratory equipment that students can borrow."""

    AVAILABLE = 'available'
    BORROWED = 'borrowed'
    UNDER_REPAIR = 'under_repair'

    STATUS_CHOICES = [
        (AVAILABLE, 'Available'),
        (BORROWED, 'Borrowed'),
        (UNDER_REPAIR, 'Under Repair'),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50)
    serial_number = models.CharField(
        'Serial/Tag Number',
        max_length=50,
        unique=True,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=AVAILABLE)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'equipment'

    def __str__(self):
        return f'{self.name} ({self.serial_number})'

    def has_active_borrow(self):
        """True if this item has a borrowing record that is not yet returned."""
        return self.borrow_records.filter(returned=False).exists()

    def status_badge_class(self):
        """Bootstrap badge color used to display the status."""
        badge_classes = {
            self.AVAILABLE: 'text-bg-success',
            self.BORROWED: 'text-bg-warning',
            self.UNDER_REPAIR: 'text-bg-secondary',
        }
        return badge_classes.get(self.status, 'text-bg-light')


class BorrowRecord(models.Model):
    """One borrowing transaction: who borrowed which equipment, and when."""

    # One Equipment item can have many BorrowRecord entries over time.
    # PROTECT: equipment that has borrowing records cannot be deleted,
    # so the borrowing history is never lost.
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT,
        related_name='borrow_records',
    )
    borrower_name = models.CharField("Borrower's Full Name", max_length=100)
    student_id = models.CharField(
        'Student ID',
        max_length=20,
        validators=[
            RegexValidator(
                r'^[A-Za-z0-9-]+$',
                'Student ID may only contain letters, numbers, and dashes.',
            )
        ],
    )
    date_borrowed = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    returned = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date_borrowed', '-id']

    def __str__(self):
        return f'{self.borrower_name} - {self.equipment.name}'

    @property
    def is_overdue(self):
        """Overdue = not yet returned AND the due date has already passed."""
        return not self.returned and self.due_date < timezone.localdate()

    @property
    def return_status(self):
        """Text shown in the Return Status column: Returned, Overdue, or Borrowed."""
        if self.returned:
            return 'Returned'
        if self.is_overdue:
            return 'Overdue'
        return 'Borrowed'

    def return_status_badge_class(self):
        badge_classes = {
            'Returned': 'text-bg-success',
            'Overdue': 'text-bg-danger',
            'Borrowed': 'text-bg-warning',
        }
        return badge_classes[self.return_status]
