from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from accounts.forms import CustomUserCreationForm, ProfileDeleteForm, ProfileEditForm
from accounts.validators import FileSizeValidator

User = get_user_model()


def create_test_image(name='test.png', size=(100, 100), file_size_bytes=None):
    file_obj = BytesIO()
    image = Image.new('RGB', size, color='blue')
    image.save(file_obj, format='PNG')
    content = file_obj.getvalue()

    if file_size_bytes and len(content) < file_size_bytes:
        content += b'\x00' * (file_size_bytes - len(content))

    return SimpleUploadedFile(name, content, content_type='image/png')


class FileSizeValidatorTests(TestCase):
    def test_file_under_or_equal_limit_passes(self):
        validator = FileSizeValidator(max_size_mb=3)
        exact_3mb_file = SimpleUploadedFile('exact.bin', b'a' * (3 * 1024 * 1024))

        validator(exact_3mb_file)

    def test_file_over_limit_raises_validation_error(self):
        validator = FileSizeValidator(max_size_mb=3)
        oversized_file = SimpleUploadedFile('big.bin', b'a' * (3 * 1024 * 1024 + 1))

        with self.assertRaises(ValidationError) as context:
            validator(oversized_file)

        self.assertIn('File size must be less than 3MB!', str(context.exception))


class AccountFormsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@example.com',
            password='strongpassword123',
        )

    def test_profile_edit_form_rejects_oversized_image(self):
        big_image = create_test_image(
            name='big_avatar.png',
            file_size_bytes=3 * 1024 * 1024 + 100,
        )
        form = ProfileEditForm(
            data={'first_name': 'Ivan', 'last_name': 'Ivanov'},
            files={'profile_image': big_image},
            instance=self.user.profile,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('profile_image', form.errors)
        self.assertIn('File size must be less than 3MB!', form.errors['profile_image'])

    def test_profile_edit_form_accepts_valid_image(self):
        valid_image = create_test_image(name='avatar.png')
        form = ProfileEditForm(
            data={'first_name': 'Ivan', 'last_name': 'Ivanov'},
            files={'profile_image': valid_image},
            instance=self.user.profile,
        )

        self.assertTrue(form.is_valid())

    def test_profile_delete_form_requires_confirmation(self):
        form_unchecked = ProfileDeleteForm(data={'confirm': False})
        self.assertFalse(form_unchecked.is_valid())
        self.assertIn('confirm', form_unchecked.errors)

        form_checked = ProfileDeleteForm(data={'confirm': True})
        self.assertTrue(form_checked.is_valid())

    def test_custom_user_creation_form_rejects_duplicate_email(self):
        form = CustomUserCreationForm(
            data={
                'email': 'user@example.com',
                'password1': 'NewStrongPass123!',
                'password2': 'NewStrongPass123!',
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
