from django import forms
from .models import dfModel, accModel


class dfForm(forms.ModelForm):

    class Meta:
        model = dfModel

        fields = [
            'lines_of_code',
            'cyclomatic_complexity',
            'num_developers',
            'developer_experience_years',
            'past_defects',
            'static_analysis_warnings'
        ]


class accForm(forms.ModelForm):

    class Meta:
        model = accModel

        fields = [
            'enter_url'
        ]
