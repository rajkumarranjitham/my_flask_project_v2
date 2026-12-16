from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
import os

from ckdApp import views
from ckdApp import views_acc

app_name = 'ckdApp'

urlpatterns = [

    path('', views.dataUploadView.as_view(), name='ckd'),

    # path('whats', views.WhatsappAnalaysis.as_view(), name='whats'),
    # path('result', views.finalresult.as_view(), name='result'),
    # path('success', views.Success.as_view(), name='success'),
    # path('fail', views.Failure.as_view(), name='fail'),
    # path('filenot', views.FileNotfound.as_view(), name='filenot'),
    # path('aboutus', views.AboutUs.as_view(), name='aboutus'),

    path(
        'accessibility',
        views_acc.dataUploadView.as_view(),
        name='accessibility'
    ),

    path(
        'manual',
        views.manual_view,
        name='manual'
    ),

    path(
        'design_flow',
        views.df_view,
        name='design_flow'
    ),

    path(
        'about_author',
        views.aboutme_view,
        name='about_me'
    ),

]

# Serve ckdApp/reports folder
urlpatterns += static(
    "reports/",
    document_root=os.path.join(
        settings.BASE_DIR,
        "ckdApp",
        "reports"
    )
)
