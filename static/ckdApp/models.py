from django.db import models


class dfModel(models.Model):
    lines_of_code = models.IntegerField()
    cyclomatic_complexity = models.IntegerField()
    developer_experience_years = models.IntegerField()
    num_developers = models.IntegerField()
    past_defects = models.IntegerField()
    static_analysis_warnings = models.IntegerField()


class accModel(models.Model):
    enter_url = models.URLField(max_length=500)

    def __str__(self):
        return self.enter_url
