from django.contrib import admin

from .models import BorrowRecord, Equipment

# Note: use the LabLend pages (not the admin site) to borrow and return items,
# because those pages also update the equipment status automatically.


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'serial_number', 'status')
    list_filter = ('status', 'category')
    search_fields = ('name', 'serial_number')


@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = ('borrower_name', 'student_id', 'equipment', 'date_borrowed', 'due_date', 'returned')
    list_filter = ('returned',)
    search_fields = ('borrower_name', 'student_id')

    def has_delete_permission(self, request, obj=None):
        # Borrowing records are permanent: they cannot be deleted, even in the admin.
        return False
