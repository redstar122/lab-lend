"""
Automated tests for LabLend.
Run them with:  python manage.py test
"""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BorrowRecord, Equipment


class LabLendTestCase(TestCase):
    def setUp(self):
        # The custodian is a staff account.
        self.user = User.objects.create_user(username='custodian', password='test-pass-123', is_staff=True)
        self.client.login(username='custodian', password='test-pass-123')
        self.today = timezone.localdate()
        self.projector = Equipment.objects.create(
            name='Projector', category='Electronics', serial_number='PRJ-001'
        )

    def borrow_data(self, equipment, **changes):
        data = {
            'borrower_name': 'Juan Dela Cruz',
            'student_id': '2023-00123',
            'equipment': equipment.pk,
            'date_borrowed': self.today.isoformat(),
            'due_date': (self.today + timedelta(days=3)).isoformat(),
        }
        data.update(changes)
        return data


class AuthenticationTests(LabLendTestCase):
    def test_protected_pages_redirect_to_login_when_logged_out(self):
        self.client.logout()
        for url_name in ['dashboard', 'equipment_list', 'equipment_add', 'borrow_list', 'borrow_add']:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login'), response.url)

    def test_login_and_logout(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': 'custodian', 'password': 'test-pass-123'})
        self.assertRedirects(response, reverse('dashboard'))

        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_wrong_password_is_rejected(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': 'custodian', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct username and password')


class CustodianOnlyTests(LabLendTestCase):
    """Regular (non-staff) accounts must not be able to use LabLend."""

    def setUp(self):
        super().setUp()
        self.regular_user = User.objects.create_user(username='regular', password='test-pass-123')

    def test_regular_account_cannot_log_in(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': 'regular', 'password': 'test-pass-123'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Only the laboratory custodian can log in')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_regular_account_gets_403_on_every_page(self):
        # Even with a session (e.g. logged in through another way), pages are blocked.
        self.client.force_login(self.regular_user)
        urls = [
            reverse('dashboard'),
            reverse('equipment_list'),
            reverse('equipment_add'),
            reverse('equipment_edit', args=[self.projector.pk]),
            reverse('equipment_delete', args=[self.projector.pk]),
            reverse('borrow_list'),
            reverse('borrow_add'),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 403, url)
            self.assertContains(response, 'Access Denied', status_code=403)

    def test_regular_account_cannot_change_data(self):
        self.client.force_login(self.regular_user)
        response = self.client.post(reverse('equipment_delete', args=[self.projector.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Equipment.objects.filter(pk=self.projector.pk).exists())

    def test_superuser_can_log_in(self):
        User.objects.create_superuser(username='boss', password='test-pass-123')
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': 'boss', 'password': 'test-pass-123'})
        self.assertRedirects(response, reverse('dashboard'))


class EquipmentCrudTests(LabLendTestCase):
    def test_add_equipment(self):
        response = self.client.post(reverse('equipment_add'), {
            'name': 'HDMI Cable', 'category': 'Cables', 'serial_number': 'HDMI-001', 'status': 'available',
        })
        self.assertRedirects(response, reverse('equipment_list'))
        self.assertTrue(Equipment.objects.filter(serial_number='HDMI-001').exists())

    def test_list_shows_equipment(self):
        response = self.client.get(reverse('equipment_list'))
        self.assertContains(response, 'Projector')
        self.assertContains(response, 'PRJ-001')

    def test_edit_equipment(self):
        response = self.client.post(reverse('equipment_edit', args=[self.projector.pk]), {
            'name': 'Epson Projector', 'category': 'Electronics', 'serial_number': 'PRJ-001', 'status': 'under_repair',
        })
        self.assertRedirects(response, reverse('equipment_list'))
        self.projector.refresh_from_db()
        self.assertEqual(self.projector.name, 'Epson Projector')
        self.assertEqual(self.projector.status, Equipment.UNDER_REPAIR)

    def test_delete_equipment(self):
        response = self.client.post(reverse('equipment_delete', args=[self.projector.pk]))
        self.assertRedirects(response, reverse('equipment_list'))
        self.assertFalse(Equipment.objects.filter(pk=self.projector.pk).exists())

    def test_cannot_delete_borrowed_equipment(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        self.client.post(reverse('equipment_delete', args=[self.projector.pk]))
        self.assertTrue(Equipment.objects.filter(pk=self.projector.pk).exists())

    def test_duplicate_serial_number_is_rejected(self):
        response = self.client.post(reverse('equipment_add'), {
            'name': 'Another', 'category': 'Electronics', 'serial_number': 'PRJ-001', 'status': 'available',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Equipment.objects.count(), 1)

    def test_status_cannot_be_set_to_borrowed_manually(self):
        response = self.client.post(reverse('equipment_edit', args=[self.projector.pk]), {
            'name': 'Projector', 'category': 'Electronics', 'serial_number': 'PRJ-001', 'status': 'borrowed',
        })
        self.assertEqual(response.status_code, 200)
        self.projector.refresh_from_db()
        self.assertEqual(self.projector.status, Equipment.AVAILABLE)


class BorrowingRuleTests(LabLendTestCase):
    def test_borrowing_marks_equipment_as_borrowed(self):
        response = self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        self.assertRedirects(response, reverse('borrow_list'))
        self.projector.refresh_from_db()
        self.assertEqual(self.projector.status, Equipment.BORROWED)

    def test_borrowed_equipment_cannot_be_borrowed_again(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        response = self.client.post(reverse('borrow_add'), self.borrow_data(self.projector, borrower_name='Maria'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BorrowRecord.objects.filter(equipment=self.projector, returned=False).count(), 1)

    def test_under_repair_equipment_cannot_be_borrowed(self):
        self.projector.status = Equipment.UNDER_REPAIR
        self.projector.save()
        response = self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BorrowRecord.objects.count(), 0)

    def test_due_date_cannot_be_before_date_borrowed(self):
        data = self.borrow_data(self.projector, due_date=(self.today - timedelta(days=1)).isoformat())
        response = self.client.post(reverse('borrow_add'), data)
        self.assertContains(response, 'The due date cannot be earlier than the borrowing date.')
        self.assertEqual(BorrowRecord.objects.count(), 0)

    def test_return_marks_record_returned_and_equipment_available(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        record = BorrowRecord.objects.get()
        response = self.client.post(reverse('borrow_return', args=[record.pk]))
        self.assertRedirects(response, reverse('borrow_list'))
        record.refresh_from_db()
        self.projector.refresh_from_db()
        self.assertTrue(record.returned)
        self.assertEqual(self.projector.status, Equipment.AVAILABLE)

    def test_return_requires_post(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        record = BorrowRecord.objects.get()
        response = self.client.get(reverse('borrow_return', args=[record.pk]))
        self.assertEqual(response.status_code, 405)

    def test_editing_record_to_other_equipment_updates_both_statuses(self):
        keyboard = Equipment.objects.create(name='Keyboard', category='Peripherals', serial_number='KBD-001')
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        record = BorrowRecord.objects.get()
        self.client.post(reverse('borrow_edit', args=[record.pk]), self.borrow_data(keyboard))
        self.projector.refresh_from_db()
        keyboard.refresh_from_db()
        self.assertEqual(self.projector.status, Equipment.AVAILABLE)
        self.assertEqual(keyboard.status, Equipment.BORROWED)

    def test_borrowing_records_cannot_be_deleted(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        record = BorrowRecord.objects.get()
        # There is no delete page or button for borrowing records.
        response = self.client.post(f'/borrowing/{record.pk}/delete/')
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(self.client.get(reverse('borrow_list')), f'delete-borrow-{record.pk}')
        self.assertTrue(BorrowRecord.objects.filter(pk=record.pk).exists())

    def test_equipment_with_borrowing_history_cannot_be_deleted(self):
        self.client.post(reverse('borrow_add'), self.borrow_data(self.projector))
        record = BorrowRecord.objects.get()
        self.client.post(reverse('borrow_return', args=[record.pk]))
        response = self.client.post(reverse('equipment_delete', args=[self.projector.pk]), follow=True)
        self.assertContains(response, 'has borrowing records and cannot be deleted')
        self.assertTrue(Equipment.objects.filter(pk=self.projector.pk).exists())
        self.assertTrue(BorrowRecord.objects.filter(pk=record.pk).exists())

    def test_overdue_detection_and_dashboard_count(self):
        record = BorrowRecord.objects.create(
            equipment=self.projector, borrower_name='Late Student', student_id='2023-1',
            date_borrowed=self.today - timedelta(days=5), due_date=self.today - timedelta(days=1),
        )
        self.assertTrue(record.is_overdue)
        self.assertEqual(record.return_status, 'Overdue')

        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['overdue_equipment'], 1)

        record.returned = True
        record.save()
        self.assertFalse(record.is_overdue)
        self.assertEqual(record.return_status, 'Returned')


class ApiTests(LabLendTestCase):
    def setUp(self):
        super().setUp()
        Equipment.objects.create(
            name='Mouse', category='Peripherals', serial_number='MSE-001', status=Equipment.UNDER_REPAIR
        )

    def test_api_returns_all_equipment(self):
        response = self.client.get(reverse('api_equipment'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['equipment']), 2)
        self.assertEqual(
            set(data['equipment'][0].keys()),
            {'id', 'name', 'category', 'serial_number', 'status'},
        )

    def test_api_status_filter(self):
        response = self.client.get(reverse('api_equipment'), {'status': 'available'})
        data = response.json()
        self.assertEqual(len(data['equipment']), 1)
        self.assertEqual(data['equipment'][0]['status'], 'Available')

        response = self.client.get(reverse('api_equipment'), {'status': 'under_repair'})
        self.assertEqual(response.json()['equipment'][0]['name'], 'Mouse')

    def test_api_invalid_status_returns_400(self):
        response = self.client.get(reverse('api_equipment'), {'status': 'lost'})
        self.assertEqual(response.status_code, 400)

    def test_api_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('api_equipment'))
        self.assertEqual(response.status_code, 401)
        self.assertIn('error', response.json())

    def test_api_blocks_regular_accounts(self):
        regular_user = User.objects.create_user(username='regular', password='test-pass-123')
        self.client.force_login(regular_user)
        response = self.client.get(reverse('api_equipment'))
        self.assertEqual(response.status_code, 403)
        self.assertIn('error', response.json())
