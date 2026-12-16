
from django.db import models


class accModel(models.Model):

    enter_url = models.URLField(
        max_length=500
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return self.enter_url
