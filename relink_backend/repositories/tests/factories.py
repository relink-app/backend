import factory

from relink_backend.projects.tests.factories import ProjectFactory
from relink_backend.repositories.models import Repository


class RepositoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Repository

    title = factory.Sequence(lambda n: "Repository %03d" % n)
    url = factory.Faker("url")
    project = factory.SubFactory(ProjectFactory)
    platform = factory.Iterator([choice[0] for choice in Repository.RepositoryPlatform.choices])
    access_email = factory.Faker("email")
    access_token = factory.Faker("sha256")
