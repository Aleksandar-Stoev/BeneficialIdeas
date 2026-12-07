from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from ideas.models import Idea
from ideas.serializers import IdeaSerializer
from ideas.tasks import run_idea_created_task
from django.contrib.auth import get_user_model

User = get_user_model()


class IdeaListCreateAPIView(ListCreateAPIView):

    queryset = Idea.objects.all()
    serializer_class = IdeaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        user = self.request.user
        idea = serializer.save(author=user)
        email = user.email if isinstance(user, User) else ""
        run_idea_created_task(idea.pk, idea.title, email)
