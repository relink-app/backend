# Relink Backend

Backend code repository for the ReLink project

License: MIT

## Settings

Moved to [settings](http://cookiecutter-django.readthedocs.io/en/latest/settings.html).

## Git Flow

Currently we have 2 environments, namely `dev` and `production`. Developlment is an environment that all of the implemented features are being tested together, so `dev` is almost always ahead of the `production` branch. `production` branch is the stable branch, We make deployments feature by feature, every feature should have their own branch which is created from `production`.

### Sample Git Flow

1. Create the feature branch from `production` branch.
2. Implement the feature.
3. You may merge `production` branch to the feature branch any time (for example to resolve conflicts).
4. Create a Pull Request (PR) from your feature branch to `dev`, and request a review from other developers.
5. After the PR is approved by other developers, apply the following merging strategy.

## Merge Strategy

We are attaching great importance to our merging strategy to have a clear history. Therefore, all we have to follow the same strategy. You can use the following commands when you finished your task in a branch.

<strong>Note:</strong> Make sure that you deviated your branch from `production`branch.
1. Open your terminal in your project directory
2. `git checkout <YOUR_BRANCH_NAME>`
3. `git rebase dev`
4. `git push -f`
5. `git checkout dev`
6. `git merge <YOUR_BRANCH_NAME>`
7. `git push -f`

After all the above, you will accomplish our merging strategy.

## Development Guideline

### Running Locally with Docker
    $ docker-compose -f local.yml build
    $ docker-compose -f local.yml up
    $ docker-compose -f local.yml run --rm django python manage.py migrate
    $ docker-compose -f local.yml run --rm django python manage.py createsuperuser
    $ docker-compose -f local.yml run --rm django python manage.py shell_plus

### Project Dependencies

- All project and package dependencies should be included in related files, i.e. [requirements.txt](relink_backend/requirements.txt)

### Linting
Each commit must be linted. So, please install the pre-commit linter hook by running the following command from the terminal you use `git`:\
`pip install pre-commit`\
`pre-commit install`


## Basic Commands


### Setting Up Your Users

-   To create a **normal user account**, just go to Sign Up and fill out the form. Once you submit it, you'll see a "Verify Your E-mail Address" page. Go to your console to see a simulated email verification message. Copy the link into your browser. Now the user's email should be verified and ready to go.

-   To create a **superuser account**, use this command:

        $ python manage.py createsuperuser

For convenience, you can keep your normal user logged in on Chrome and your superuser logged in on Firefox (or similar), so that you can see how the site behaves for both kinds of users.

### Type checks

Running type checks with mypy:

    $ mypy relink_backend

### Test coverage

To run the tests, check your test coverage, and generate an HTML coverage report:

    $ coverage run -m pytest
    $ coverage html
    $ open htmlcov/index.html

#### Running tests with pytest

    $ pytest

### Live reloading and Sass CSS compilation

Moved to [Live reloading and SASS compilation](https://cookiecutter-django.readthedocs.io/en/latest/developing-locally.html#sass-compilation-live-reloading).

### Celery

This app comes with Celery.

To run a celery worker:

``` bash
cd relink_backend
celery -A config.celery_app worker -l info
```

Please note: For Celery's import magic to work, it is important *where* the celery commands are run. If you are in the same folder with *manage.py*, you should be right.

To run [periodic tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html), you'll need to start the celery beat scheduler service. You can start it as a standalone process:

``` bash
cd relink_backend
celery -A config.celery_app beat
```

or you can embed the beat service inside a worker with the `-B` option (not recommended for production use):

``` bash
cd relink_backend
celery -A config.celery_app worker -B -l info
```

### Email Server

In development, it is often nice to be able to see emails that are being sent from your application. For that reason local SMTP server [MailHog](https://github.com/mailhog/MailHog) with a web interface is available as docker container.

Container mailhog will start automatically when you will run all docker containers.
Please check [cookiecutter-django Docker documentation](http://cookiecutter-django.readthedocs.io/en/latest/deployment-with-docker.html) for more details how to start all containers.

With MailHog running, to view messages that are sent by your application, open your browser and go to `http://127.0.0.1:8025`

### Sentry

Sentry is an error logging aggregator service. You can sign up for a free account at <https://sentry.io/signup/?code=cookiecutter> or download and host it yourself.
The system is set up with reasonable defaults, including 404 logging and integration with the WSGI application.

You must set the DSN url in production.

## Deployment

The following details how to deploy this application.

### Docker

See detailed [cookiecutter-django Docker documentation](http://cookiecutter-django.readthedocs.io/en/latest/deployment-with-docker.html).
