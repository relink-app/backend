import factory
from factory.django import DjangoModelFactory

from relink_backend.projects.models import Project


class ProjectFactory(DjangoModelFactory):
    name = factory.Sequence(lambda n: "Project %03d" % n)
    description = "This is a description"
    min_confidence_score = factory.Faker("random_int", min=0, max=50)

    class Meta:
        model = Project
