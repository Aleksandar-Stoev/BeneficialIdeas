from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ideas.forms import IdeaCreateForm, IdeaDeleteForm
from ideas.models import Idea

User = get_user_model()


class IdeaCoinsAndSupportTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            email='author@example.com',
            password='strongpassword123',
        )
        self.author_profile = self.author.profile

        self.supporter = User.objects.create_user(
            email='supporter@example.com',
            password='strongpassword123',
        )
        self.supporter_profile = self.supporter.profile
        self.supporter_profile.inspiration_coins = 100
        self.supporter_profile.save(update_fields=['inspiration_coins'])

    def test_creating_idea_awards_100_coins_to_author(self):
        initial_coins = self.author_profile.inspiration_coins

        idea = Idea.objects.create(
            title='Solar Benches in Parks',
            description='Benches with solar panels for charging phones.',
            author=self.author,
        )

        self.author_profile.refresh_from_db()
        self.assertEqual(self.author_profile.inspiration_coins, initial_coins + 100)

        idea.description = 'Updated description.'
        idea.save()
        self.author_profile.refresh_from_db()
        self.assertEqual(self.author_profile.inspiration_coins, initial_coins + 100)

    def test_supporter_can_support_idea_and_transfers_coins(self):
        idea = Idea.objects.create(
            title='Community Book Exchange',
            description='Mini libraries on every street corner.',
            author=self.author,
        )

        self.client.login(email='supporter@example.com', password='strongpassword123')
        url = reverse('ideas:support', kwargs={'pk': idea.pk})
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)

        self.supporter_profile.refresh_from_db()
        idea.refresh_from_db()

        self.assertEqual(self.supporter_profile.inspiration_coins, 90)
        self.assertEqual(idea.inspiration_coins, 10)
        self.assertTrue(self.supporter_profile.supported_ideas.filter(pk=idea.pk).exists())

    def test_author_cannot_support_own_idea(self):
        idea = Idea.objects.create(
            title='Bike Lanes Expansion',
            description='Safer cycling routes across the city.',
            author=self.author,
        )
        self.author_profile.refresh_from_db()

        self.client.login(email='author@example.com', password='strongpassword123')
        url = reverse('ideas:support', kwargs={'pk': idea.pk})
        self.client.post(url)

        self.author_profile.refresh_from_db()
        idea.refresh_from_db()

        self.assertEqual(self.author_profile.inspiration_coins, 100)
        self.assertEqual(idea.inspiration_coins, 0)

    def test_idea_becomes_approved_at_100_coins(self):
        idea = Idea.objects.create(
            title='Clean River Initiative',
            description='Monthly volunteer cleanups.',
            author=self.author,
            inspiration_coins=90,
        )

        self.client.login(email='supporter@example.com', password='strongpassword123')
        url = reverse('ideas:support', kwargs={'pk': idea.pk})
        self.client.post(url)

        idea.refresh_from_db()
        self.assertEqual(idea.inspiration_coins, 100)
        self.assertEqual(idea.status, Idea.StatusChoices.APPROVED)

    def test_supporter_cannot_support_same_idea_twice(self):
        idea = Idea.objects.create(
            title='Urban Beehives',
            description='Safe rooftop habitats for bees.',
            author=self.author,
        )

        self.client.login(email='supporter@example.com', password='strongpassword123')
        url = reverse('ideas:support', kwargs={'pk': idea.pk})

        self.client.post(url)
        self.client.post(url)

        self.supporter_profile.refresh_from_db()
        idea.refresh_from_db()

        self.assertEqual(self.supporter_profile.inspiration_coins, 90)
        self.assertEqual(idea.inspiration_coins, 10)
        self.assertEqual(self.supporter_profile.supported_ideas.filter(pk=idea.pk).count(), 1)

    def test_supporter_with_insufficient_coins_cannot_support(self):
        self.supporter_profile.inspiration_coins = 5
        self.supporter_profile.save(update_fields=['inspiration_coins'])

        idea = Idea.objects.create(
            title='Free Coding Workshops',
            description='Weekend programming classes for students.',
            author=self.author,
        )

        self.client.login(email='supporter@example.com', password='strongpassword123')
        url = reverse('ideas:support', kwargs={'pk': idea.pk})
        self.client.post(url)

        self.supporter_profile.refresh_from_db()
        idea.refresh_from_db()

        self.assertEqual(self.supporter_profile.inspiration_coins, 5)
        self.assertEqual(idea.inspiration_coins, 0)
        self.assertFalse(self.supporter_profile.supported_ideas.filter(pk=idea.pk).exists())

    def test_anonymous_user_redirected_to_login(self):
        idea = Idea.objects.create(
            title='Community Composting',
            description='Organic waste collection points in neighborhoods.',
            author=self.author,
        )

        url = reverse('ideas:support', kwargs={'pk': idea.pk})
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.url)


class IdeaFormsValidationTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            email='creator@example.com',
            password='strongpassword123',
        )
        self.existing_idea = Idea.objects.create(
            title='Green Roofs for Schools',
            description='Planting gardens on school rooftops.',
            author=self.author,
        )

    def test_idea_create_form_valid_data(self):
        form = IdeaCreateForm(
            data={
                'title': 'Solar Street Lights',
                'description': 'Autonomous solar-powered street lighting.',
            }
        )
        self.assertTrue(form.is_valid())

    def test_idea_create_form_duplicate_title_custom_error(self):
        form = IdeaCreateForm(
            data={
                'title': 'Green Roofs for Schools',  # Duplicate title
                'description': 'Another description.',
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)
        self.assertIn(
            'The title of your idea should be unique, we already have an idea with this title',
            form.errors['title'],
        )

    def test_idea_create_form_missing_required_fields(self):
        form = IdeaCreateForm(data={'title': '', 'description': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)
        self.assertIn('description', form.errors)

    def test_idea_delete_form_disables_all_fields(self):
        form = IdeaDeleteForm(instance=self.existing_idea)
        for field in form.fields.values():
            self.assertTrue(field.disabled)