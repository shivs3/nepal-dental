import io

from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models.fields.files import FieldFile
from django.urls import reverse

from apps.accounts.models import User
from apps.blog.models import BlogPost
from apps.clinics.models import Clinic, ClinicGallery, ClinicService
from apps.directory.models import (
    ClinicSubmission, DuplicateCandidate, Redirect, SiteConfiguration, TreatmentPrice, VerificationHistory,
)
from apps.directory.roles import ROLES
from apps.reviews.models import Review

from .base import DirectoryTestCase


def form_data(response):
    """What the browser would post back for an admin change page."""
    context = response.context
    forms = [context['adminform'].form]
    for formset in context['inline_admin_formsets']:
        forms += [formset.formset.management_form, *formset.formset.forms]
    data = {}
    for form in forms:
        for bound in form:
            value = bound.value()
            if hasattr(bound.field.widget, 'decompress'):
                for i, part in enumerate(bound.field.widget.decompress(value)):
                    data[f'{bound.html_name}_{i}'] = part or ''
            elif value is True:
                data[bound.html_name] = 'on'
            elif value is not None and value is not False and not isinstance(value, FieldFile):
                data[bound.html_name] = value
    return data


class AdminPageTests(DirectoryTestCase):
    def test_every_page_opens_for_a_super_admin(self):
        user = self.user('root@example.com', 'admin', is_superuser=True, is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
        for model, model_admin in admin.site._registry.items():
            name = f'admin:{model._meta.app_label}_{model._meta.model_name}'
            with self.subTest(name):
                self.assertIn(self.client.get(reverse(f'{name}_changelist')).status_code, (200, 302))
                add = self.client.get(reverse(f'{name}_add'))
                self.assertIn(add.status_code, (200, 403))

    def test_every_role_opens_what_it_may_view_and_nothing_else(self):
        clinic = self.clinic()
        for number, role in enumerate(ROLES):
            user = self.user(f'r{number}@example.com', 'patient', role)
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
            for model, model_admin in admin.site._registry.items():
                meta = model._meta
                url = reverse(f'admin:{meta.app_label}_{meta.model_name}_changelist')
                response = self.client.get(url)
                seo = user.has_perm('directory.edit_seo') and meta.model_name in (
                    'clinic', 'blogpost', 'location', 'treatment', 'staticpage')
                allowed = seo or any(user.has_perm(f'{meta.app_label}.{v}_{meta.model_name}') for v in ('view', 'change'))
                with self.subTest(role=role, model=meta.label):
                    self.assertEqual(response.status_code != 403, allowed)
            page = self.client.get(reverse('admin:clinics_clinic_change', args=[clinic.pk]))
            self.assertEqual(page.status_code, 200, role)

    def test_only_payment_staff_see_bank_details(self):
        clinic = self.clinic()
        url = reverse('admin:clinics_clinic_change', args=[clinic.pk])
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        self.assertNotContains(self.client.get(url), 'bank_details')


class ClinicAdminTests(DirectoryTestCase):
    def setUp(self):
        super().setUp()
        self.item = self.clinic(opening_hours={'mon': {'open': '09:00', 'close': '17:00', 'is_closed': False}})
        self.url = reverse('admin:clinics_clinic_change', args=[self.item.pk])

    def save(self, **changes):
        data = form_data(self.client.get(self.url))
        data.update(changes)
        return self.client.post(self.url, data)

    def errors(self, response):
        return response.context['errors'] if response.context else None

    def test_saving_unchanged_keeps_the_data(self):
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        response = self.save()
        self.assertEqual(response.status_code, 302, self.errors(response))
        before, self.item = self.item, Clinic.objects.get(pk=self.item.pk)
        self.assertEqual(self.item.opening_hours, before.opening_hours)
        self.assertEqual(self.item.slug, before.slug)

    def test_verifying_needs_a_method_and_is_recorded(self):
        user = self.user('m@example.com', group='Clinic Manager')
        self.client.force_login(user)
        self.assertEqual(self.save(verification_status='verified').status_code, 200)
        response = self.save(verification_status='verified', verification_method='phone', verification_note='Spoke to reception')
        self.assertEqual(response.status_code, 302, self.errors(response))
        entry = VerificationHistory.objects.filter(clinic=self.item).first()
        self.assertEqual((entry.new_status, entry.method, entry.note, entry.changed_by),
                         ('verified', 'phone', 'Spoke to reception', user))
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_verified)
        self.assertIsNotNone(self.item.last_verified_at)

    def test_researcher_cannot_verify_or_publish(self):
        self.item.publication_status = 'pending_review'
        self.item.save()
        self.client.force_login(self.user('d@example.com', group='Data Researcher'))
        response = self.save(
            area='Jhamsikhel', verification_status='verified', publication_status='published', is_featured='on')
        self.assertEqual(response.status_code, 302, self.errors(response))
        self.item.refresh_from_db()
        self.assertEqual(self.item.area, 'Jhamsikhel')
        self.assertEqual((self.item.verification_status, self.item.publication_status, self.item.is_featured),
                         ('unverified', 'pending_review', False))
        actions = {'publish', 'deactivate', 'needs_update'}
        listing = self.client.get(reverse('admin:clinics_clinic_changelist'))
        self.assertFalse(actions & {a for a, _ in listing.context['action_form'].fields['action'].choices})

    def test_researchers_price_waits_for_approval(self):
        self.client.force_login(self.user('d@example.com', group='Data Researcher'))
        prefix = 'treatment_prices'
        response = self.save(**{
            f'{prefix}-TOTAL_FORMS': 1, f'{prefix}-0-treatment': self.implant.pk, f'{prefix}-0-price_type': 'fixed',
            f'{prefix}-0-price_min': '60000', f'{prefix}-0-source_type': 'clinic_website',
            f'{prefix}-0-source_url': 'https://example.com/prices', f'{prefix}-0-verified_on': '2026-01-01',
            f'{prefix}-0-is_published': 'on', f'{prefix}-0-clinic': self.item.pk,
        })
        self.assertEqual(response.status_code, 302, self.errors(response))
        self.assertFalse(TreatmentPrice.objects.get(clinic=self.item).is_published)

    def test_seo_manager_changes_seo_fields_only(self):
        self.client.force_login(self.user('s@example.com', group='SEO Manager'))
        response = self.save(meta_title='Better title', name='Hijacked', slug='alpha-new')
        self.assertEqual(response.status_code, 302, self.errors(response))
        old = self.item.slug
        self.item.refresh_from_db()
        self.assertEqual((self.item.name, self.item.meta_title, self.item.slug), ('Alpha Dental', 'Better title', 'alpha-new'))
        self.assertTrue(Redirect.objects.filter(old_path=f'/clinics/{old}', new_path='/clinics/alpha-new').exists())

    def test_publish_action(self):
        self.item.publication_status = 'pending_review'
        self.item.save()
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        self.client.post(reverse('admin:clinics_clinic_changelist'), {'action': 'publish', '_selected_action': [self.item.pk]})
        self.item.refresh_from_db()
        self.assertEqual((self.item.publication_status, self.item.verification_status), ('published', 'unverified'))

    def test_approving_a_clinics_service_publishes_its_price(self):
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        service = self.service(self.item, self.rct, is_confirmed=False, is_approved=False, price_min=5000, price_max=9000)
        post = {'action': 'approve_from_clinic', '_selected_action': [service.pk]}
        url = reverse('admin:clinics_clinicservice_changelist')
        self.client.post(url, post)
        self.assertFalse(TreatmentPrice.objects.exists(), 'nobody has claimed the clinic yet')
        self.item.owner = self.user('o@example.com', 'clinic_owner')
        self.item.save()
        self.client.post(url, post)
        price = TreatmentPrice.objects.get()
        self.assertEqual((price.price_type, price.is_confirmed, price.is_published), ('range', True, True))
        self.client.post(url, post)
        self.assertEqual(TreatmentPrice.objects.count(), 1)

    def test_approving_a_logo_puts_it_in_place(self):
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        image = ClinicGallery.objects.create(clinic=self.item, image='clinics/gallery/x.png', purpose='logo', is_approved=False)
        self.client.post(reverse('admin:clinics_clinicgallery_changelist'), {'action': 'approve', '_selected_action': [image.pk]})
        self.item.refresh_from_db()
        self.assertEqual(self.item.logo.name, 'clinics/gallery/x.png')
        self.assertFalse(ClinicGallery.objects.exists())


class ReviewQueueTests(DirectoryTestCase):
    def press(self, obj, button, **data):
        meta = obj._meta
        name = f'{meta.app_label}_{meta.model_name}'
        return self.client.post(reverse(f'admin:{name}_change', args=[obj.pk]), {f'{name}_{button}': '1', **data})

    def test_approve_and_reject_a_submission(self):
        user = self.user('m@example.com', group='Clinic Manager')
        self.client.force_login(user)
        clinic = self.clinic()
        make = lambda: ClinicSubmission.objects.create(
            kind='update', clinic=clinic, contact_name='N', contact_phone='+9779841000002', payload={'area': '<b>Patan</b>'})
        first, second = make(), make()
        page = self.client.get(reverse('admin:directory_clinicsubmission_change', args=[first.pk]))
        self.assertContains(page, '&lt;b&gt;Patan&lt;/b&gt;')
        self.assertNotContains(page, '<b>Patan</b>')
        self.press(first, 'reject_submission', review_note='Not from the clinic')
        first.refresh_from_db(); clinic.refresh_from_db()
        self.assertEqual((first.status, first.review_note, first.reviewed_by, clinic.area), ('rejected', 'Not from the clinic', user, ''))
        self.press(second, 'approve_submission')
        clinic.refresh_from_db()
        self.assertEqual(clinic.area, '<b>Patan</b>')

    def test_merge(self):
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        keep, drop = self.clinic(), self.clinic('Alpha Dental Clinic', email='a@example.com')
        for clinic in (keep, drop):
            self.service(clinic, self.implant)
        self.service(drop, self.rct)
        patient = self.user('p@example.com')
        Review.objects.create(clinic=drop, patient=patient, rating=4, title='t', body='b', is_approved=True)
        pair = DuplicateCandidate.objects.create(clinic=keep, other=drop, score=90, reasons=['same phone'])
        self.press(pair, 'keep_first')
        keep.refresh_from_db(); drop.refresh_from_db(); pair.refresh_from_db()
        self.assertEqual((keep.email, keep.total_reviews, keep.average_rating), ('a@example.com', 1, 4))
        self.assertEqual(keep.services.count(), 2)
        self.assertFalse(drop.is_public)
        self.assertEqual(pair.status, 'merged')
        self.assertEqual(Redirect.objects.get(old_path=f'/clinics/{drop.slug}').new_path, f'/clinics/{keep.slug}')

    def test_merge_refuses_two_owners(self):
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))
        keep = self.clinic(owner=self.user('o1@example.com', 'clinic_owner'))
        drop = self.clinic('Alpha 2', owner=self.user('o2@example.com', 'clinic_owner'))
        pair = DuplicateCandidate.objects.create(clinic=keep, other=drop, score=90)
        self.press(pair, 'keep_first')
        drop.refresh_from_db()
        self.assertTrue(drop.is_public)


class UserAdminTests(DirectoryTestCase):
    def test_admin_role_cannot_hand_out_access(self):
        admin_user = self.user('a@example.com', 'admin', 'Admin')
        patient, other = self.user('p@example.com'), self.user('b@example.com', 'admin', 'Admin')
        self.client.force_login(admin_user)
        url = reverse('admin:accounts_user_change', args=[patient.pk])
        data = form_data(self.client.get(url))
        response = self.client.post(url, {**data, 'first_name': 'New', 'role': 'admin', 'is_staff': 'on', 'is_superuser': 'on', 'email': 'x@example.com'})
        self.assertEqual(response.status_code, 302, response.context and response.context['errors'])
        patient = User.objects.get(pk=patient.pk)
        self.assertEqual((patient.first_name, patient.role, patient.is_staff, patient.is_superuser, patient.email),
                         ('New', 'patient', False, False, 'p@example.com'))
        self.assertEqual(self.client.post(reverse('admin:accounts_user_change', args=[other.pk]), {}).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:auth_user_password_change', args=[patient.pk])).status_code, 403)


class BlogAdminTests(DirectoryTestCase):
    def test_edit_keeps_a_revision_and_publishing_sets_the_date(self):
        editor = self.user('e@example.com', group='Content Editor')
        self.client.force_login(editor)
        post = BlogPost.objects.create(title='T', content='Old text', references=[{'title': 'WHO', 'publisher': 'WHO', 'url': 'https://who.int'}])
        url = reverse('admin:blog_blogpost_change', args=[post.pk])
        response = self.client.post(url, {**form_data(self.client.get(url)), 'content': 'New text'})
        self.assertEqual(response.status_code, 302, response.context and response.context['errors'])
        revision = post.revisions.get()
        self.assertEqual((revision.content, revision.edited_by), ('Old text', editor))
        self.client.post(reverse('admin:blog_blogpost_changelist'), {'action': 'publish_posts', '_selected_action': [post.pk]})
        post.refresh_from_db()
        self.assertEqual((post.status, post.references[0]['publisher']), ('published', 'WHO'))
        self.assertIsNotNone(post.published_at)


class ImportExportTests(DirectoryTestCase):
    def upload(self, model, text, dry_run=False, name='x.csv'):
        content = text if isinstance(text, bytes) else text.encode()
        data = {'file': SimpleUploadedFile(name, content)}
        if dry_run:
            data['dry_run'] = 'on'
        return self.client.post(reverse(f'admin:{model}_import_file'), data, follow=True)

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user('m@example.com', group='Clinic Manager'))

    def test_clinics(self):
        item = self.clinic(area='Old')
        text = (
            'slug,name,area,phone,municipality,hours_mon,treatments,source_url\n'
            f'{item.slug},Alpha Dental,Patan,,,09:00-17:00,,\n'
            ',Himal Teeth Care,Thamel,9841234567,Kathmandu,,dental-implants,https://example.com\n'
        )
        response = self.upload('clinics_clinic', text, dry_run=True)
        self.assertContains(response, 'Nothing has been saved yet')
        self.assertEqual(Clinic.objects.count(), 1)
        self.upload('clinics_clinic', text)
        item.refresh_from_db()
        self.assertEqual((item.area, item.phone, item.opening_hours['mon']['open']), ('Patan', '+9779841000001', '09:00'))
        new = Clinic.objects.get(name='Himal Teeth Care')
        self.assertEqual((new.phone, new.publication_status, new.verification_status), ('+9779841234567', 'pending_review', 'unverified'))
        self.assertEqual(new.services.get().treatment, self.implant)

    def test_one_bad_row_saves_nothing(self):
        response = self.upload('clinics_clinic', 'slug,name\n,Good Dental\nmissing-slug,Bad\n')
        self.assertContains(response, 'Row 3')
        self.assertEqual(Clinic.objects.count(), 0)
        self.assertContains(self.upload('clinics_clinic', 'name,nonsense\nA,B\n'), 'Unknown column')
        self.assertContains(self.upload('clinics_clinic', b'junk', name='x.xlsx'), 'not a readable Excel file')

    def test_prices_wait_for_approval(self):
        clinic = self.clinic()
        head = 'clinic,treatment,price_min,source_type,source_url,verified_on\n'
        row = f'{clinic.slug},dental-implants,"60,000",clinic_website,https://example.com/p,2026-01-01\n'
        self.upload('directory_treatmentprice', head + row)
        price = TreatmentPrice.objects.get()
        self.assertEqual((price.price_min, price.is_published), (60000, False))
        price.is_published = True
        price.save()
        self.upload('directory_treatmentprice', head + row.replace('2026-01-01', '2026-02-01'))
        price.refresh_from_db()
        self.assertTrue(price.is_published, 'the same price checked again stays published')
        self.upload('directory_treatmentprice', head + row.replace('60,000', '70,000'))
        price.refresh_from_db()
        self.assertEqual((price.price_min, price.is_published), (70000, False))
        self.assertContains(self.upload('directory_treatmentprice', head + row.replace('https://example.com/p', '')), 'Row 2')

    def test_export_round_trip_and_no_formulas(self):
        self.clinic('=HYPERLINK("http://bad")')
        for action, name in (('export_csv', 'x.csv'), ('export_xlsx', 'x.xlsx')):
            response = self.client.post(reverse('admin:clinics_clinic_changelist'), {
                'action': action, '_selected_action': [c.pk for c in Clinic.objects.all()]})
            content = response.content
            if action == 'export_csv':
                self.assertIn(b"'=HYPERLINK", content)
            else:
                from openpyxl import load_workbook
                sheet = load_workbook(io.BytesIO(content)).active
                self.assertEqual(sheet.cell(2, 2).data_type, 's')
            page = self.upload('clinics_clinic', content, dry_run=True, name=name)
            self.assertContains(page, '1 unchanged')


class SiteConfigurationTests(DirectoryTestCase):
    def test_opens_the_only_row_and_checks_ids(self):
        self.client.force_login(self.user('s@example.com', group='SEO Manager'))
        page = self.client.get(reverse('admin:directory_siteconfiguration_changelist'), follow=True)
        self.assertEqual(page.status_code, 200)
        url = page.redirect_chain[-1][0]
        self.assertEqual(self.client.post(url, {'ga4_measurement_id': "');alert(1)//"}).status_code, 200)
        self.assertEqual(self.client.post(url, {'ga4_measurement_id': 'G-ABC123'}).status_code, 302)
        self.assertEqual(SiteConfiguration.load().ga4_measurement_id, 'G-ABC123')
